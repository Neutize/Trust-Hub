"""CORS-enabled gateway wrapper for frontend development and production.

Usage:
    uvicorn start-gateway:app --port 8700 --reload
"""

import os

from fastapi.middleware.cors import CORSMiddleware

from trusthub.gateway.server import create_gateway

app = create_gateway()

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

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
