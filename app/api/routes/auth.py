from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from app.database.database import pool

from app.config.workflow_config import (
    workflow_config
)

from app.schemas.schemas import (
    LoginRequest,
    LoginResponse,
    AuthUser
)

from app.utils.security import (
    verify_password,
    create_access_token,
    get_current_user,
    require_admin,
    DUMMY_HASH
)
from fastapi import Request

from app.services.redis_service import (
    check_login_rate_limit
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# Employee login

@router.post(
    "/login",
    response_model=LoginResponse
)
def login(
    request: LoginRequest,
    http_request: Request
):

    client_ip = (
        http_request.client.host
        if http_request.client
        else "unknown"
    )

    check_login_rate_limit(client_ip)

    username = request.username.strip()

    with pool.connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    e.employee_id,
                    e.name,
                    e.department,
                    e.designation,
                    e.is_active,
                    a.email,
                    a.password_hash,
                    a.role
                FROM employees e
                INNER JOIN employee_auth a
                    ON e.employee_id = a.employee_id
                WHERE (
                    e.employee_id = %s
                    OR LOWER(a.email) = %s
                )
                """,
                (
                    username.upper(),
                    username.lower()
                )
            )

            employee = cursor.fetchone()


    stored_hash = (
        employee["password_hash"]
        if employee
        else DUMMY_HASH
    )


    password_valid = verify_password(
        request.password,
        stored_hash
    )


    if (
        not employee
        or not password_valid
        or not employee["is_active"]
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )


    access_token = create_access_token(
        employee["employee_id"]
    )


    # Update last successful login

    with pool.connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                UPDATE employee_auth
                SET last_login = CURRENT_TIMESTAMP
                WHERE employee_id = %s
                """,
                (employee["employee_id"],)
            )


    return {
        "access_token": access_token,

        "token_type": "bearer",

        "expires_in": (
            workflow_config.JWT_EXPIRY_MINUTES * 60
        ),

        "user": {
            "employee_id": employee["employee_id"],
            "name": employee["name"],
            "department": employee["department"],
            "designation": employee["designation"],
            "email": employee["email"],
            "role": employee["role"]
        }
    }


# Authenticated employee profile

@router.get(
    "/me",
    response_model=AuthUser
)
def get_profile(
    user: dict = Depends(get_current_user)
):

    return user


# Verify role-based access

@router.get("/admin/check")
def check_admin_access(
    user: dict = Depends(require_admin)
):

    return {
        "message": "Administrator access granted",
        "employee_id": user["employee_id"],
        "role": user["role"]
    }