# Finnhub Proxy (Option B)

A tiny FastAPI service that hides your **FINNHUB_TOKEN** server-side and exposes simple endpoints that clients (or ChatGPT) can call **without** revealing your key.

## Why
- Keep your Finnhub API key secret.
- Provide a stable, minimal interface for dashboards, scripts, or assistants.
- Optional proxy API key adds a lightweight auth layer.

## Endpoints
- `GET /health` → `{ ok: true }`
- `GET /quote?symbol=AAPL`
- `GET /candles?symbol=AAPL&resolution=1&range=1d`
  - `resolution`: one of `1,5,15,30,60,D,W,M`
  - `range`: one of `1d,5d,1m,3m,6m,1y`
- `GET /batch?symbols=AAPL,MSFT,SPY`

> If `PROXY_API_KEY` is set, include header `X-API-Key: <your-proxy-key>` in every request.

## Quick start (local)

```bash
python -m venv .venv && source .venv/bin/activate  # (Windows: .venv\Scripts\activate)
pip install -r requirements.txt

export FINNHUB_TOKEN=YOUR_REAL_TOKEN
# Optional: require clients to send an extra key
export PROXY_API_KEY=make-up-a-strong-string

uvicorn app:app --reload --port 8000
# open http://127.0.0.1:8000/health
```

## Deploy to Render (recommended for simplicity)

1. Create a new **Web Service** from this repo.
2. Set **Environment** → **FINNHUB_TOKEN** to your token.
3. (Optional) set **PROXY_API_KEY** to add a simple header check.
4. (Optional) set **CORS_ALLOW_ORIGINS** (comma-separated) if you want to restrict which frontends can call this proxy. Default is `*` (all).
5. Build command: *(Render auto-detects Python)*
6. Start command:
   ```
   uvicorn app:app --host 0.0.0.0 --port $PORT
   ```

You’ll get a URL like `https://your-proxy.onrender.com`. Test it:

```bash
curl -s "https://your-proxy.onrender.com/quote?symbol=AAPL" \
  -H "X-API-Key: $PROXY_API_KEY"
```

## Deploy with Docker

```bash
docker build -t finnhub-proxy .
docker run -p 8000:8000 -e FINNHUB_TOKEN=YOUR_TOKEN -e PROXY_API_KEY=choose-key finnhub-proxy
```

## Example front-end call (browser/Node)

```js
const BASE = "https://your-proxy.onrender.com";
const headers = {"X-API-Key": "your-proxy-key"}; // only if PROXY_API_KEY set

fetch(`${BASE}/batch?symbols=AAPL,MSFT,SPY`, { headers })
  .then(r => r.json())
  .then(console.log);
```

## Notes & Tips
- Respect your Finnhub plan’s rate limits.
- For heavier batch traffic, parallelize using `asyncio.gather` or add server-side caching.
- Add auth or IP allowlists if exposing publicly.
- For intraday charts, call `/candles` with `resolution=1` & `range=1d` or `5d`.
- For OHLC/EOD, switch `resolution=D` and a longer `range`.
