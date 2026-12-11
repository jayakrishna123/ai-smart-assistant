import json
import hashlib

from threading import Lock
from uuid import uuid4
from contextlib import contextmanager

import redis

from redis.exceptions import RedisError

from fastapi import HTTPException

from app.config.workflow_config import workflow_config

from app.utils.observability import (
    CACHE_REQUESTS,
    LOGIN_RATE_LIMITED
)


redis_client = redis.Redis.from_url(
    workflow_config.REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1
)


# Common cache key generator

def build_cache_key(namespace: str, payload: dict):

    serialized = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False
    )

    digest = hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()

    return f"ai-assistant:{namespace}:{digest}"


# Record cache metrics

def record_cache_metric(cache: str, result: str):

    if workflow_config.METRICS_ENABLED:

        CACHE_REQUESTS.labels(
            cache=cache,
            result=result
        ).inc()


# Retrieve cached data

def get_cache(key: str, namespace: str):

    if not workflow_config.REDIS_ENABLED:
        return None

    try:

        value = redis_client.get(key)

        if value is None:

            record_cache_metric(namespace, "miss")

            return None

        result = json.loads(value)

        record_cache_metric(namespace, "hit")

        return result

    except (RedisError, ValueError):

        record_cache_metric(namespace, "error")

        return None


# Store cached data with expiration

def set_cache(
    key: str,
    value,
    namespace: str,
    ttl: int | None = None
):

    if not workflow_config.REDIS_ENABLED:
        return

    try:

        redis_client.set(
            key,
            json.dumps(value, ensure_ascii=False),
            ex=(
                ttl if ttl is not None
                else workflow_config.CACHE_TTL_SECONDS
            )
        )

    except (RedisError, ValueError, TypeError):

        record_cache_metric(namespace, "error")


# Document cache version
# Local single-process coordination

_version_lock = Lock()

_document_version = uuid4().hex

_active_document_writes = 0


def get_document_cache_version():

    with _version_lock:

        if _active_document_writes:
            return None

        return _document_version


@contextmanager
def document_index_update():

    global _document_version
    global _active_document_writes

    with _version_lock:

        _active_document_writes += 1
        _document_version = uuid4().hex

    try:

        yield

    finally:

        with _version_lock:

            _document_version = uuid4().hex
            _active_document_writes -= 1


# Atomic fixed-window rate limiter

RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])

if count == 1 or redis.call('TTL', KEYS[1]) < 0 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end

return {count, redis.call('TTL', KEYS[1])}
"""


def check_login_rate_limit(client_ip: str):

    if not workflow_config.REDIS_ENABLED:

        if workflow_config.APP_ENV == "development":
            return

        raise HTTPException(
            status_code=503,
            detail="Login protection unavailable"
        )

    key = build_cache_key(
        "login-rate",
        {"client_ip": client_ip}
    )

    try:

        count, ttl = redis_client.eval(
            RATE_LIMIT_SCRIPT,
            1,
            key,
            workflow_config.LOGIN_RATE_WINDOW_SECONDS
        )

    except RedisError:

        raise HTTPException(
            status_code=503,
            detail="Authentication temporarily unavailable"
        )

    if count > workflow_config.LOGIN_RATE_LIMIT:

        if workflow_config.METRICS_ENABLED:
            LOGIN_RATE_LIMITED.inc()

        raise HTTPException(
            status_code=429,
            detail="Too many login attempts. Try again later.",
            headers={
                "Retry-After": str(max(1, ttl))
            }
        )