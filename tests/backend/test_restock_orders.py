"""
Tests for restocking order API endpoints.
"""
from datetime import datetime, timedelta

import pytest

import main


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Restock orders live in a module-level list; reset it so tests stay independent."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


class TestDemandForecastPricing:
    """Forecast records carry the pricing the restocking flow relies on."""

    def test_forecasts_include_cost_and_lead_time(self, client):
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert forecast["unit_cost"] > 0
            assert forecast["lead_time_days"] > 0


class TestRestockOrderEndpoints:
    """Test suite for /api/restock-orders."""

    def test_get_restock_orders_empty(self, client):
        response = client.get("/api/restock-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order(self, client):
        # WDG-001: $12.50, 14 days. GSK-203: $8.25, 7 days.
        payload = {
            "budget": 5000,
            "items": [
                {"item_sku": "WDG-001", "quantity": 100},
                {"item_sku": "GSK-203", "quantity": 40},
            ],
        }
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["total_cost"] == pytest.approx(100 * 12.5 + 40 * 8.25)
        assert order["budget"] == 5000
        assert len(order["items"]) == 2
        assert order["items"][0]["item_name"] == "Industrial Widget Type A"

        # Lead time is the slowest item's, and expected delivery follows from it
        assert order["lead_time_days"] == 14
        order_date = datetime.fromisoformat(order["order_date"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert expected - order_date == timedelta(days=14)

    def test_created_order_is_listed_newest_first(self, client):
        for sku in ("WDG-001", "GSK-203"):
            client.post("/api/restock-orders", json={
                "budget": 1000, "items": [{"item_sku": sku, "quantity": 1}],
            })

        orders = client.get("/api/restock-orders").json()
        assert len(orders) == 2
        assert orders[0]["items"][0]["item_sku"] == "GSK-203"
        assert orders[0]["order_number"] != orders[1]["order_number"]

    def test_price_comes_from_server_data(self, client):
        """A unit_cost sent by the client must be ignored."""
        response = client.post("/api/restock-orders", json={
            "budget": 1000,
            "items": [{"item_sku": "WDG-001", "quantity": 10, "unit_cost": 0.01}],
        })
        assert response.status_code == 201
        assert response.json()["total_cost"] == pytest.approx(125.0)

    def test_over_budget_rejected(self, client):
        response = client.post("/api/restock-orders", json={
            "budget": 100, "items": [{"item_sku": "WDG-001", "quantity": 100}],
        })
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"]
        assert main.restock_orders == []

    def test_unknown_sku_returns_404(self, client):
        response = client.post("/api/restock-orders", json={
            "budget": 1000, "items": [{"item_sku": "NOPE-999", "quantity": 1}],
        })
        assert response.status_code == 404

    @pytest.mark.parametrize("payload", [
        {"budget": 1000, "items": [{"item_sku": "WDG-001", "quantity": 0}]},
        {"budget": 1000, "items": [{"item_sku": "WDG-001", "quantity": -5}]},
        {"budget": 1000, "items": []},
        {"budget": -1, "items": [{"item_sku": "WDG-001", "quantity": 1}]},
    ])
    def test_invalid_payload_returns_422(self, client, payload):
        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 422
