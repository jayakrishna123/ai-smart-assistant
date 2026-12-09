import os
from dotenv import load_dotenv

load_dotenv()


class WorkflowConfig:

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