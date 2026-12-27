# Xyfuss–Shopify read-only connection

This first integration stage connects Xyfuss to one Shopify store using the
Shopify Admin GraphQL API. It is deliberately read-only.

## What it can read

- Basic product fields: ID, title, handle, status, last update.
- Order fields: ID, order number, creation time, financial status, shop-currency
  total, and up to 10 line-item titles and quantities.
- No customer names, email addresses, phone numbers, postal addresses, or payment
  credentials are requested.

It cannot create, edit, publish, delete, refund, fulfill, or purchase anything.
It does not install an app or grant itself Shopify permissions.

## Shopify app setup

Shopify no longer allows creation of new admin-created custom apps. Create a
single-store app through the Shopify Dev Dashboard (or Shopify CLI), configure
the Admin API scopes below, install it on the intended store, and approve only the required scopes.

Required scopes:

- `read_products`
- `read_orders`

Do not grant write scopes for this first stage. `read_orders` provides access to orders from the last 60 days by default; this first stage does not request `read_all_orders` or older order history.

**Protected customer data requirement:** Shopify classifies orders as protected customer data. Even though this connector does not request customer names, email addresses, phone numbers, or postal addresses, the `Order` object still requires Level 1 protected customer data access in addition to the `read_orders` scope. Configure this in the app in Shopify Dev Dashboard under **Settings → Access requests → Protected customer data access**. Level 2 access for direct identifiers is not needed by the current query and must not be requested. Do not treat the absence of customer fields in the GraphQL query as an exemption from Level 1 access.

The connector's status reports this requirement as `protected_customer_data_required=true`, `protected_customer_data_level=1`, and `order_history_window_days=60`.

As of December 26, 2026, Shopify lists API version `2026-10` as the latest stable release. Recheck the quarterly release schedule before upgrading the default version.

Use Shopify's official setup documentation:
https://shopify.dev/docs/apps/build/authentication-authorization/legacy/admin-custom-apps
https://shopify.dev/docs/apps/build/authentication-authorization/access-tokens
https://shopify.dev/docs/apps/launch/protected-customer-data
https://shopify.dev/docs/api/usage/access-scopes

## Configure Xyfuss

Use the `.myshopify.com` domain for the specific store whose owner has approved this connection. The connector is store-neutral; it does not assume or select a particular brand or store.

Set these environment variables in the environment where Xyfuss runs:

- `XYFUSS_SHOPIFY_SHOP_DOMAIN=<your-store>.myshopify.com`
- `XYFUSS_SHOPIFY_ACCESS_TOKEN=<Admin API access token>`
- `XYFUSS_SHOPIFY_API_VERSION=2026-10` (optional; this is the default)

Keep the access token in a protected environment secret. Never paste it into
source code, configuration files, chat, logs, screenshots, or Git commits.
Do not add it to `.env` if that file is tracked. Rotate/revoke it in Shopify
if it is exposed.

## Use from Xyfuss Python

```python
from core.shopify_commerce_channel import ShopifyCommerceChannel

shopify = ShopifyCommerceChannel()
print(shopify.status())
products = shopify.list_products(first=20)
orders = shopify.list_orders(first=20)
```

The kernel registers this service as `shopify_commerce_channel`. The first
version does not poll continuously or receive webhooks. It only makes a
request when an explicit read method is called.

## Verification

Run:

```bash
python -m unittest tests.test_shopify_commerce_channel -v
python -m compileall -q core tests
pytest -q
git diff --check
```

A successful local test run does not prove live Shopify authentication. After
the app is installed and its token is configured, verify with a small
read-only product request before enabling any future workflow.
