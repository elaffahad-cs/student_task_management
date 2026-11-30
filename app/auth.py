"""
Supabase JWT Authentication Middleware
—————————————
Validates Supabase-issued JWT tokens on protected endpoints.
Supports:
  - ES256 / RS256 (current Supabase signing keys, verified via JWKS)
  - HS256 (legacy shared secret, kept for older tokens)
"""

import json
import os
import time
import urllib.request
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from pydantic import BaseModel

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_JWT_SECRET = os.environ.get("SUPABASE_JWT_SECRET")
JWKS_URL = f"{SUPABASE_URL}/auth/v1/.well-known/jwks.json"

security = HTTPBearer(auto_error=False)

# Cache the public keys for one hour
_jwks_cache = {"keys": None, "fetched_at": 0.0}

class AuthenticatedUser(BaseModel):
    """Represents the decoded user from the JWT."""
    user_id: str
    email: Optional[str] = None
    role: str = "authenticated"

def _get_jwks_keys() -> list:
    now = time.time()
    if _jwks_cache["keys"] is None or now - _jwks_cache["fetched_at"] > 3600:
        with urllib.request.urlopen(JWKS_URL, timeout=5) as resp:
            _jwks_cache["keys"] = json.loads(resp.read())["keys"]
        _jwks_cache["fetched_at"] = now
    return _jwks_cache["keys"]

def _find_jwk(kid: Optional[str]) -> Optional[dict]:
    for key in _get_jwks_keys():
        if key.get("kid") == kid:
            return key
    return None

def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> AuthenticatedUser:
    """
    Validates the Supabase JWT and returns the authenticated user.
    Raises HTTP 401 if the token is missing, expired, or invalid.
    """
    if credentials is None:
        raise _unauthorized("Missing authentication token.")

    token = credentials.credentials

    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg")

        if alg == "HS256":
            if not SUPABASE_JWT_SECRET:
                raise _unauthorized("Server is missing SUPABASE_JWT_SECRET.")
            key = SUPABASE_JWT_SECRET
        elif alg in ("ES256", "RS256"):
            key = _find_jwk(header.get("kid"))
            if key is None:
                raise _unauthorized("Unknown signing key.")
        else:
            raise _unauthorized(f"Unsupported token algorithm: {alg}")

        payload = jwt.decode(
            token,
            key,
            algorithms=[alg],
            audience="authenticated",
        )
    except HTTPException:
        raise
    except (JWTError, ValueError, urllib.error.URLError) as e:
        raise _unauthorized(f"Invalid or expired token: {str(e)}")

    user_id = payload.get("sub")
    if not user_id:
        raise _unauthorized("Token missing 'sub' claim.")

    return AuthenticatedUser(
        user_id=user_id,
        email=payload.get("email"),
        role=payload.get("role", "authenticated"),
    )