#!/bin/sh
# Build the Lambda bundle for Python 3.13 on arm64 from the locked runtime dependencies.
set -eu
cd "$(dirname "$0")/.."
OUT=infra/.build/lambda
rm -rf infra/.build
mkdir -p "$OUT"
uv export --no-dev --no-hashes --frozen --no-emit-project > infra/.build/requirements.txt
uv pip install --quiet --target "$OUT" --python-platform aarch64-manylinux2014 --python-version 3.13 \
  --only-binary :all: -r infra/.build/requirements.txt
cp -R src/claim_checker src/handler.py src/index.html "$OUT"/
find "$OUT" -name __pycache__ -type d -prune -exec rm -rf {} +
du -sh "$OUT"
