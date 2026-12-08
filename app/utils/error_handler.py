from fastapi import HTTPException
from google.genai.errors import APIError


def handle_workflow_error(error: Exception):

    current = error
    visited = set()

    while current and id(current) not in visited:

        visited.add(id(current))

        if isinstance(current, APIError):

            if current.code == 503:

                return HTTPException(
                    status_code=503,
                    detail=(
                        "AI service is temporarily "
                        "unavailable."
                    )
                )

            if current.code == 429:

                return HTTPException(
                    status_code=503,
                    detail=(
                        "AI service usage limit reached."
                    )
                )

        current = (
            current.__cause__
            or current.__context__
        )

    return HTTPException(
        status_code=500,
        detail="Multi-agent workflow failed"
    )