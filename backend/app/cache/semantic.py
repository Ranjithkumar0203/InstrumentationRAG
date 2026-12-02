import hashlib
import json
import logging
import redis
from app.core.config import get_settings

log = logging.getLogger(__name__)

def client():
    return redis.from_url(get_settings().redis_url, decode_responses=True, socket_connect_timeout=1)

def cache_key(tenant: str, query: str, doc: str | None):
    # Exact-match cache only; similarity-based semantic caching is a future feature.
    digest = hashlib.sha256(query.strip().lower().encode()).hexdigest()
    return f'rag:v1:{tenant}:{doc or "general"}:{digest}'

def get(tenant: str, query: str, doc: str | None):
    try:
        raw = client().get(cache_key(tenant, query, doc))
        return json.loads(raw) if raw else None
    except redis.RedisError:
        log.warning('Redis unavailable: continuing without cache')
        return None

def put(tenant: str, query: str, doc: str | None, response: dict):
    try:
        client().setex(cache_key(tenant, query, doc), 3600, json.dumps(response))
    except redis.RedisError:
        log.warning('Redis unavailable: skipping cache write')
