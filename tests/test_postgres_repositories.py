import os
import unittest

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

from sqlalchemy import select, func

from app.db_pg.models import Order, OrderItem

from app.db_pg.repositories.orders import (
    get_order_details
)
from app.db_pg.repositories.customers import (
    get_customer_orders
)
from app.db_pg.repositories.sellers import (
    get_seller_orders
)
from app.db_pg.repositories.products import (
    get_product_orders
)


class TestRepositoryUnit(unittest.TestCase):

    def setUp(self):
        self.db = Mock()
        self.valid_id = "a" * 32

    def test_invalid_order_id(self):

        with self.assertRaises(ValueError):
            get_order_details(self.db, "invalid")

        self.db.execute.assert_not_called()

    def test_order_not_found(self):

        self.db.execute.return_value \
            .scalar_one_or_none.return_value = None

        result = get_order_details(
            self.db,
            self.valid_id
        )

        self.assertIsNone(result)

    def test_invalid_customer_id(self):

        with self.assertRaises(ValueError):
            get_customer_orders(self.db, "invalid")

        self.db.execute.assert_not_called()

    def test_invalid_limit(self):

        with self.assertRaises(ValueError):
            get_customer_orders(
                self.db,
                self.valid_id,
                limit=500
            )

        self.db.execute.assert_not_called()

    def test_invalid_offset(self):

        with self.assertRaises(ValueError):
            get_customer_orders(
                self.db,
                self.valid_id,
                offset=-1
            )

        self.db.execute.assert_not_called()

    def test_customer_pagination(self):

        orders = [
            SimpleNamespace(
                order_id="b" * 32,
                order_status="delivered",
                customer_state="SP",
                order_purchase_timestamp=datetime(2018, 1, 1)
            ),
            SimpleNamespace(
                order_id="c" * 32,
                order_status="delivered",
                customer_state="SP",
                order_purchase_timestamp=datetime(2017, 1, 1)
            )
        ]

        self.db.execute.return_value \
            .scalars.return_value.all.return_value = orders

        result = get_customer_orders(
            self.db,
            self.valid_id,
            limit=1
        )

        self.assertEqual(len(result["orders"]), 1)
        self.assertTrue(result["has_more"])

    def test_invalid_seller_id(self):

        with self.assertRaises(ValueError):
            get_seller_orders(self.db, "invalid")

        self.db.execute.assert_not_called()

    def test_invalid_product_id(self):

        with self.assertRaises(ValueError):
            get_product_orders(self.db, "invalid")

        self.db.execute.assert_not_called()


@unittest.skipUnless(
    os.getenv("RUN_POSTGRES_INTEGRATION") == "1",
    "PostgreSQL integration tests disabled"
)
class TestRepositoryIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        from app.db_pg.session import SessionLocal

        cls.SessionLocal = SessionLocal

    def test_order_counts(self):

        with self.SessionLocal() as db:

            orders = db.execute(
                select(func.count()).select_from(Order)
            ).scalar_one()

            items = db.execute(
                select(func.count()).select_from(OrderItem)
            ).scalar_one()

            self.assertEqual(orders, 99441)
            self.assertEqual(items, 112650)

    def test_order_lookup(self):

        with self.SessionLocal() as db:

            order_id = db.execute(
                select(OrderItem.order_id).limit(1)
            ).scalar_one()

            result = get_order_details(db, order_id)

            self.assertIsNotNone(result)
            self.assertEqual(result["order_id"], order_id)
            self.assertGreater(len(result["items"]), 0)

    def test_customer_lookup(self):

        with self.SessionLocal() as db:

            customer_id = db.execute(
                select(Order.customer_unique_id)
                .where(Order.customer_unique_id.is_not(None))
                .limit(1)
            ).scalar_one()

            result = get_customer_orders(
                db,
                customer_id,
                limit=5
            )

            self.assertGreater(len(result["orders"]), 0)
            self.assertLessEqual(len(result["orders"]), 5)

    def test_seller_lookup(self):

        with self.SessionLocal() as db:

            seller_id = db.execute(
                select(OrderItem.seller_id)
                .where(OrderItem.seller_id.is_not(None))
                .limit(1)
            ).scalar_one()

            result = get_seller_orders(
                db,
                seller_id,
                limit=5
            )

            self.assertGreater(len(result["orders"]), 0)
            self.assertLessEqual(len(result["orders"]), 5)

    def test_product_lookup(self):

        with self.SessionLocal() as db:

            product_id = db.execute(
                select(OrderItem.product_id)
                .where(OrderItem.product_id.is_not(None))
                .limit(1)
            ).scalar_one()

            result = get_product_orders(
                db,
                product_id,
                limit=5
            )

            self.assertGreater(len(result["orders"]), 0)
            self.assertLessEqual(len(result["orders"]), 5)


if __name__ == "__main__":
    unittest.main()