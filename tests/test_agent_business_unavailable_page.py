import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from search.agent.business_routes import build_business_router


@pytest.fixture
def client():
    app = FastAPI()
    app.state.products = []
    app.include_router(build_business_router())
    return TestClient(app)


def test_html_is_russian_helpful_page(client):
    response = client.get("/agent/business")
    assert response.status_code == 503
    text = response.text
    assert 'lang="ru"' in text
    assert "SEARCH_BUSINESS_EVENTS" in text
    assert 'href="/agent"' in text
    assert "No events log" not in text and "unavailable" not in text.lower()
    visible = re.sub(r"<style>.*?</style>|<[^>]+>", " ", text, flags=re.S)
    visible = re.sub(r"[\w.]*_[\w.]*|search\.events\.\w+|bash scripts/demo\.sh", "", visible)
    assert not re.search(r"[A-Za-z]+\s+[A-Za-z]+\s+[A-Za-z]+", visible)


def test_json_keeps_status_and_keys(client):
    response = client.get("/agent/business/report")
    assert response.status_code == 503
    assert set(response.json()) == {"status", "reason", "guidance"}
    assert response.json()["status"] == "unavailable"
