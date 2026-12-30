from fastapi.testclient import TestClient

from apps.api.modules.challenges import service as challenges_service


def test_challenges_openapi_schema_has_accept_and_decline(api_client: TestClient) -> None:
    resp = api_client.get("/openapi.json")
    assert resp.status_code == 200, resp.text
    paths = resp.json().get("paths", {})

    assert "/challenges" in paths
    assert "/challenges/{challenge_id}/accept" in paths
    assert "/challenges/{challenge_id}/decline" in paths


def test_challenges_service_exposes_engine_version_parameter() -> None:
    import inspect

    sig = inspect.signature(challenges_service.accept_and_simulate_challenge)
    assert "engine_version" in sig.parameters