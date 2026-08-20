import json
import os
from datetime import datetime


class PaymentProfile:

    VERSION = 1

    VALID_METHODS = {
        "bank_transfer",
        "paypal",
        "payoneer",
        "stripe",
        "other",
    }

    def __init__(
        self,
        file_path="data/payment_profile.json",
    ):
        self.file_path = file_path
        self.profile = {}
        self.load()

    # -------------------------------------------------
    # STORAGE
    # -------------------------------------------------

    def load(self):

        if not os.path.exists(self.file_path):
            self.profile = {}
            return

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            self.profile = (
                data
                if isinstance(data, dict)
                else {}
            )

        except (
            OSError,
            json.JSONDecodeError,
        ):
            self.profile = {}

    def save(self):

        folder = os.path.dirname(
            self.file_path
        )

        if folder:
            os.makedirs(
                folder,
                exist_ok=True,
            )

        with open(
            self.file_path,
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                self.profile,
                file,
                indent=4,
                ensure_ascii=False,
            )

    # -------------------------------------------------
    # PROFILE
    # -------------------------------------------------

    def configure(
        self,
        owner_name,
        contact_email,
        currency="ZAR",
        methods=None,
        payment_instructions="",
    ):

        owner_name = str(
            owner_name
        ).strip()

        contact_email = str(
            contact_email
        ).strip()

        currency = str(
            currency
        ).strip().upper()

        if not owner_name:
            raise ValueError(
                "Owner name is required."
            )

        if not contact_email:
            raise ValueError(
                "Contact email is required."
            )

        if methods is None:
            methods = []

        if not isinstance(
            methods,
            (list, tuple),
        ):
            raise TypeError(
                "Payment methods must be a list."
            )

        cleaned_methods = []

        for method in methods:

            method = str(
                method
            ).strip().lower()

            if method in self.VALID_METHODS:
                if method not in cleaned_methods:
                    cleaned_methods.append(
                        method
                    )

        self.profile = {
            "version": self.VERSION,
            "owner_name": owner_name,
            "contact_email": contact_email,
            "currency": currency,
            "payment_methods": cleaned_methods,
            "payment_instructions": str(
                payment_instructions
            ).strip(),
            "configured": True,
            "updated_at": datetime.now().isoformat(),
        }

        self.save()

        return self.profile

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def status(self):

        return {
            "available": True,
            "configured": bool(
                self.profile.get(
                    "configured",
                    False,
                )
            ),
            "owner_name": self.profile.get(
                "owner_name"
            ),
            "contact_email": self.profile.get(
                "contact_email"
            ),
            "currency": self.profile.get(
                "currency"
            ),
            "payment_methods": self.profile.get(
                "payment_methods",
                [],
            ),
        }

    # -------------------------------------------------
    # PAYMENT DESTINATION
    # -------------------------------------------------

    def payment_destination(self):

        if not self.profile.get(
            "configured",
            False,
        ):
            return None

        return {
            "contact_email": self.profile.get(
                "contact_email"
            ),
            "currency": self.profile.get(
                "currency",
                "ZAR",
            ),
            "payment_methods": self.profile.get(
                "payment_methods",
                [],
            ),
            "payment_instructions": self.profile.get(
                "payment_instructions",
                "",
            ),
        }
