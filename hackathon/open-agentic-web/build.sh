#!/usr/bin/env bash
set -euo pipefail

UPSTREAM_SHA="7d99d6361743812963d071c65705a151e1e09293"
UPSTREAM_DIR="$(mktemp -d)"
trap 'rm -rf "$UPSTREAM_DIR"' EXIT

git -C "$UPSTREAM_DIR" init -q
git -C "$UPSTREAM_DIR" remote add origin https://github.com/cognizant-ai-labs/agentic-web.git
git -C "$UPSTREAM_DIR" fetch --depth 1 origin "$UPSTREAM_SHA"
git -C "$UPSTREAM_DIR" checkout -q --detach FETCH_HEAD

cp -R "$UPSTREAM_DIR/skills/agentify-website/runtime" ./runtime

node "$UPSTREAM_DIR/skills/agentify-website/scripts/build_network.mjs" \
  ./xyfuss_opportunity_network.hocon \
  --manifest ./agent-manifest.json \
  --runtime ./runtime

npm install --no-audit --no-fund
npm run build
npm test
