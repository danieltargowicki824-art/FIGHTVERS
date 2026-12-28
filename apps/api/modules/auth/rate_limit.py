import os
import time
from collections import defaultdict, deque
from typing import Any


class LoginRateLimiter:
    def __init__(
        self,
        max_attempts: int = 5,
        window_seconds: int = 60,
        redis_url: str | None = None,
        key_prefix: str = "fightverse:login_rl:",
    ) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.redis_url = redis_url if redis_url is not None else os.getenv("REDIS_URL", "").strip()
        self.key_prefix = key_prefix
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._redis: Any = None
        self._redis_init_attempted = False

    def _get_redis(self) -> Any:
        if not self.redis_url:
            return None
        if self._redis is not None:
            return self._redis
        if self._redis_init_attempted:
            return None
        self._redis_init_attempted = True
        try:
            import redis  # type: ignore[import-not-found]

            client = redis.Redis.from_url(self.redis_url, decode_responses=True, socket_timeout=0.5)
            client.ping()
            self._redis = client
            return self._redis
        except Exception:
            self._redis = None
            return None

    def check_and_record(self, key: str) -> bool:
        client = self._get_redis()
        if client is not None:
            try:
                redis_key = f"{self.key_prefix}{key}"
                count = client.incr(redis_key)
                if count == 1:
                    client.expire(redis_key, self.window_seconds)
                return int(count) <= self.max_attempts
            except Exception:
                # Fallback do pamięci lokalnej przy chwilowym problemie z Redisem
                pass

        now = time.monotonic()
        bucket = self._attempts[key]
        while bucket and (now - bucket[0]) > self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.max_attempts:
            return False
        bucket.append(now)
        return True

    def reset(self) -> None:
        self._attempts.clear()
        client = self._get_redis()
        if client is not None:
            try:
                keys = list(client.scan_iter(match=f"{self.key_prefix}*"))
                if keys:
                    client.delete(*keys)
            except Exception:
                pass


login_rate_limiter = LoginRateLimiter(max_attempts=5, window_seconds=60)