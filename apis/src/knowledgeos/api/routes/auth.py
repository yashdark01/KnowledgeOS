"""Authentication routes: register, login, and current user profile."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from knowledgeos.api.deps import get_auth_service, get_container, get_current_context
from knowledgeos.api.schemas import AuthResponse, LoginRequest, RegisterRequest
from knowledgeos.container import Container
from knowledgeos.domain.errors import AuthenticationError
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
async def me(
    ctx: Annotated[AuthContext, Depends(get_current_context)],
    c: Annotated[Container, Depends(get_container)],
) -> User:
    user = await c.repository().get_user_by_id(ctx.user_id)
    if user is None or user.status != "active":
        raise AuthenticationError("User account not found or inactive.")
    return user
