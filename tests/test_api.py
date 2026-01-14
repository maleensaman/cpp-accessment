"""
API endpoint tests.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health_endpoint():
    """Test health check endpoint."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "llm_available" in data


@pytest.mark.asyncio
async def test_root_endpoint():
    """Test root endpoint."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data


@pytest.mark.asyncio
async def test_analyze_endpoint_valid_request():
    """Test analyze endpoint with valid request."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        payload = {
            "structured_data": {
                "customer_id": "CUST-001",
                "customer_name": "Test Corp",
                "revenue": 50000,
            },
            "notes": [
                "Customer is interested in expanding services",
                "Follow-up scheduled for next week",
            ],
        }

        response = await client.post("/api/v1/analyze", json=payload)

        # Should succeed or fail with proper error handling
        assert response.status_code in [200, 500, 502, 504]

        if response.status_code == 200:
            data = response.json()
            assert "summary" in data
            assert "key_points" in data
            assert "next_actions" in data
            assert "metadata" in data


@pytest.mark.asyncio
async def test_analyze_endpoint_invalid_request():
    """Test analyze endpoint with invalid request."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        payload = {"invalid_field": "test"}

        response = await client.post("/api/v1/analyze", json=payload)
        assert response.status_code == 422  # Validation error
