import unittest

from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db_pg.models import Base, Order
from app.db_pg.session import get_db
from app.main import app


CUSTOMER_ID = "c" * 32


class TestCustomersAPI(unittest.TestCase):

    def setUp(self):

        # A small in-memory database replaces Neon
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)

        with Session(self.engine) as session:
            session.add(Order(
                order_id="a" * 32,
                customer_id="b" * 32,
                customer_unique_id=CUSTOMER_ID,
                customer_state="SP",
                order_status="delivered",
                order_purchase_timestamp=datetime(2018, 3, 1)
            ))
            session.commit()

        def fake_db():
            with Session(self.engine) as session:
                yield session

        app.dependency_overrides[get_db] = fake_db
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.pop(get_db, None)
        self.engine.dispose()

    def get_orders(self, customer_id, **params):

        return self.client.get(
            f"/api/v1/customers/{customer_id}/orders",
            params=params
        )

    def test_unknown_customer_returns_404(self):

        response = self.get_orders("0" * 32)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"],
            "Customer not found"
        )

    def test_page_past_the_end_is_empty(self):

        first = self.get_orders(CUSTOMER_ID)
        past_end = self.get_orders(CUSTOMER_ID, offset=50)

        self.assertEqual(len(first.json()["orders"]), 1)
        self.assertEqual(past_end.status_code, 200)
        self.assertEqual(past_end.json()["orders"], [])


if __name__ == "__main__":
    unittest.main()
