from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_csv(tmp_path: Path) -> Path:
    content = (
        "order_id,product,quantity,unit_price,order_date,currency,customer_email\n"
        "1,Widget,2,10.00,2026-01-01,usd,a@example.com\n"
        "2,Gadget,1,25.50,2026-01-02,USD,b@example.com\n"
    )
    path = tmp_path / "sales.csv"
    path.write_text(content, encoding="utf-8")
    return path


@pytest.fixture
def valid_record() -> dict:
    return {
        "order_id": "1",
        "product": "Widget",
        "quantity": 2,
        "unit_price": 10.0,
        "revenue": 20.0,
        "order_date": "2026-01-01",
        "currency": "USD",
        "customer_email": "a@example.com",
    }
