"""Lazy shared database configuration; no DB required for fixture tests."""
import os
from functools import lru_cache

@lru_cache(maxsize=1)
def engine():
    from sqlalchemy import create_engine
    url = os.environ.get('DATABASE_URL')
    if not url:
        raise RuntimeError('DATABASE_URL is required')
    return create_engine(url, pool_pre_ping=True)

def session():
    from sqlalchemy.orm import Session
    with Session(engine()) as db:
        yield db
