"""Read-only Shopify Admin GraphQL connector for Xyfuss.

The connector deliberately exposes no mutation or write methods. Credentials are
read only from environment variables and are never included in status output.
"""
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ShopifyCommerceChannel:
    VERSION = 1
    DEFAULT_API_VERSION = "2026-10"
    DEFAULT_TIMEOUT_SECONDS = 15
    MAX_PAGE_SIZE = 50
    SHOP_DOMAIN_PATTERN = re.compile(
        r"^[a-zA-Z0-9][a-zA-Z0-9-]*\.myshopify\.com$"
    )

    def __init__(
        self,
        shop_domain=None,
        access_token=None,
        api_version=None,
        timeout=DEFAULT_TIMEOUT_SECONDS,
        opener=None,
    ):
        self.shop_domain = (
            shop_domain or os.environ.get("XYFUSS_SHOPIFY_SHOP_DOMAIN", "")
        ).strip().lower()
        self.access_token = (
            access_token or os.environ.get("XYFUSS_SHOPIFY_ACCESS_TOKEN", "")
        ).strip()
        self.api_version = (
            api_version or os.environ.get(
                "XYFUSS_SHOPIFY_API_VERSION", self.DEFAULT_API_VERSION
            )
        ).strip()
        if not re.fullmatch(r"\d{4}-\d{2}", self.api_version):
            raise ValueError("Shopify API version must use YYYY-MM format.")
        self.timeout = timeout
        self._opener = opener or urlopen

    def status(self):
        configured = bool(
            self.shop_domain
            and self.access_token
            and self.SHOP_DOMAIN_PATTERN.fullmatch(self.shop_domain)
        )
        return {
            "version": self.VERSION,
            "provider": "shopify",
            "mode": "read_only",
            "configured": configured,
            "connected": False,
            "shop_domain": self.shop_domain or None,
            "api_version": self.api_version,
            "write_operations_enabled": False,
            "required_scopes": ["read_products", "read_orders"],
            "protected_customer_data_required": True,
            "protected_customer_data_level": 1,
            "order_history_window_days": 60,
        }

    def _graphql(self, query, variables=None):
        status = self.status()
        if not status["configured"]:
            raise RuntimeError(
                "Shopify is not configured. Set "
                "XYFUSS_SHOPIFY_SHOP_DOMAIN and "
                "XYFUSS_SHOPIFY_ACCESS_TOKEN."
            )

        url = (
            f"https://{self.shop_domain}/admin/api/"
            f"{self.api_version}/graphql.json"
        )
        payload = json.dumps({
            "query": query,
            "variables": variables or {},
        }).encode("utf-8")
        request = Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-Shopify-Access-Token": self.access_token,
            },
            method="POST",
        )

        try:
            with self._opener(request, timeout=self.timeout) as response:
                raw = response.read()
        except HTTPError as exc:
            # Do not include request headers or credentials in raised errors.
            raise RuntimeError(
                f"Shopify API returned HTTP {exc.code}."
            ) from None
        except URLError as exc:
            raise RuntimeError(
                f"Could not reach Shopify: {exc.reason}"
            ) from None

        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise RuntimeError("Shopify returned an invalid JSON response.") from None

        if result.get("errors"):
            messages = [
                str(item.get("message", "GraphQL request failed"))
                for item in result["errors"]
            ]
            raise RuntimeError("Shopify GraphQL error: " + "; ".join(messages))

        return result.get("data") or {}

    def list_products(self, first=20):
        """Return basic product data; never changes products or inventory."""
        first = self._validate_page_size(first)
        query = """
        query XyfussReadProducts($first: Int!) {
          products(first: $first, sortKey: UPDATED_AT, reverse: true) {
            edges {
              node {
                id
                title
                handle
                status
                updatedAt
              }
            }
            pageInfo { hasNextPage }
          }
        }
        """
        data = self._graphql(query, {"first": first})
        connection = data.get("products") or {}
        return {
            "items": [
                edge.get("node", {})
                for edge in connection.get("edges", [])
            ],
            "has_next_page": bool(
                (connection.get("pageInfo") or {}).get("hasNextPage")
            ),
        }

    def list_orders(self, first=20):
        """Return order totals and line-item summaries, without customer PII."""
        first = self._validate_page_size(first)
        query = """
        query XyfussReadOrders($first: Int!) {
          orders(first: $first, sortKey: CREATED_AT, reverse: true) {
            edges {
              node {
                id
                name
                createdAt
                displayFinancialStatus
                totalPriceSet {
                  shopMoney { amount currencyCode }
                }
                lineItems(first: 10) {
                  edges {
                    node { title quantity }
                  }
                }
              }
            }
            pageInfo { hasNextPage }
          }
        }
        """
        data = self._graphql(query, {"first": first})
        connection = data.get("orders") or {}
        items = []
        for edge in connection.get("edges", []):
            order = dict(edge.get("node") or {})
            line_items = order.pop("lineItems", {}) or {}
            order["line_items"] = [
                item.get("node", {})
                for item in line_items.get("edges", [])
            ]
            items.append(order)
        return {
            "items": items,
            "has_next_page": bool(
                (connection.get("pageInfo") or {}).get("hasNextPage")
            ),
        }

    @classmethod
    def _validate_page_size(cls, first):
        if isinstance(first, bool) or not isinstance(first, int):
            raise ValueError("Page size must be an integer.")
        if first < 1 or first > cls.MAX_PAGE_SIZE:
            raise ValueError(
                f"Page size must be between 1 and {cls.MAX_PAGE_SIZE}."
            )
        return first
