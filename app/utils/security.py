from datetime import datetime, timedelta, timezone

import jwt

from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from app.config.workflow_config import workflow_config
from app.database.database import pool

from fastapi import Request
# Security configuration

SECRET_KEY = workflow_config.JWT_SECRET_KEY

ALGORITHM = workflow_config.JWT_ALGORITHM

TOKEN_EXPIRY = workflow_config.JWT_EXPIRY_MINUTES

TOKEN_ISSUER = "ai-smart-assistant"

TOKEN_AUDIENCE = "ai-smart-assistant-api"


if len(SECRET_KEY.encode("utf-8")) < 32:

    raise RuntimeError(
        "JWT_SECRET_KEY must contain at least 32 bytes."
    )


if ALGORITHM != "HS256":

    raise RuntimeError(
        "Unsupported JWT algorithm."
    )


if TOKEN_EXPIRY <= 0:

    raise RuntimeError(
        "JWT expiry must be greater than zero."
    )


# Password hashing

password_hasher = PasswordHash.recommended()


# Used when an account does not exist

DUMMY_HASH = password_hasher.hash(
    "unused-placeholder-password"
)


# Bearer authentication

bearer_scheme = HTTPBearer(
    auto_error=False
)


def hash_password(password: str) -> str:

    return password_hasher.hash(password)


def verify_password(
    password: str,
    hashed_password: str
) -> bool:

    return password_hasher.verify(
        password,
        hashed_password
    )


# Create JWT access token

def create_access_token(
    employee_id: str
) -> str:

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=TOKEN_EXPIRY
    )

    payload = {
        "sub": employee_id,
        "iat": now,
        "exp": expires_at,
        "iss": TOKEN_ISSUER,
        "aud": TOKEN_AUDIENCE
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# Common unauthorized response

def unauthorized():

    return HTTPException(
        status_code=401,
        detail="Invalid or expired credentials",
        headers={
            "WWW-Authenticate": "Bearer"
        }
    )


# Decode and verify JWT

def decode_access_token(token: str) -> str:

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            issuer=TOKEN_ISSUER,
            audience=TOKEN_AUDIENCE,
            options={
                "require": [
                    "sub",
                    "iat",
                    "exp",
                    "iss",
                    "aud"
                ]
            }
        )

        employee_id = payload.get("sub")

        if (
            not isinstance(employee_id, str)
            or not employee_id
        ):

            raise unauthorized()

        return employee_id

    except InvalidTokenError:

        raise unauthorized()


# Retrieve authenticated employee

def get_current_user(
    credentials: HTTPAuthorizationCredentials
    | None = Depends(bearer_scheme)
):

    if credentials is None:

        raise unauthorized()

    employee_id = decode_access_token(
        credentials.credentials
    )

    with pool.connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    e.employee_id,
                    e.name,
                    e.department,
                    e.designation,
                    a.email,
                    a.role
                FROM employees e
                INNER JOIN employee_auth a
                    ON e.employee_id = a.employee_id
                WHERE e.employee_id = %s
                AND e.is_active = TRUE
                """,
                (employee_id,)
            )

            user = cursor.fetchone()

    if not user:

        raise unauthorized()

    return user


# Admin authorization

def require_admin(
    user: dict = Depends(get_current_user)
):

    if user["role"] != "admin":

        raise HTTPException(
            status_code=403,
            detail="Administrator access required"
        )

    return user


# Application-wide authorization

def protect_application(
    request: Request,
    credentials: HTTPAuthorizationCredentials
    | None = Depends(bearer_scheme)
):

    route = request.scope.get("route")

    route_path = getattr(route, "path", "")

    endpoint = (
        request.method,
        route_path
    )

    # These endpoints manage their own authentication

    auth_endpoints = {
        ("POST", "/auth/login"),
        ("GET", "/auth/me"),
        ("GET", "/auth/admin/check")
    }

    if endpoint in auth_endpoints:
        return

    # Verify authenticated employee

    user = get_current_user(credentials)

    # Protect the existing shared AI workspace

    if user["role"] != "admin":

        raise HTTPException(
            status_code=403,
            detail="Administrator access required"
        )

    return user