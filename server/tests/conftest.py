import asyncio
import os
import sys
from pathlib import Path
import pytest

SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

# Global persistent event loop for pytest session to keep asyncpg connection pool aligned
GLOBAL_TEST_LOOP = asyncio.new_event_loop()
asyncio.set_event_loop(GLOBAL_TEST_LOOP)


def run_async(coro):
    """Run an async coroutine on the global persistent test event loop."""
    return GLOBAL_TEST_LOOP.run_until_complete(coro)


@pytest.fixture(scope="session", autouse=True)
def initialize_database():
    from database import init_db
    run_async(init_db())
