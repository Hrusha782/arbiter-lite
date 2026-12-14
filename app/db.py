from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session


def make_engine(url: str) -> Engine:
    options = {"check_same_thread": False} if make_url(url).get_backend_name() == "sqlite" else {}
    return create_engine(url, connect_args=options, pool_pre_ping=True)


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        yield session
