"""CORS-enabled gateway wrapper for frontend development.

Usage:
    uvicorn start-gateway:app --port 8700 --reload
"""

from fastapi.middleware.cors import CORSMiddleware

from trusthub.gateway.server import create_gateway

app = create_gateway()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:3002",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
