"""
FastAPI dependencies for dependency injection.
"""
from typing import AsyncGenerator
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.database.session import get_db
from src.core.security import get_current_user_id


async def get_current_user() -> str:
    """
    Dependency to get the current user ID.
    
    Returns:
        str: Current user ID
    """
    return get_current_user_id()

