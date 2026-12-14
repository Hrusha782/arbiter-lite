import logging
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_session, make_engine
from app.metrics import Metrics
from app.models import Base, Chat, Message
from app.router_backends import get_router
from app.schemas import (
    ChatCreate,
    ChatView,
    ClearResult,
    MessageCreate,
    MessagePair,
    MessageView,
    RouteRequest,
    RouteResult,
)

DB = Annotated[Session, Depends(get_session)]
LOGGER = logging.getLogger("app")
REPLY = re.compile(r"/reply\s+([0-9]{1,10})\s+(.+)", re.DOTALL)


def require_chat(db: Session, chat_id: int) -> Chat:
    chat = db.get(Chat, chat_id)
    if chat is None:
        raise HTTPException(404, "Chat not found")
    return chat


def require_message(db: Session, message_id: int) -> Message:
    message = db.get(Message, message_id)
    if message is None:
        raise HTTPException(404, "Message not found")
    return message


def clear_messages(db: Session, chat_id: int) -> ClearResult:
    require_chat(db, chat_id)
    statement = (
        update(Message)
        .where(Message.chat_id == chat_id, Message.superseded.is_(False))
        .values(superseded=True)
        .returning(Message.id)
    )
    count = len(db.scalars(statement).all())
    db.commit()
    return ClearResult(superseded=count)


def create_app(
    settings: Settings | None = None, *, laya_transport: httpx.BaseTransport | None = None
) -> FastAPI:
    cfg = settings or get_settings()
    metrics = Metrics(cfg)

    @asynccontextmanager
    async def lifespan(api: FastAPI) -> AsyncIterator[None]:
        LOGGER.setLevel(cfg.log_level)
        engine = make_engine(cfg.database_url)
        api.state.engine = engine
        try:
            Base.metadata.create_all(engine)
            with httpx.Client(
                base_url=cfg.laya_url,
                timeout=cfg.laya_timeout,
                transport=laya_transport,
                trust_env=False,
            ) as client:
                api.state.router = get_router(cfg, metrics, client)
                yield
        finally:
            engine.dispose()

    api = FastAPI(title="Arbiter Lite", version=cfg.app_version, lifespan=lifespan)
    api.middleware("http")(metrics.middleware)

    def decide(content: str) -> RouteResult:
        result: RouteResult = api.state.router.route(content)
        metrics.routes.labels(result.choice, result.backend).inc()
        return result

    @api.get("/")
    def root() -> dict[str, str]:
        return {"service": "arbiter-lite", "version": cfg.app_version}

    @api.get("/health")
    def health(db: DB) -> Response:
        try:
            db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            LOGGER.warning("Database health check failed")
            return JSONResponse({"status": "error"}, status_code=503)
        return JSONResponse({"status": "ok", "db": "ok", "version": cfg.app_version})

    @api.post("/route")
    def route(body: RouteRequest) -> RouteResult:
        return decide(body.request)

    @api.post("/chats", response_model=ChatView, status_code=201)
    def new_chat(body: ChatCreate, db: DB) -> Chat:
        chat = Chat(title=body.title)
        db.add(chat)
        db.commit()
        db.refresh(chat)
        return chat

    @api.get("/chats/{chat_id}", response_model=ChatView)
    def get_chat(chat_id: int, db: DB) -> Chat:
        return require_chat(db, chat_id)

    @api.post("/chats/{chat_id}/clear")
    def clear_chat(chat_id: int, db: DB) -> ClearResult:
        return clear_messages(db, chat_id)

    @api.post("/chats/{chat_id}/messages")
    def send_message(chat_id: int, body: MessageCreate, db: DB) -> MessagePair | ClearResult:
        content = body.content.strip()
        if content == "/clear":
            return clear_messages(db, chat_id)
        require_chat(db, chat_id)
        if not content:
            raise HTTPException(422, "Empty message")
        reply = None
        if content.split(maxsplit=1)[0] == "/reply":
            match = REPLY.fullmatch(content)
            if match is None or not 1 <= int(match[1]) <= 2_147_483_647:
                raise HTTPException(400, "Use /reply <message_id> <text>")
            reply = require_message(db, int(match[1]))
            if reply.chat_id != chat_id:
                raise HTTPException(400, "Message belongs to another chat")
            content = match[2].strip()

        active = db.scalar(
            select(func.count())
            .select_from(Message)
            .where(Message.chat_id == chat_id, Message.superseded.is_(False))
        )
        decision = decide(content)
        domains = ",".join(decision.domains) or "none"
        stub = f"[mode={decision.choice} domains={domains}] context: {active} active messages"
        if reply is not None:
            snippet = " ".join(reply.content.split())[:120]
            stub += f'; reply_to=#{reply.id}: "{snippet}"'
        metadata = {
            "chat_id": chat_id,
            "reply_to_id": reply.id if reply else None,
            "route": decision.choice,
            "domains": decision.domains,
            "router_backend": decision.backend,
        }
        user = Message(role="user", content=content, **metadata)
        assistant = Message(role="assistant", content=stub, **metadata)
        db.add_all([user, assistant])
        db.commit()
        return MessagePair(
            user=MessageView.model_validate(user), assistant=MessageView.model_validate(assistant)
        )

    @api.get("/chats/{chat_id}/messages", response_model=list[MessageView])
    def list_messages(chat_id: int, db: DB, include_superseded: bool = False) -> list[Message]:
        require_chat(db, chat_id)
        query = select(Message).where(Message.chat_id == chat_id).order_by(Message.id)
        if not include_superseded:
            query = query.where(Message.superseded.is_(False))
        return list(db.scalars(query))

    @api.get("/messages/{message_id}", response_model=MessageView)
    def get_message(message_id: int, db: DB) -> Message:
        return require_message(db, message_id)

    @api.get("/metrics", response_class=Response)
    def scrape() -> Response:
        return metrics.response()

    return api


app = create_app()
