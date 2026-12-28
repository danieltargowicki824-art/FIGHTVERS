from unittest.mock import MagicMock, patch
import redis
from apps.api.modules.auth.rate_limit import LoginRateLimiter


def test_login_rate_limiter_uses_redis_when_available():
    client = MagicMock()
    client.incr.side_effect = [1, 2, 3]
    with patch.object(redis.Redis, "from_url", return_value=client):
        limiter = LoginRateLimiter(redis_url="redis://localhost:6379/0", max_attempts=2, window_seconds=60)
        assert limiter.check_and_record("alice") is True
        assert limiter.check_and_record("alice") is True
        assert limiter.check_and_record("alice") is False
        assert client.expire.called


def test_login_rate_limiter_falls_back_to_memory_on_redis_error():
    client = MagicMock()
    client.incr.side_effect = RuntimeError("redis down")
    with patch.object(redis.Redis, "from_url", return_value=client):
        limiter = LoginRateLimiter(redis_url="redis://localhost:6379/0", max_attempts=2, window_seconds=60)
        assert limiter.check_and_record("bob") is True
        assert limiter.check_and_record("bob") is True
        assert limiter.check_and_record("bob") is False
