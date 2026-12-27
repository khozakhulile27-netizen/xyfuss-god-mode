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

Do not grant write scopes for this first stage. Shopify may impose additional
requirements for order access; request only the scopes the store owner approves.

Use Shopify's official setup documentation:
https://shopify.dev/docs/apps/build/authentication-authorization/legacy/admin-custom-apps
https://shopify.dev/docs/apps/build/authentication-authorization/access-tokens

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
