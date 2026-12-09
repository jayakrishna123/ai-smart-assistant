import asyncio
import logging
import random

from google.genai.errors import APIError

from app.config.workflow_config import (
    workflow_config
)

logger = logging.getLogger(__name__)


def get_api_error(error):

    current = error
    visited = set()

    while current and id(current) not in visited:

        visited.add(id(current))

        if isinstance(current, APIError):
            return current

        current = (
            current.__cause__
            or current.__context__
        )

    return None


def is_retryable_error(error):

    api_error = get_api_error(error)

    if api_error is not None:

        return api_error.code in {
            429,
            500,
            502,
            503,
            504
        }

    return isinstance(
        error,
        (TimeoutError, ConnectionError)
    )


async def execute_with_retry(operation):

    max_retries = workflow_config.MAX_LLM_RETRIES

    base_delay = (
        workflow_config.RETRY_BASE_DELAY_SECONDS
    )

    for attempt in range(max_retries + 1):

        try:

            return await asyncio.wait_for(
                operation(),
                timeout=(
                    workflow_config.LLM_REQUEST_TIMEOUT_SECONDS
                )
            )

        except Exception as error:

            if (
                not is_retryable_error(error)
                or attempt >= max_retries
            ):
                raise

            delay = min(
                base_delay * (2 ** attempt),
                30
            )

            delay += random.uniform(0, 1)

            logger.warning(
                "Temporary LLM failure. "
                "Retry %s/%s in %.2f seconds. "
                "Error type: %s",
                attempt + 1,
                max_retries,
                delay,
                type(error).__name__
            )

            await asyncio.sleep(delay)