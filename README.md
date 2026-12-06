# Nifty Order Flow Assistant — Groww Edition

A GitHub Pages front end for the read-only NIFTY / BANKNIFTY / FINNIFTY order-flow workflow.

## Included
- Responsive dashboard and index switcher.
- Bridge URL and optional access-token configuration.
- Spot, futures, India VIX and ATM straddle panels.
- Support/resistance, options OI, signal alignment and entry/invalidation/exit framework.
- GitHub Actions deployment to GitHub Pages.

## Security and architecture
GitHub Pages is static hosting. It cannot run the Python market collector, perform Groww authentication, or securely store API secrets. The dashboard connects to a separately operated local/private bridge. The bridge token is held in JavaScript memory for the current tab and sent only to the configured bridge. Never paste Groww TOTP secrets or long-lived broker credentials into this public page; keep them in the backend's private .env file.

The previously supplied Markdown guide describes a local collector and Claude Desktop workflow, but does not provide collector source code or a complete HTTP API contract. This repository therefore does not claim to implement or verify Groww authentication or live broker endpoints.

## Bridge API contract

GET /api/status
```json
{"status":"ok","feed":"groww","mode":"live"}
```

GET /api/market/overview?symbol=NIFTY
```json
{
  "mode":"live",
  "market":{"india_vix":13.2,"symbols":{"NIFTY":{"spot":25600,"change_pct":0.4,"future":25618,"future_premium":18,"atm_straddle":310,"straddle_trend":"FALLING"}}},
  "analysis":{"NIFTY":{
    "verdict":"HOLD","summary":"Evidence-based summary","alignment_score":72,
    "signals":{"futures_delta":"POSITIVE","absorption":"BUY-SIDE ABSORPTION","options_oi":"PUT WRITING","price_action":"RETEST HELD","breadth":"MIXED"},
    "levels":[{"type":"SUPPORT","price":25480,"rank":2}],
    "oi":[{"strike":25600,"call_oi_change":12000,"put_oi_change":18000}],
    "plan":{"bias":"Conditional bullish","entry_trigger":"Confirmed hold/retest","invalidation":"Below defended level","exit_logic":"Scale at mapped resistance; trail only if structure holds"}
  }}
}
```
The values above are illustrative API-contract examples, not live market data. Configure CORS for the exact GitHub Pages origin and validate bridge tokens server-side.

## Decision-engine recommendations
Bridge-side logic should combine futures/cumulative delta, order-book imbalance and absorption, per-strike OI changes, heavyweight contribution and cross-index confirmation, VWAP, market profile, VIX/IV and multi-timeframe price structure. Use conservative state rules: HOLD only on defended levels with confirming flow; BREAK only after acceptance and follow-through/retest; SKIP when evidence conflicts or required fields are missing. Journal each setup and compare it with subsequent outcomes before tuning thresholds.

Claude skills are not directly executable from a static GitHub Pages site. Model-assisted review requires a private backend and should be secondary to deterministic risk checks. No order placement is implemented.

## Publish
1. In repository Settings → Pages → Build and deployment, select **GitHub Actions**.
2. Push to main; the workflow deploys automatically.
3. Site URL: https://<your-username>.github.io/nifty-orderflow-assistant/

## Disclaimer
Read-only decision support. No orders are placed. Data may be delayed, incomplete or unavailable. Nothing here is financial advice or a performance guarantee. Paper-test first and use independent risk controls.
