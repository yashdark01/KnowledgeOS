"""Authentication & user identity service (JWT + bcrypt via AuthProvider port)."""

from __future__ import annotations

from uuid import uuid4

from knowledgeos.domain.errors import AuthenticationError
from knowledgeos.domain.models import AuthContext, User, UserWithSecret
from knowledgeos.ports.auth import AuthProvider
from knowledgeos.ports.repository import MetadataRepository


class AuthService:
    def __init__(self, repo: MetadataRepository, auth: AuthProvider) -> None:
        self._repo = repo
        self._auth = auth

    async def register(self, *, email: str, password: str, full_name: str = "") -> tuple[User, str]:
        user_id = f"usr_{uuid4().hex[:16]}"
        record = UserWithSecret(
            user_id=user_id,
            email=email.strip().lower(),
            password_hash=self._auth.hash_password(password),
            full_name=full_name.strip(),
        )
        user = await self._repo.create_user(record)
        token = self._auth.create_access_token(user_id=user.user_id, email=user.email)
        return user, token

    async def login(self, *, email: str, password: str) -> tuple[User, str]:
        record = await self._repo.get_user_by_email(email.strip().lower())
        if record is None or not self._auth.verify_password(password, record.password_hash):
            raise AuthenticationError("Invalid email or password.")
        if record.status != "active":
            raise AuthenticationError("This account is not active.")
        token = self._auth.create_access_token(user_id=record.user_id, email=record.email)
        user = User(**record.model_dump(exclude={"password_hash"}))
        return user, token

    async def resolve_context(self, token: str, *, trace_id: str = "") -> AuthContext:
        claims = self._auth.decode_access_token(token)
        user = await self._repo.get_user_by_id(claims["user_id"])
        if user is None or user.status != "active":
            raise AuthenticationError("User account not found or inactive.")
        return AuthContext(
            user_id=user.user_id,
            email=user.email,
            full_name=user.full_name,
            trace_id=trace_id,
        )
