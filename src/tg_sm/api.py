"""FastAPI routes for the Telegram Session Manager.

Copyright (c) 2025 Serhii Nesterenko
Licensed under the MIT License. See LICENSE file in the project root.
"""

import logging
from fastapi import FastAPI, HTTPException

from .models import Bot, BodyParams, ErrResult, NullResult, Session
from .client import get_client, kill_all_slaves

logger = logging.getLogger('uvicorn.error')


def create_app(redis_client) -> FastAPI:
    """
    Create and configure the FastAPI application.

    Args:
        redis_client: Redis client instance for session storage

    Returns:
        Configured FastAPI application instance
    """
    app = FastAPI(
        title="Telegram session manager",
        version="0.1.0",
        summary="Helps housekeeping of telegram sessions for multiple accounts",
        contact={"name": "Serhii Nesterenko", "email": "ser@nesterenko.net"}
    )

    @app.post(
        "/bot/{name}",
        name="Create/Update Bot",
        response_model=NullResult
    )
    async def post_bot(name: str, bot: Bot):
        """
        Creates a new Bot.

        ## Example cURL:
        ```
        curl -v -X POST localhost:8000/bot/bot1 \\
          -H 'Content-Type: application/json' \\
          -d '{"api_id":1234,"api_hash":"abcd...","phone":"917..."}'
        ```

        > [200] {}
        """
        redis_client.set(f'bot:{name}', bot.model_dump_json())
        return {}

    @app.get(
        "/bot/{name}",
        name="Get Bot",
        response_model=Bot,
        responses={
            404: {"description": "Bot is not found", "model": ErrResult}
        }
    )
    async def get_bot(name: str):
        """Get bot configuration by name."""
        bot = redis_client.get(f'bot:{name}')
        if bot is None:
            raise HTTPException(status_code=404, detail="Bot not found")
        return Bot.model_validate_json(bot)

    @app.get(
        "/session/{bot_name}/{session_id}",
        response_model=Session,
        responses={
            404: {"description": "Session is not found", "model": ErrResult}
        }
    )
    async def get_session(session_id: str, bot_name: str):
        """Gets saved session from Redis."""
        session_string = redis_client.get(f'session:{bot_name}:{session_id}')
        if session_string is None:
            raise HTTPException(status_code=404, detail="Session is not found")
        return {'session': session_string}

    @app.post(
        "/session/{bot_name}/{session_id}",
        name="Actuate session",
        response_model=Session,
        responses={
            401: {"description": "Unable to authenticate", "model": ErrResult},
            410: {"description": "Manual verification needed", "model": ErrResult}
        }
    )
    async def post_session(session_id: str, bot_name: str, params: BodyParams = BodyParams()):
        """
        Connects to specified **phone** and returns session string.
        Service supports handling multiple sessions.
        You must specify **session_id** to indentify the session.
        One special session is created with id *master* to help
        handling verification of code requests. If no sessions were created
        yet with the **phone** number, *master* session will be created and
        410 response returned which indicates that you must manually handle
        first validation. After getting validation code call this endpoint
        again with **code** body param to finish session creation.

        ## Example cURL:
            curl -v -X POST localhost:8000/session/bot1/master

        > [410] {"detail": "Waiting for verification code"}

        ```
        curl -v -X POST localhost:8000/session/bot1/master \\
          -H 'Content-Type: application/json' \\
          -d '{"code":"yyyyyy"}'
        ```

        > [200] {"session": "..."}
        """
        logger.debug(f'{bot_name}: Getting {session_id} session')
        async with await get_client(bot_name, session_id, params.code, redis_client) as client:
            return {'session': client.session.save()}

    @app.delete(
        "/kill_slaves/{bot_name}",
        name="Delete Slave Sessions",
        response_model=NullResult,
        responses={
            401: {"description": "Unable to authenticate", "model": ErrResult},
            406: {"description": "A day may pass before being able to delete others", "model": ErrResult}
        }
    )
    async def delete_slaves(bot_name: str):
        """Logs out from all created sessions of the **phone** except *master*"""
        logger.debug(f'{bot_name}: Killing slaves')
        async with await get_client(bot_name, "master", None, redis_client) as master:
            await kill_all_slaves(master)
            logger.debug(f'{bot_name}: Killed all slaves')
        return {}

    @app.delete(
        "/session/{bot_name}/{session_id}",
        response_model=NullResult,
        responses={
            401: {"description": "Unable to authenticate", "model": ErrResult},
            404: {"description": "Session is not found or not active", "model": ErrResult}
        }
    )
    async def delete_session(session_id: str, bot_name: str):
        """
        Logs out from specified **session_id** of the **phone**. Can be used
        to log out from *master* session.
        """
        logger.debug(f'{bot_name}: Deleting {session_id} session')
        client = await get_client(bot_name, session_id, None, redis_client, False)
        if client is not None:
            await client.log_out()
            return {}
        raise HTTPException(status_code=404, detail="Session is not found or not active")

    return app
