import logging
import asyncio

from app.utils.retry_utils import (
    execute_with_retry,
    is_retryable_error
)

logger = logging.getLogger(__name__)


async def invoke_resilient(
    primary_model,
    messages,
    fallback_model=None
):

    try:

        response = await execute_with_retry(
            lambda: primary_model.ainvoke(messages)
        )

        return response, False

    except Exception as error:

        if (
            fallback_model is None
            or not is_retryable_error(error)
        ):
            raise

        logger.warning(
            "Primary model unavailable. "
            "Switching to fallback model."
        )

        response = await execute_with_retry(
            lambda: fallback_model.ainvoke(messages)
        )

        return response, True

def invoke_resilient_sync(
    primary_model,
    messages,
    fallback_model=None
):

    return asyncio.run(
        invoke_resilient(
            primary_model=primary_model,
            messages=messages,
            fallback_model=fallback_model
        )
    )