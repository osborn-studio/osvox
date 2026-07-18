"""Application composition and route-dependency isolation tests."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from engine.api.admin import router as admin_router
from engine.app_context import create_app_context


def _admin_app(context):
    app = FastAPI()
    app.state.context = context
    app.include_router(admin_router)
    return app


def test_context_factory_isolates_stores_and_runtime_policies(tmp_path):
    first = create_app_context(data_dir=tmp_path / "first", voice_memory_db=None)
    second = create_app_context(data_dir=tmp_path / "second", voice_memory_db=None)

    assert first.store is not second.store
    assert first.store.data_dir != second.store.data_dir
    assert first.scheduler.store is first.store
    assert second.scheduler.store is second.store

    first.model_policy.answerer = "llm"
    first.retention_policy.audio_retention_days = 7

    assert second.model_policy.answerer is None
    assert second.retention_policy.audio_retention_days is None


def test_admin_router_reads_the_context_owned_by_each_app(tmp_path):
    first = create_app_context(data_dir=tmp_path / "first", voice_memory_db=None)
    second = create_app_context(data_dir=tmp_path / "second", voice_memory_db=None)
    first_client = TestClient(_admin_app(first))
    second_client = TestClient(_admin_app(second))

    response = first_client.patch(
        "/v1/admin/retention-policy",
        json={"audioRetentionDays": 7},
    )

    assert response.status_code == 200
    assert first_client.get("/v1/admin/retention-policy").json()["audioRetentionDays"] == 7
    assert second_client.get("/v1/admin/retention-policy").json()["audioRetentionDays"] == 30


def test_admin_router_keeps_boolean_day_validation(tmp_path):
    context = create_app_context(data_dir=tmp_path, voice_memory_db=None)
    client = TestClient(_admin_app(context))

    response = client.patch(
        "/v1/admin/retention-policy",
        json={"audioRetentionDays": True},
    )

    assert response.status_code == 400
