import os
from dotenv import load_dotenv

load_dotenv()


class WorkflowConfig:
    APP_ENV = os.getenv(
        "APP_ENV",
        "development"
    ).strip().lower()

    APP_VERSION = os.getenv(
        "APP_VERSION",
        "10.0.0"
    )

    LOG_LEVEL = os.getenv(
        "LOG_LEVEL",
        "INFO"
    ).strip().upper()
        # Authentication configuration

    JWT_SECRET_KEY = os.getenv(
        "JWT_SECRET_KEY",
        ""
    )

    JWT_EXPIRY_MINUTES = int(
        os.getenv(
            "JWT_EXPIRY_MINUTES",
            "60"
        )
    )

    JWT_ALGORITHM = os.getenv(
        "JWT_ALGORITHM",
        "HS256"
    )
        # Redis configuration

    REDIS_ENABLED = (
        os.getenv("REDIS_ENABLED", "true").lower()
        == "true"
    )

    REDIS_URL = os.getenv(
        "REDIS_URL",
        "redis://127.0.0.1:6379/0"
    )

    CACHE_TTL_SECONDS = int(
        os.getenv("CACHE_TTL_SECONDS", "300")
    )

    LOGIN_RATE_LIMIT = int(
        os.getenv("LOGIN_RATE_LIMIT", "5")
    )

    LOGIN_RATE_WINDOW_SECONDS = int(
        os.getenv("LOGIN_RATE_WINDOW_SECONDS", "60")
    )

    METRICS_ENABLED = (
        os.getenv(
            "METRICS_ENABLED",
            "true"
        ).lower() == "true"
    )

    MAX_CORRECTION_ATTEMPTS = int(
        os.getenv("MAX_CORRECTION_ATTEMPTS", "2")
    )

    MAX_LLM_RETRIES = int(
        os.getenv("MAX_LLM_RETRIES", "3")
    )

    RETRY_BASE_DELAY_SECONDS = float(
        os.getenv("RETRY_BASE_DELAY_SECONDS", "2")
    )

    APPROVAL_EXPIRY_MINUTES = int(
        os.getenv("APPROVAL_EXPIRY_MINUTES", "15")
    )
    FALLBACK_MODEL = os.getenv(
        "FALLBACK_MODEL",
        ""
    ).strip()
    VALIDATION_ENABLED = (
        os.getenv("VALIDATION_ENABLED", "true").lower()
        == "true"
    )

    VALIDATE_GENERAL_RESPONSES = (
        os.getenv(
            "VALIDATE_GENERAL_RESPONSES", "false"
        ).lower()
        == "true"
    )
    LLM_REQUEST_TIMEOUT_SECONDS = float(
        os.getenv(
            "LLM_REQUEST_TIMEOUT_SECONDS",
            "30"
        )
    )


workflow_config = WorkflowConfig()