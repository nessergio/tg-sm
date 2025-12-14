"""Telegram client management and session handling logic.

Copyright (c) 2025 Serhii Nesterenko
Licensed under the MIT License. See LICENSE file in the project root.
"""

import asyncio
import logging
import re
from datetime import datetime

from fastapi import HTTPException
from telethon import TelegramClient, events, functions
from telethon.sessions import StringSession
from telethon.errors.rpcerrorlist import FreshResetAuthorisationForbiddenError

from .models import Bot

logger = logging.getLogger('uvicorn.error')


async def kill_all_slaves(client: TelegramClient) -> None:
    """
    Log out from all active sessions except the master session.

    Args:
        client: Authenticated TelegramClient instance

    Raises:
        HTTPException: If session is too new to delete others (406)
    """
    try:
        sessions = await client(functions.account.GetAuthorizationsRequest())
        for ss in sessions.authorizations:
            if ss.api_id == client.api_id and ss.hash != 0:
                logger.info(f'Deleting session [{ss.hash}] {ss.date_created.strftime("%d-%m-%Y %H:%M:%S")}')
                await client(functions.account.ResetAuthorizationRequest(hash=ss.hash))
    except FreshResetAuthorisationForbiddenError:
        raise HTTPException(status_code=406, detail="New session can not delete old ones")


async def get_client(
    bot_name: str,
    session_id: str,
    code: str | None,
    redis_client,
    login: bool = True
) -> TelegramClient | None:
    """
    Get or create a Telegram client session.

    This function handles the complex authentication flow for Telegram sessions,
    including master/slave session architecture and verification code interception.

    Args:
        bot_name: Name of the bot configuration
        session_id: Unique session identifier ('master' or custom ID)
        code: Verification code (required for master session login)
        redis_client: Redis client instance for session storage
        login: Whether to attempt login if not authorized

    Returns:
        TelegramClient instance if successful, None if not authorized and login=False

    Raises:
        HTTPException: Various authentication and session errors
    """
    bot = Bot.model_validate_json(redis_client.get(f'bot:{bot_name}'))
    session_string = redis_client.get(f'session:{bot_name}:{session_id}')
    client = TelegramClient(
        StringSession(session_string),
        bot.api_id,
        bot.api_hash,
        proxy=bot.proxy
    )

    try:
        await client.connect()
        if await client.is_user_authorized():
            return client
        if not login:
            return None

        logger.debug(f"{bot_name}/{session_id}: Not authenticated, sending verification code request")
        code_hash = None

        if session_id == 'master':
            if code is None:
                sent_code = await client.send_code_request(bot.phone)
                redis_client.set(f'code_hash:{bot_name}', sent_code.phone_code_hash)
                redis_client.set(f'session:{bot_name}:master', client.session.save())
                raise HTTPException(status_code=410, detail="Waiting for verification code")
            code_hash = redis_client.get(f'code_hash:{bot_name}')
        else:
            async with await get_client(bot_name, 'master', code, redis_client) as master:
                logger.debug(f"{bot_name}/{session_id}: Got master")
                future_code = master.loop.create_future()

                @master.on(events.NewMessage(outgoing=False))
                async def handler(event):
                    msg = event.message.message
                    if msg:
                        logger.debug(f"{bot_name}: msg: {msg}")
                        match = re.search(r'^.+:\s+(\d+)', msg)
                        if match:
                            extracted_code = match.group(1)
                            if extracted_code:
                                time = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
                                logger.debug(f'{bot_name}: Received code {extracted_code} at {time}')
                                future_code.set_result(extracted_code)

                logger.debug(f"{bot_name}/{session_id}: Waiting for verification code")
                await client.send_code_request(bot.phone)
                code = await asyncio.wait_for(future_code, 20)
                if code is None:
                    raise HTTPException(
                        status_code=410,
                        detail="Unable to read myself the verification code, please provide"
                    )

        logger.debug(f'CODE: {code} HASH: {code_hash}')
        await client.sign_in(bot.phone, code, phone_code_hash=code_hash)
        logger.info(f"{bot_name}/{session_id}: Signed In!")
        redis_client.set(f'session:{bot_name}:{session_id}', client.session.save())
    except HTTPException as http_ex:
        raise http_ex
    except Exception as ex:
        raise HTTPException(status_code=401, detail=str(ex))

    return client
