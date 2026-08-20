import json
import os
from datetime import datetime


class OrderStore:

    VERSION = 1

    VALID_STATUSES = {
        "created",
        "pending",
        "paid",
        "cancelled",
    }

    def __init__(
        self,
        file_path="data/orders.json",
    ):
        self.file_path = file_path
        self.orders = {}
        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

        if not os.path.exists(self.file_path):
            self.orders = {}
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:

                data = json.load(file)

            if isinstance(data, dict):
                self.orders = data
            else:
                self.orders = {}

        except (
            OSError,
            json.JSONDecodeError,
        ):
            self.orders = {}

    def save(self):

        folder = os.path.dirname(
            self.file_path
        )

        if folder:
            os.makedirs(
                folder,
                exist_ok=True
            )

        with open(
            self.file_path,
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                self.orders,
                file,
                indent=4,
                ensure_ascii=False,
            )

    # -------------------------------------------------
    # CREATE
    # -------------------------------------------------

    def create(self, order):

        if not isinstance(order, dict):
            raise TypeError(
                "Order must be a dictionary."
            )

        order_id = str(
            order.get("order_id", "")
        ).strip()

        if not order_id:
            raise ValueError(
                "Order ID is required."
            )

        if order_id in self.orders:
            raise ValueError(
                "Order already exists."
            )

        order = dict(order)

        order.setdefault(
            "version",
            self.VERSION
        )

        order.setdefault(
            "status",
            "created"
        )

        order.setdefault(
            "created_at",
            datetime.now().isoformat()
        )

        self.orders[order_id] = order
        self.save()

        return order

    # -------------------------------------------------
    # GET
    # -------------------------------------------------

    def get(self, order_id):

        order_id = str(
            order_id
        ).strip()

        order = self.orders.get(
            order_id
        )

        if order is None:
            return None

        return dict(order)

    # -------------------------------------------------
    # UPDATE
    # -------------------------------------------------

    def update(
        self,
        order_id,
        updates,
    ):

        order_id = str(
            order_id
        ).strip()

        if order_id not in self.orders:
            return None

        if not isinstance(
            updates,
            dict
        ):
            raise TypeError(
                "Order updates must be a dictionary."
            )

        status = updates.get(
            "status"
        )

        if (
            status is not None
            and status not in self.VALID_STATUSES
        ):
            raise ValueError(
                "Invalid order status."
            )

        self.orders[order_id].update(
            updates
        )

        self.orders[order_id][
            "updated_at"
        ] = datetime.now().isoformat()

        self.save()

        return dict(
            self.orders[order_id]
        )

    # -------------------------------------------------
    # TRANSACTION LOOKUP
    # -------------------------------------------------

    def find_by_transaction_id(self, transaction_id):

        transaction_id = str(
            transaction_id
        ).strip()

        if not transaction_id:
            return None

        for order in self.orders.values():
            if str(
                order.get("transaction_id", "")
            ).strip() == transaction_id:
                return dict(order)

        return None

    # -------------------------------------------------
    # EXISTS
    # -------------------------------------------------

    def exists(self, order_id):

        return (
            str(order_id).strip()
            in self.orders
        )

    # -------------------------------------------------
    # LIST
    # -------------------------------------------------

    def list_orders(self):

        return [
            dict(order)
            for order in self.orders.values()
        ]
