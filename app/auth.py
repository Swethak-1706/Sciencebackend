from __future__ import annotations

import os

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


bearer_scheme = HTTPBearer(auto_error=True)


def _resolve_user_id(payload: dict) -> str | None:
    for key in ("user_id", "sub", "id", "uid"):
        value = payload.get(key)
        if value is not None and str(value).strip():
            return str(value)
    return None


def verify_and_extract_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> str:
    token = credentials.credentials
    secret = os.getenv("JWT_SECRET_KEY", "dev-secret-key")

    try:
        decoded = jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid JWT token",
        ) from exc

    user_id = _resolve_user_id(decoded)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="JWT token missing user_id",
        )

    return user_id
