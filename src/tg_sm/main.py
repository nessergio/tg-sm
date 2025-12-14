"""Main entry point for the Telegram Session Manager application.

Copyright (c) 2025 Serhii Nesterenko
Licensed under the MIT License. See LICENSE file in the project root.
"""

import logging
import os
import sys

import redis
import uvicorn
from dotenv import load_dotenv
from redis.backoff import ExponentialBackoff
from redis.exceptions import ConnectionError, TimeoutError
from redis.retry import Retry

from .api import create_app

logger = logging.getLogger('uvicorn.error')


def get_redis_client():
    """
    Initialize and return a Redis client with retry logic.

    Returns:
        redis.Redis: Configured Redis client instance

    Raises:
        SystemExit: If unable to connect to Redis
    """
    load_dotenv()
    redis_host = os.getenv('REDIS_HOST', 'localhost')
    redis_port = int(os.getenv('REDIS_PORT', 6379))
    redis_db = int(os.getenv('REDIS_DB', 0))

    try:
        r = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            decode_responses=True,
            retry=Retry(ExponentialBackoff(cap=10, base=1), 25),
            retry_on_error=[ConnectionError, TimeoutError, ConnectionResetError]
        )
        r.ping()
        logger.info(f'REDIS connected on {redis_host}:{redis_port}')
        return r
    except Exception as ex:
        logger.error(f'Can not connect to REDIS on {redis_host}:{redis_port}!\n{ex}')
        sys.exit(1)


def main():
    """Main entry point for the application."""
    redis_client = get_redis_client()
    app = create_app(redis_client)

    uvicorn.run(
        app,
        host=os.getenv('HOST', '0.0.0.0'),
        port=int(os.getenv('PORT', 8000)),
        log_level="debug"
    )


if __name__ == '__main__':
    main()
