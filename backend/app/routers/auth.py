from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import create_token, get_current_user_optional, hash_password, require_user, verify_password
from app.db import get_session
from app.models import User, UserSettings

router = APIRouter(prefix="/api/auth", tags=["auth"])


class AuthIn(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=4, max_length=128)


class UserOut(BaseModel):
    id: int
    username: str


class TokenOut(BaseModel):
    token: str
    user: UserOut


@router.post("/register", response_model=TokenOut)
async def register(body: AuthIn, session: AsyncSession = Depends(get_session)):
    exists = await session.execute(select(User).where(User.username == body.username))
    if exists.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="User already exists")
    user = User(username=body.username, password_hash=hash_password(body.password))
    session.add(user)
    await session.flush()
    session.add(UserSettings(user_id=user.id))
    await session.commit()
    await session.refresh(user)
    return TokenOut(token=create_token(user.id, user.username), user=UserOut(id=user.id, username=user.username))


@router.post("/login", response_model=TokenOut)
async def login(body: AuthIn, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(User).where(User.username == body.username))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return TokenOut(token=create_token(user.id, user.username), user=UserOut(id=user.id, username=user.username))


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(require_user)):
    return UserOut(id=user.id, username=user.username)


@router.get("/users", response_model=list[UserOut])
async def list_users(
    _: User = Depends(require_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(User).order_by(User.id))
    return [UserOut(id=u.id, username=u.username) for u in result.scalars().all()]


@router.get("/session")
async def session_info(user: User | None = Depends(get_current_user_optional)):
    if user is None:
        return {"authenticated": False}
    return {"authenticated": True, "user": {"id": user.id, "username": user.username}}
