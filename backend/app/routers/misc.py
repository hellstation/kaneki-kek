from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_user
from app.db import get_session
from app.models import Message, User, UserSettings

router = APIRouter(prefix="/api", tags=["misc"])


class SettingsIn(BaseModel):
    export_format: str = "json"
    auto_expand: bool = True


class SettingsOut(BaseModel):
    export_format: str
    auto_expand: bool


class MessageOut(BaseModel):
    id: int
    title: str
    body: str
    read: bool
    created_at: str


@router.get("/settings", response_model=SettingsOut)
async def get_settings(user: User = Depends(require_user), session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(UserSettings).where(UserSettings.user_id == user.id))
    row = result.scalar_one_or_none()
    if row is None:
        row = UserSettings(user_id=user.id)
        session.add(row)
        await session.commit()
        await session.refresh(row)
    return SettingsOut(export_format=row.export_format, auto_expand=row.auto_expand)


@router.put("/settings", response_model=SettingsOut)
async def put_settings(
    body: SettingsIn,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(get_session),
):
    if body.export_format not in {"json", "txt", "md"}:
        raise HTTPException(status_code=400, detail="Format must be json, txt, or md")
    result = await session.execute(select(UserSettings).where(UserSettings.user_id == user.id))
    row = result.scalar_one_or_none()
    if row is None:
        row = UserSettings(user_id=user.id, export_format=body.export_format, auto_expand=body.auto_expand)
        session.add(row)
    else:
        row.export_format = body.export_format
        row.auto_expand = body.auto_expand
    await session.commit()
    return SettingsOut(export_format=row.export_format, auto_expand=row.auto_expand)


@router.get("/messages", response_model=list[MessageOut])
async def list_messages(user: User = Depends(require_user), session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Message).where(Message.user_id == user.id).order_by(Message.created_at.desc()).limit(50)
    )
    rows = result.scalars().all()
    return [
        MessageOut(
            id=m.id,
            title=m.title,
            body=m.body,
            read=m.read,
            created_at=m.created_at.isoformat() if m.created_at else "",
        )
        for m in rows
    ]


@router.post("/messages/{message_id}/read")
async def mark_read(
    message_id: int,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(get_session),
):
    await session.execute(
        update(Message).where(Message.id == message_id, Message.user_id == user.id).values(read=True)
    )
    await session.commit()
    return {"ok": True}
