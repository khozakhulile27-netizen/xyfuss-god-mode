import unittest

from core.commerce_channel import CommerceChannel


class CommerceChannelTests(unittest.TestCase):
    def test_status_reports_interface_only(self):
        channel = CommerceChannel()

        self.assertEqual(
            channel.status(),
            {
                "version": 1,
                "status": "interface_only",
            },
        )

    def test_normalize_order_requires_concrete_provider(self):
        channel = CommerceChannel()

        with self.assertRaisesRegex(
            NotImplementedError,
            "Concrete commerce channels must implement normalize_order",
        ):
            channel.normalize_order({})

    def test_normalize_event_requires_concrete_provider(self):
        channel = CommerceChannel()

        with self.assertRaisesRegex(
            NotImplementedError,
            "Concrete commerce channels must implement normalize_event",
        ):
            channel.normalize_event({})


if __name__ == "__main__":
    unittest.main()
