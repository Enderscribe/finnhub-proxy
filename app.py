# FastAPI proxy for Finnhub (Option B)
# Hides your FINNHUB_TOKEN server-side and exposes safe endpoints.

import os
import time
import json
import httpx
from fastapi import FastAPI, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# --- Environment variables ---
FINNHUB_TOKEN = os.environ.get("FINNHUB_TOKEN", "").strip()
if not FINNHUB_TOKEN:
    raise RuntimeError("Missing FINNHUB_TOKEN. Set it as an environment variable.")

# Optional proxy API key (for client authentication)
PROXY_API_KEY = os.environ.get("PROXY_API_KEY", "").strip()

BASE = "https://finnhub.io/api/v1"

app = FastAPI(title="Finnhub Proxy", version="1.0.0")

# --- Allow browser dashboards or assistants to call this proxy ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ALLOW_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Require proxy key (header or query param) ---
def require_proxy_key(x_api_key: str | None, q_api_key: str | None):
    """Accept X-API-Key header or ?key= query param (either one)."""
    if PROXY_API_KEY:
        provided = x_api_key or q_api_key
        if not provided or provided != PROXY_API_KEY:
            raise HTTPException(status_code=401, detail="Invalid or missing API key.")


# --- Helper function to call Finnhub API ---
async def get_json(url: str, params: dict):
    async with httpx.AsyncClient(timeout=12) as client:
        r = await client.get(url, params={**params, "token": FINNHUB_TOKEN})
        if r.status_code != 200:
            raise HTTPException(status_code=r.status_code, detail=r.text)
        return r.json()


# --- Endpoints ---
@app.get("/health")
async def health():
    return {"ok": True, "service": "finnhub-proxy"}


@app.get("/quote")
async def quote(
    symbol: str,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    key: str | None = Query(default=None)
):
    require_proxy_key(x_api_key, key)
    symbol = symbol.upper().strip()
    return await get_json(f"{BASE}/quote", {"symbol": symbol})


@app.get("/candles")
async def candles(
    symbol: str,
    resolution: str = "1",
    range: str = "1d",
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    key: str | None = Query(default=None)
):
    require_proxy_key(x_api_key, key)

    def get_from(range_str: str):
        mapping = {
            "1d": 60 * 60 * 24,
            "5d": 60 * 60 * 24 * 5,
            "1m": 60 * 60 * 24 * 30,
            "3m": 60 * 60 * 24 * 90,
            "6m": 60 * 60 * 24 * 180,
            "1y": 60 * 60 * 24 * 365,
        }
        return int(time.time()) - mapping.get(range_str, 86400)

    return await get_json(f"{BASE}/stock/candle", {
        "symbol": symbol,
        "resolution": resolution,
        "from": get_from(range),
        "to": int(time.time()),
    })


@app.get("/batch")
async def batch(
    symbols: str,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    key: str | None = Query(default=None)
):
    require_proxy_key(x_api_key, key)
    return await get_json(f"{BASE}/quote", {"symbol": symbols})
