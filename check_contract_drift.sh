#!/bin/bash
# Contract drift check: regenerated typed client must match the committed one.
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR/backend"
PYTHONPATH=. python3 -c "import json; from app.main import app; print(json.dumps(app.openapi()))" > /tmp/atlas_openapi_check.json
npx -y openapi-typescript /tmp/atlas_openapi_check.json -o /tmp/atlas_api_check.ts
if ! diff -q /tmp/atlas_api_check.ts "$DIR/frontend/src/types/api.ts" > /dev/null; then
    echo "FAIL: API contract drift detected. Regenerate: npx openapi-typescript openapi.json -o frontend/src/types/api.ts"
    exit 1
fi
echo "OK: typed client matches live OpenAPI contract"
