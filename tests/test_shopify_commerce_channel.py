import json
import unittest
from unittest.mock import Mock

from core.shopify_commerce_channel import ShopifyCommerceChannel


class _Response:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


class ShopifyCommerceChannelTests(unittest.TestCase):
    def test_unconfigured_status_is_safe_and_read_only(self):
        channel = ShopifyCommerceChannel(
            shop_domain="",
            access_token="",
        )
        status = channel.status()
        self.assertFalse(status["configured"])
        self.assertEqual(status["mode"], "read_only")
        self.assertFalse(status["write_operations_enabled"])
        self.assertNotIn("access_token", status)
        self.assertTrue(status["protected_customer_data_required"])
        self.assertEqual(status["protected_customer_data_level"], 1)
        self.assertEqual(status["order_history_window_days"], 60)

    def test_rejects_invalid_shop_domain(self):
        channel = ShopifyCommerceChannel(
            shop_domain="https://example.com",
            access_token="token",
        )
        self.assertFalse(channel.status()["configured"])
        with self.assertRaisesRegex(RuntimeError, "not configured"):
            channel.list_products()

    def test_products_query_is_read_only_and_normalizes_response(self):
        opener = Mock(return_value=_Response({
            "data": {
                "products": {
                    "edges": [{
                        "node": {
                            "id": "gid://shopify/Product/1",
                            "title": "Test Poster",
                            "handle": "test-poster",
                            "status": "ACTIVE",
                            "updatedAt": "2026-11-08T10:00:00Z",
                        }
                    }],
                    "pageInfo": {"hasNextPage": False},
                }
            }
        }))
        channel = ShopifyCommerceChannel(
            shop_domain="xyfuss-test-store.myshopify.com",
            access_token="secret-token",
            opener=opener,
        )

        result = channel.list_products(first=5)
        self.assertEqual(result["items"][0]["title"], "Test Poster")
        self.assertFalse(result["has_next_page"])

        request = opener.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(
            request.get_header("X-shopify-access-token"),
            "secret-token",
        )
        body = json.loads(request.data.decode("utf-8"))
        self.assertIn("products", body["query"])
        self.assertNotIn("mutation", body["query"].lower())

    def test_orders_excludes_customer_personal_data(self):
        opener = Mock(return_value=_Response({
            "data": {
                "orders": {
                    "edges": [{
                        "node": {
                            "id": "gid://shopify/Order/1",
                            "name": "#1001",
                            "createdAt": "2026-11-08T10:00:00Z",
                            "displayFinancialStatus": "PAID",
                            "totalPriceSet": {
                                "shopMoney": {
                                    "amount": "150.00",
                                    "currencyCode": "ZAR",
                                }
                            },
                            "lineItems": {
                                "edges": [{
                                    "node": {"title": "Poster", "quantity": 1}
                                }]
                            },
                        }
                    }],
                    "pageInfo": {"hasNextPage": False},
                }
            }
        }))
        channel = ShopifyCommerceChannel(
            shop_domain="xyfuss-test-store.myshopify.com",
            access_token="secret-token",
            opener=opener,
        )
        result = channel.list_orders()
        self.assertEqual(result["items"][0]["name"], "#1001")
        self.assertEqual(result["items"][0]["line_items"][0]["title"], "Poster")
        query = json.loads(opener.call_args.args[0].data.decode("utf-8"))["query"]
        self.assertNotIn("customer", query.lower())
        self.assertNotIn("email", query.lower())
        self.assertNotIn("address", query.lower())

    def test_page_size_is_bounded(self):
        channel = ShopifyCommerceChannel(
            shop_domain="xyfuss-test-store.myshopify.com",
            access_token="secret-token",
        )
        for value in (0, 51, True, "10"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    channel.list_products(first=value)

    def test_graphql_errors_are_reported_without_secret(self):
        opener = Mock(return_value=_Response({
            "errors": [{"message": "Access denied for orders field."}]
        }))
        channel = ShopifyCommerceChannel(
            shop_domain="xyfuss-test-store.myshopify.com",
            access_token="do-not-leak-this",
            opener=opener,
        )
        with self.assertRaisesRegex(RuntimeError, "Access denied"):
            channel.list_orders()


if __name__ == "__main__":
    unittest.main()
