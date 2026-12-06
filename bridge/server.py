"""Local-only Groww read-only bridge for the Nifty Order Flow dashboard.

Binds to 127.0.0.1 only. Groww credentials are saved to this machine's .env,
never returned by an API route, and never sent to GitHub Pages.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import pyotp
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, SecretStr, Field

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
load_dotenv(ENV_FILE, override=True)

app = FastAPI(title="Nifty Order Flow Local Bridge", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://pinakbakshi.github.io"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)

# Chromium-based browsers may require an explicit Private Network Access opt-in
# when a public HTTPS page talks to a loopback HTTP service.
@app.middleware("http")
async def allow_local_network_preflight(request, call_next):
    response = await call_next(request)
    if request.headers.get("origin") == "https://pinakbakshi.github.io":
        response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response

_groww: Any | None = None
_access_token: str | None = None
_last_auth_error: str | None = None


class GrowwCredentials(BaseModel):
    totp_token: SecretStr = Field(min_length=20)
    totp_secret: SecretStr = Field(min_length=16)


def _write_private_env(token: str, secret: str) -> None:
    # Atomic write. Restrictive permissions on POSIX; Windows inherits the
    # current user's directory ACL. This file is gitignored.
    content = (
        "# Local Groww credentials. DO NOT SHARE OR COMMIT.\n"
        f"GROWW_TOTP_TOKEN={token}\n"
        f"GROWW_TOTP_SECRET={secret}\n"
    )
    fd, temp_name = tempfile.mkstemp(prefix=".groww-", dir=BASE_DIR, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        try:
            os.chmod(temp_name, 0o600)
        except OSError:
            pass
        os.replace(temp_name, ENV_FILE)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
    load_dotenv(ENV_FILE, override=True)


def _authenticate(token: str, secret: str) -> tuple[Any, str]:
    try:
        from growwapi import GrowwAPI
        otp = pyotp.TOTP(secret).now()
        access_token = GrowwAPI.get_access_token(api_key=token, totp=otp)
        if not access_token or not isinstance(access_token, str):
            raise RuntimeError("Groww returned an empty access token")
        return GrowwAPI(access_token), access_token
    except Exception as exc:
        # Avoid echoing credentials or full SDK response bodies.
        raise RuntimeError(f"Groww authentication failed ({type(exc).__name__}). Check the TOTP token, secret, subscription and system clock.") from None


def _load_saved_credentials() -> None:
    global _groww, _access_token, _last_auth_error
    token = os.getenv("GROWW_TOTP_TOKEN", "").strip()
    secret = os.getenv("GROWW_TOTP_SECRET", "").strip()
    if not token or not secret:
        return
    try:
        _groww, _access_token = _authenticate(token, secret)
        _last_auth_error = None
    except Exception as exc:
        _groww, _access_token = None, None
        _last_auth_error = str(exc)


@app.on_event("startup")
def startup() -> None:
    _load_saved_credentials()


@app.get("/api/status")
def status() -> dict[str, Any]:
    return {
        "status": "ok" if _groww is not None else "not_configured",
        "feed": "groww",
        "mode": "read_only_snapshot",
        "authenticated": _groww is not None,
        "message": "Groww authenticated" if _groww is not None else (_last_auth_error or "Add Groww TOTP credentials in the dashboard"),
    }


@app.post("/api/config/groww")
def configure_groww(credentials: GrowwCredentials) -> dict[str, Any]:
    global _groww, _access_token, _last_auth_error
    token = credentials.totp_token.get_secret_value().strip()
    secret = credentials.totp_secret.get_secret_value().strip()
    try:
        candidate, access = _authenticate(token, secret)
        # Validate market-data permission before persisting credentials.
        probe = candidate.get_ltp(
            segment=candidate.SEGMENT_CASH,
            exchange_trading_symbols="NSE_NIFTY",
        )
        if probe is None:
            raise RuntimeError("Groww authentication succeeded but the NIFTY LTP probe returned no data")
        _write_private_env(token, secret)
        _groww, _access_token = candidate, access
        _last_auth_error = None
        return {
            "status": "ok",
            "authenticated": True,
            "checks": {
                "totp_authentication": "passed",
                "nifty_ltp_permission": "passed",
                "credentials_saved_locally": True,
            },
            "note": "Credentials are stored only in bridge/.env on this PC.",
        }
    except Exception as exc:
        _groww, _access_token = None, None
        _last_auth_error = str(exc)
        raise HTTPException(status_code=401, detail=str(exc)) from None


@app.get("/api/market/overview")
def market_overview(symbol: str = "NIFTY") -> dict[str, Any]:
    if _groww is None:
        raise HTTPException(status_code=503, detail="Groww is not configured. Add credentials in Connect data.")
    allowed = {"NIFTY": "NSE_NIFTY", "BANKNIFTY": "NSE_BANKNIFTY", "FINNIFTY": "NSE_FINNIFTY"}
    key = symbol.upper()
    if key not in allowed:
        raise HTTPException(status_code=400, detail="Unsupported index symbol")
    try:
        response = _groww.get_ltp(
            segment=_groww.SEGMENT_CASH,
            exchange_trading_symbols=allowed[key],
        )
        # SDK versions may return a scalar, a dict keyed by exchange symbol,
        # or a nested payload. Normalize only known numeric values.
        value: Any = response
        if isinstance(value, dict):
            value = value.get(allowed[key], value.get("ltp", value.get("payload", value)))
            if isinstance(value, dict):
                value = value.get("ltp", value.get(allowed[key]))
        spot = float(value)
        if spot <= 0:
            raise ValueError("Invalid last traded price")
        symbols = {key: {"spot": spot}}
        return {
            "mode": "live_snapshot",
            "market": {"symbols": symbols},
            "analysis": {
                key: {
                    "verdict": "DATA ONLY — NO SIGNAL",
                    "summary": "Groww LTP snapshot received. Futures, options-chain, depth and order-flow confirmation are not yet implemented; do not treat this as a trade setup.",
                    "alignment_score": 0,
                    "signals": {},
                    "levels": [],
                    "oi": [],
                    "plan": {},
                }
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Groww market-data request failed ({type(exc).__name__}).") from None


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "local-read-only-bridge", "bind": "127.0.0.1"}
