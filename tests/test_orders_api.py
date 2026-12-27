import unittest

from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db_pg.models import Base, Order
from app.db_pg.session import get_db
from app.main import app


ORDER_ID = "a" * 32
ESTIMATED = datetime(2018, 3, 29)


class TestOrdersAPI(unittest.TestCase):

    def setUp(self):

        # A small in-memory database replaces Neon
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)

        def fake_db():
            with Session(self.engine) as session:
                yield session

        app.dependency_overrides[get_db] = fake_db
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.pop(get_db, None)
        self.engine.dispose()

    def get_order(self, delivered, status="delivered"):

        with Session(self.engine) as session:
            session.add(Order(
                order_id=ORDER_ID,
                customer_id="b" * 32,
                customer_unique_id="c" * 32,
                customer_state="SP",
                order_status=status,
                order_purchase_timestamp=datetime(2018, 3, 1),
                order_delivered_customer_date=delivered,
                order_estimated_delivery_date=ESTIMATED
            ))
            session.commit()

        response = self.client.get(f"/api/v1/orders/{ORDER_ID}")

        self.assertEqual(response.status_code, 200)

        return response.json()

    def test_delivered_on_estimated_day_is_not_late(self):

        order = self.get_order(datetime(2018, 3, 29, 18, 17))

        self.assertIs(order["is_late"], False)

    def test_delivered_after_estimated_day_is_late(self):

        order = self.get_order(datetime(2018, 3, 30, 9, 0))

        self.assertIs(order["is_late"], True)

    def test_order_without_delivery_date(self):

        order = self.get_order(None, status="shipped")

        self.assertIsNone(order["order_delivered_customer_date"])
        self.assertIsNone(order["is_late"])


if __name__ == "__main__":
    unittest.main()
