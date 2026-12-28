from apps.api.modules.auth.rate_limit import LoginRateLimiter


def test_rate_limiter_memory_fallback_and_reset():
    limiter = LoginRateLimiter(max_attempts=2, window_seconds=60, redis_url="")
    assert limiter.check_and_record("user-1") is True
    assert limiter.check_and_record("user-1") is True
    assert limiter.check_and_record("user-1") is False

    limiter.reset()
    assert limiter.check_and_record("user-1") is True


def test_rate_limiter_unreachable_redis_falls_back():
    limiter = LoginRateLimiter(
        max_attempts=2,
        window_seconds=60,
        redis_url="redis://127.0.0.1:59999/0",
    )
    assert limiter.check_and_record("user-2") is True
    assert limiter.check_and_record("user-2") is True
    assert limiter.check_and_record("user-2") is False