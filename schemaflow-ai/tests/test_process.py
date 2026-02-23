import os
import pytest

os.environ.setdefault("ENABLE_DB_INIT", "true")
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

from fastapi.testclient import TestClient

from app.main import app
from app.routes.process import get_llm_service


class FakeLLM:
    async def generate_strategy(self, payload):
        return {
            "ICP": {
                "industry": payload.metadata.industry,
                "target_roles": ["Head of Marketing"],
                "pain_points": ["Inconsistent funnel performance"],
                "budget_range": "$10k-$20k",
            },
            "Messaging": {
                "primary_hook": "Fix marketing execution drift",
                "value_proposition": "Structured operations with measurable outcomes",
                "objections": ["Implementation effort"],
            },
            "Campaign_Plan": {
                "channels": ["LinkedIn", "Email"],
                "funnel_strategy": "Awareness to conversion sequence",
                "content_angles": ["ROI", "Speed to launch"],
            },
            "Execution_Tasks": [{"task": "Build ICP matrix", "priority": "high"}],
        }


def get_fake_llm() -> FakeLLM:
    return FakeLLM()


app.dependency_overrides[get_llm_service] = get_fake_llm

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_process_input_success(client):
    payload = {
        "source_type": "transcript",
        "raw_text": "This is a detailed transcript from a strategy call discussing ICP, pain points, messaging and campaign channels.",
        "metadata": {"client_name": "Acme", "industry": "B2B SaaS"},
    }
    response = client.post("/process-input", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["strategy"]["ICP"]["industry"] == "B2B SaaS"
    assert data["strategy"]["Execution_Tasks"][0]["priority"] == "high"


def test_process_input_rejects_oversized_input(client):
    payload = {
        "source_type": "document",
        "raw_text": "x" * 20001,
        "metadata": {"client_name": "Acme", "industry": "B2B SaaS"},
    }
    response = client.post("/process-input", json=payload)
    assert response.status_code == 422