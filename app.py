# FastAPI proxy for Finnhub (Option B)
# Hides your FINNHUB_TOKEN server-side and exposes safe endpoints for your apps / ChatGPT to consume.
# Deploy on Render/Railway/Fly/Cloud Run/etc.
#
# Endpoints:
#   GET /health
#   GET /quote?symbol=AAPL
#   GET /candles?symbol=AAPL&resolution=1&range=1d
#   GET /batch?symbols=AAPL,MSFT,SPY
#
# Security notes:
# - Keep your FINNHUB_TOKEN in the environment (never hard-code).
# - Optionally add an API key to this proxy for extra protection (see PROXY_API_KEY).

import os
import time
import json
import httpx
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

FINNHUB_TOKEN = os.environ.get("FINNHUB_TOKEN", "").strip()
if not FINNHUB_TOKEN:
    raise RuntimeError("Missing FINNHUB_TOKEN. Set it as an environment variable.")

# Optional: simple bearer key to call the proxy itself
PROXY_API_KEY = os.environ.get("PROXY_API_KEY", "").strip()

BASE = "https://finnhub.io/api/v1"

app = FastAPI(title="Finnhub Proxy", version="1.0.0")

# CORS: allow browser dashboards to call this proxy
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ALLOW_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def require_proxy_key(x_api_key: str | None):
    """If PROXY_API_KEY is set, require clients to send X-API-Key header."""
    if PROXY_API_KEY and (not x_api_key or x_api_key != PROXY_API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key.")

async def get_json(url: str, params: dict):
    async with httpx.AsyncClient(timeout=12) as client:
        r = await client.get(url, params={**params, "token": FINNHUB_TOKEN})
        if r.status_code != 200:
            # Forward Finnhub error body for transparency
            raise HTTPException(status_code=r.status_code, detail=r.text)
        return r.json()

@app.get("/health")
async def health():
    return {"ok": True, "service": "finnhub-proxy"}

@app.get("/quote")
async def quote(symbol: str, x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    require_proxy_key(x_api_key)
    symbol = symbol.upper().strip()
    return await get_json(f"{BASE}/quote", {"symbol": symbol})

@app.get("/candles")
async def candles(
    symbol: str,
    resolution: str = "1",
    range: str = "1d",
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    require_proxy_key(x_api_key)
    symbol = symbol.upper().strip()
    # Map "range" to unix window. Extend as needed.
    now = int(time.time())
    spans = {
        "1d": 60 * 60 * 24,
        "5d": 60 * 60 * 24 * 5,
        "1m": 60 * 60 * 24 * 30,
        "3m": 60 * 60 * 24 * 90,
        "6m": 60 * 60 * 24 * 180,
        "1y": 60 * 60 * 24 * 365,
    }
    _from = now - spans.get(range, 60 * 60 * 24)
    # resolution: Finnhub accepts 1,5,15,30,60, D, W, M
    allowed = {"1","5","15","30","60","D","W","M"}
    res = resolution if resolution in allowed else "1"
    return await get_json(f"{BASE}/stock/candle", {"symbol": symbol, "resolution": res, "from": _from, "to": now})

@app.get("/batch")
async def batch(symbols: str, x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    require_proxy_key(x_api_key)
    syms = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    data = {}
    # simple fan-out; for heavier use consider async.gather
    for s in syms:
        data[s] = await get_json(f"{BASE}/quote", {"symbol": s})
    return JSONResponse(data)
