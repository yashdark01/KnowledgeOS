"""Authentication port (local JWT+bcrypt / Supabase Auth / AWS Cognito / SSO)."""

from __future__ import annotations

from typing import Protocol


class AuthProvider(Protocol):
    def hash_password(self, password: str) -> str: ...

    def verify_password(self, password: str, password_hash: str) -> bool: ...

    def create_access_token(self, *, user_id: str, email: str) -> str: ...

    def decode_access_token(self, token: str) -> dict[str, str]: ...
