import json
import logging
import sys

from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from starlette.datastructures import MutableHeaders

from prometheus_client import Counter, Histogram

from app.config.workflow_config import (
    workflow_config
)


# Structured JSON logging

class JsonFormatter(logging.Formatter):

    def format(self, record):

        log_data = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "level": record.levelname,

            "logger": record.name,

            "message": record.getMessage()
        }

        request_data = getattr(
            record,
            "request_data",
            None
        )

        if request_data:

            log_data.update(request_data)

        return json.dumps(
            log_data,
            default=str
        )


# Configure application logger

def configure_logging():

    logger = logging.getLogger("ai_assistant")

    logger.setLevel(
        getattr(
            logging,
            workflow_config.LOG_LEVEL,
            logging.INFO
        )
    )

    handler = logging.StreamHandler(
        sys.stdout
    )

    handler.setFormatter(JsonFormatter())

    logger.handlers.clear()

    logger.addHandler(handler)

    logger.propagate = False

    return logger


logger = configure_logging()


# Prometheus metrics

REQUEST_COUNT = Counter(
    "ai_http_requests_total",
    "Total HTTP requests",
    [
        "method",
        "endpoint",
        "status"
    ]
)


REQUEST_DURATION = Histogram(
    "ai_http_request_duration_seconds",
    "HTTP request duration in seconds",
    [
        "method",
        "endpoint"
    ],
    buckets=(
        0.1,
        0.5,
        1,
        2,
        5,
        10,
        15,
        30,
        60,
        120,
        300
    )
)


INCOMPLETE_REQUESTS = Counter(
    "ai_http_incomplete_requests_total",
    "Requests without a completed response",
    ["endpoint"]
)


STREAM_ERRORS = Counter(
    "ai_workflow_stream_errors_total",
    "Errors reported during workflow streaming"
)
CACHE_REQUESTS = Counter(
    "ai_cache_requests_total",
    "Redis cache operations",
    ["cache", "result"]
)

LOGIN_RATE_LIMITED = Counter(
    "ai_login_rate_limited_total",
    "Login requests rejected by rate limiting"
)

RETRIEVAL_DURATION = Histogram(
    "ai_retrieval_duration_seconds",
    "Document retrieval duration",
    ["strategy"],
    buckets=(
        0.01, 0.05, 0.1, 0.25,
        0.5, 1, 2, 5, 10, 30
    )
)
WORKFLOW_RECOVERY = Counter(
    "ai_workflow_recovery_total",
    "Workflow recovery attempts",
    ["result"]
)

# Request tracking middleware

class ObservabilityMiddleware:

    def __init__(self, app):

        self.app = app

    async def __call__(
        self,
        scope,
        receive,
        send
    ):

        if scope["type"] != "http":

            await self.app(
                scope,
                receive,
                send
            )

            return

        if scope["path"] == "/metrics":

            await self.app(
                scope,
                receive,
                send
            )

            return

        request_id = str(uuid4())

        scope.setdefault(
            "state",
            {}
        )["request_id"] = request_id

        start_time = perf_counter()

        status_code = 500

        completed = False

        method = scope["method"]

        if method not in {
            "GET", "POST", "PUT", "PATCH",
            "DELETE", "OPTIONS", "HEAD"
        }:

            method = "OTHER"

        async def send_wrapper(message):

            nonlocal status_code
            nonlocal completed

            if message["type"] == "http.response.start":

                status_code = message["status"]

                headers = MutableHeaders(
                    scope=message
                )

                headers["X-Request-ID"] = request_id

            await send(message)

            if (
                message["type"] == "http.response.body"
                and not message.get("more_body", False)
            ):

                completed = True

        try:

            await self.app(
                scope,
                receive,
                send_wrapper
            )

        finally:

            duration = (
                perf_counter() - start_time
            )

            route = scope.get("route")

            endpoint = getattr(
                route,
                "path",
                "unmatched"
            )

            if workflow_config.METRICS_ENABLED:

                REQUEST_COUNT.labels(
                    method=method,
                    endpoint=endpoint,
                    status=str(status_code)
                ).inc()

                REQUEST_DURATION.labels(
                    method=method,
                    endpoint=endpoint
                ).observe(duration)

                if not completed:

                    INCOMPLETE_REQUESTS.labels(
                        endpoint=endpoint
                    ).inc()

            log_level = (
                logging.ERROR
                if status_code >= 500
                else logging.WARNING
                if not completed or status_code >= 400
                else logging.INFO
            )

            logger.log(
                log_level,
                "HTTP request finished",
                extra={
                    "request_data": {
                        "request_id": request_id,
                        "method": method,
                        "endpoint": endpoint,
                        "status_code": status_code,
                        "duration_ms": round(
                            duration * 1000,
                            2
                        ),
                        "response_completed": completed
                    }
                }
            )