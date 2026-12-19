"""Authentication routes: register, login, and current user profile."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from knowledgeos.api.deps import get_auth_service, get_current_context
from knowledgeos.api.schemas import AuthResponse, LoginRequest, RegisterRequest
from knowledgeos.domain.models import AuthContext, User
from knowledgeos.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    auth: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthResponse:
    user, token = await auth.register(
        email=payload.email, password=payload.password, full_name=payload.full_name
    )
    return AuthResponse(access_token=token, user=user)


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    auth: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthResponse:
    user, token = await auth.login(email=payload.email, password=payload.password)
    return AuthResponse(access_token=token, user=user)


@router.get("/me", response_model=User)
async def me(ctx: Annotated[AuthContext, Depends(get_current_context)]) -> User:
    return User(user_id=ctx.user_id, email=ctx.email, full_name=ctx.full_name)
