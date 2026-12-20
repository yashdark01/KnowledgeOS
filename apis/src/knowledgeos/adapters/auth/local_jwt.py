"""Local JWT + bcrypt authentication adapter behind the `AuthProvider` port."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from knowledgeos.domain.errors import AuthenticationError, ProviderNotConfiguredError


class LocalJWTAuthProvider:
    def __init__(
        self,
        *,
        secret_key: str,
        algorithm: str = "HS256",
        expire_minutes: int = 60,
    ) -> None:
        if not secret_key or len(secret_key) < 16:
            raise ProviderNotConfiguredError(
                "JWT_SECRET_KEY must be set to at least 16 characters."
            )
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expire_minutes = expire_minutes

    def hash_password(self, password: str) -> str:
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        return hashed.decode("utf-8")

    def verify_password(self, password: str, password_hash: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except ValueError:
            return False

    def create_access_token(self, *, user_id: str, email: str) -> str:
        now = datetime.now(UTC)
        payload = {
            "sub": user_id,
            "email": email,
            "iat": now,
            "exp": now + timedelta(minutes=self._expire_minutes),
        }
        token: str = jwt.encode(payload, self._secret_key, algorithm=self._algorithm)
        return token

    def decode_access_token(self, token: str) -> dict[str, str]:
        try:
            decoded = jwt.decode(token, self._secret_key, algorithms=[self._algorithm])
        except jwt.PyJWTError as exc:
            raise AuthenticationError("Invalid or expired authentication token.") from exc
        sub = decoded.get("sub")
        email = decoded.get("email")
        if not isinstance(sub, str) or not isinstance(email, str):
            raise AuthenticationError("Authentication token is missing required claims.")
        return {"user_id": sub, "email": email}
