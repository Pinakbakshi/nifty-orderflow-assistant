# Nifty Order Flow Assistant — Groww Edition

A GitHub Pages dashboard paired with a **local, read-only Groww bridge**. The website is public; Groww credentials remain on your Windows PC.

## What the current build does

- Accepts the Groww **TOTP token** and **TOTP secret** through the website's Connect data form.
- Sends those values directly to a bridge bound to `127.0.0.1` on your own PC.
- The bridge authenticates with Groww's official `growwapi` Python SDK, generates a fresh six-digit TOTP from the secret, and checks that NIFTY LTP access works.
- Saves the credentials locally in `bridge/.env` (gitignored); the website never receives them back.
- Retrieves on-demand LTP snapshots for NIFTY, BANKNIFTY and FINNIFTY.
- Does not place, modify or cancel orders.

**Important scope limitation:** this is the credential onboarding and live-index-quote foundation. The full order-flow engine is not implemented yet: futures, options-chain history/OI changes, streaming volume/delta, footprint, absorption, market depth, heavyweight contribution, ranked support/resistance and validated entry/exit signals are not yet available. The dashboard deliberately labels the current result as data-only and does not manufacture a trade signal.

## Setup — no manual .env editing required

### 1. Create your Groww TOTP credentials

1. Sign in to Groww Cloud and open **API Keys**.
2. Choose **Generate TOTP token** (not the separate API Key + Secret approval flow).
3. Copy both values:
   - **TOTP token:** the long token string.
   - **TOTP secret:** the Base32 secret associated with its QR code.
4. Keep both private. Do not paste them into GitHub, a support ticket, or a chat.

The Groww Python SDK documentation describes this flow as `GrowwAPI.get_access_token(api_key=..., totp=...)`, with the six-digit code generated from the TOTP secret.

### 2. Start the private bridge on Windows

1. Download this repository: **Code → Download ZIP**.
2. Extract it to a permanent folder, for example `C:\\NiftyOrderFlow`.
3. Make sure Python 3.10+ is installed and available via the `py` launcher.
4. Open the extracted folder, then double-click `bridge\\start_bridge.bat`.
5. On first run it creates a Python virtual environment and installs dependencies. Leave the terminal window open.
6. The bridge listens only on `http://127.0.0.1:8765`; it is not exposed to your LAN or the public internet.

### 3. Enter both Groww values in the website

1. Open [the dashboard](https://pinakbakshi.github.io/nifty-orderflow-assistant/).
2. Click **Connect data**.
3. Leave the local bridge URL as `http://127.0.0.1:8765`.
4. Paste the **TOTP token** into the first credential field.
5. Paste the **TOTP secret** into the second credential field.
6. Click **Validate credentials & connect**.

The form sends credentials to the local bridge over loopback. The bridge validates Groww authentication, makes an NIFTY LTP request, then saves the two values to `bridge/.env` on that PC. The inputs are cleared after a successful response. The credentials are not stored in browser localStorage/sessionStorage, returned by the API, or committed to GitHub.

If the browser asks for local-network access, allow it for the dashboard. If connection fails, verify that the bridge terminal is still running and that the browser allows the page to reach localhost.

### 4. Use the dashboard

- Choose **NIFTY**, **BANKNIFTY** or **FINNIFTY**.
- Click **Refresh** to request a new Groww LTP snapshot.
- Keep the bridge terminal running while using the dashboard.
- Close the bridge terminal to stop local API access.

### 5. Remove credentials

Stop the bridge, then delete `bridge\\.env`. The file is ignored by Git. If you suspect a credential was exposed, revoke/regenerate the TOTP credential in Groww Cloud.

## Sanity checks and expected results

When you submit credentials, the bridge performs these checks:

1. **TOTP authentication:** generates a fresh six-digit TOTP and asks Groww for an access token.
2. **Market-data permission:** requests the NIFTY LTP through Groww.
3. **Local persistence:** writes the TOTP token and secret to the local ignored `.env` file only after both preceding checks pass.
4. **Dashboard read:** the index selector and Refresh button request an LTP snapshot from the local bridge.

A successful connection means Groww authentication and the NIFTY LTP probe passed. It does **not** mean the full order-flow feature set is ready.

## Security model

- The public GitHub Pages app contains no broker credentials.
- The local bridge binds to `127.0.0.1`, not `0.0.0.0`.
- CORS allows only this GitHub Pages origin.
- The TOTP values are sent to localhost and persisted only in the local `bridge/.env` file.
- `.env`, virtual environments and Python cache files are gitignored.
- The bridge exposes read-only status and market-data endpoints; there are no order-placement routes.
- Do not expose port 8765 through router port-forwarding, a public tunnel or a reverse proxy.

## Bridge endpoints

- `GET /api/health` — local process health.
- `GET /api/status` — Groww authentication status (never returns credentials).
- `POST /api/config/groww` — validate and save the TOTP token + secret locally.
- `GET /api/market/overview?symbol=NIFTY` — on-demand LTP snapshot.

## Troubleshooting

| Symptom | Check |
|---|---|
| Cannot connect to local bridge | Run `bridge\\start_bridge.bat` and keep the terminal open |
| Browser CORS / local network error | Allow local-network access for the dashboard; use the exact bridge URL |
| Groww authentication failed | Confirm the TOTP token and Base32 secret are the matching pair; verify the Groww API subscription and PC clock |
| Authentication passes but LTP probe fails | Confirm the subscription includes live market data and retry during market hours |
| No futures/options/depth/signal data | Those collectors and calculations are not part of this build yet |

## Official references

- [Groww Python SDK — authentication](https://groww.in/trade-api/docs/python-sdk)
- [Groww Python SDK — live data](https://groww.in/trade-api/docs/python-sdk/live-data)
- [Groww Python SDK — streaming feed](https://groww.in/trade-api/docs/python-sdk/feed)

## Disclaimer

Read-only market-data and decision-support foundation. No orders are placed. Quotes may be unavailable or delayed. This is not financial advice or a performance guarantee; paper-test and use independent risk controls.


## Private app access

The dashboard now uses Supabase Auth before revealing the workspace.

- Sign-in is by emailed magic link; there is no public self-registration.
- Only invited accounts can request a sign-in link.
- Newly invited accounts remain pending until the administrator approves them.
- The admin console supports invitations, approvals, suspension, revocation, and account-capacity visibility.
- Groww credentials remain in the local bridge and are separate from the app account.

Supabase project: `lglzoyxbuvybsvrqhtgi` (Mumbai). The browser uses only the publishable key; the service-role key is never included in this repository.

**Initial setup is not complete until** public signups are disabled, the app redirect URL is allow-listed, email delivery is configured, Edge Function secrets are set, and the administrator bootstrap has been completed. See the private [backend repository](https://github.com/Pinakbakshi/nifty-orderflow-users) for operator instructions.
