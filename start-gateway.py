"""Gateway entry point for the hosted service and for local console development.

Usage:
    uvicorn start-gateway:app --port 8700 --reload

Environment:
    TRUSTHUB_GATEWAY_MODE   "hosted" (default) needs an API key on every request.
                            "local" has no sign-in: only for your own machine.
    TRUSTHUB_SERVICE_TOKEN  Secret shared with the console server (hosted mode).
    TRUSTHUB_DATA_DIR       Folder on storage that survives restarts (hosted mode).
    TRUSTHUB_KEY_PASSPHRASE Optional, hosted mode. Encrypts the key that signs decision records.
                            Set it before the first start, and keep it the same.
    TRUSTHUB_REQUIRE_FIPS   "1" stops the gateway unless it runs on the validated FIPS module.
                            Set in trusthub-gateway/Dockerfile.fips.
    CORS_ORIGINS            Extra allowed browser origins, comma-separated.
"""

import os
from pathlib import Path

from starlette.middleware.cors import CORSMiddleware

from trusthub.gateway.hosted import create_hosted_gateway
from trusthub.gateway.server import create_gateway

mode = os.environ.get("TRUSTHUB_GATEWAY_MODE", "hosted").strip().lower()
if mode not in ("hosted", "local"):
    raise SystemExit(f"TRUSTHUB_GATEWAY_MODE must be 'hosted' or 'local', not {mode!r}")
if mode == "local" and os.environ.get("RAILWAY_ENVIRONMENT"):
    raise SystemExit("TRUSTHUB_GATEWAY_MODE=local has no sign-in and cannot run on Railway")

if os.environ.get("TRUSTHUB_REQUIRE_FIPS", "").strip() == "1":
    from trusthub.crypto import fips

    fips.require()

if mode == "local":
    gateway = create_gateway()
else:
    data_dir = os.environ.get("TRUSTHUB_DATA_DIR", "").strip()
    gateway = create_hosted_gateway(
        service_token=os.environ.get("TRUSTHUB_SERVICE_TOKEN", "").strip(),
        data_dir=Path(data_dir) if data_dir else None,
        key_passphrase=os.environ.get("TRUSTHUB_KEY_PASSPHRASE", "").strip(),
    )

# Allow CORS from local dev and Railway production domains
origins = [
    "http://localhost:3000",
    "http://localhost:3001",
    "http://localhost:3002",
    "https://www.universaltrusthub.com",
    "https://console.universaltrusthub.com",
    "https://docs.universaltrusthub.com",
]

# Add production origins from environment variable (comma-separated)
extra_origins = os.environ.get("CORS_ORIGINS", "")
if extra_origins:
    origins.extend([o.strip() for o in extra_origins.split(",") if o.strip()])

app = CORSMiddleware(
    gateway,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
