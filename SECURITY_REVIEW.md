# SENTINEL security review and deployment boundaries

This is a source-level hardening pass, not a certification or a guarantee that the application has no vulnerabilities.

## Changes in this package

- Backend authentication supports the generated local device token and server-verified Firebase ID tokens.
- Remote Firebase access fails closed unless Firebase Admin credentials, the matching project ID, and exactly one configured owner UID are present. Multiple UIDs are rejected by the verifier because the current data store and Windows companion are single-owner, not tenant-isolated.
- Local development's no-token mode is restricted to loopback clients and can be disabled with `SENTINEL_REQUIRE_AUTH=true`.
- The browser API client sends the current Firebase ID token when no local device token is configured, including streamed chat requests.
- Chat attachments and document read/search/compare/convert routes validate paths against allowed roots before reading.
- Uploads enforce a 25 MiB content limit, strict base64 decoding, and filename normalization.
- Public health checks expose liveness only. API activity logging skips health probes.
- Production mode disables interactive OpenAPI/Swagger documentation.
- Windows-style path traversal and protected Windows write paths are checked even when tests run on a non-Windows host.
- `.gitignore` excludes service-account key files and common private-key formats.

## Required remote configuration

Set these in the hosting provider's secret/configuration panel (never commit real values):

- `SENTINEL_ENV=production`
- `SENTINEL_REQUIRE_AUTH=true`
- `FIREBASE_PROJECT_ID=<exact Firebase project ID>`
- `FIREBASE_SERVICE_ACCOUNT_JSON=<service-account JSON as one-line JSON>`
- `SENTINEL_FIREBASE_ALLOWED_UIDS=<one trusted owner UID>`
- `SENTINEL_CORS_ORIGINS=<exact HTTPS frontend origin(s)>`

The frontend Firebase web configuration in `frontend/src/services/firebase.js` must belong to the same Firebase project. The web API key is a public client identifier; the Admin service-account JSON is a private server secret.

## Important architecture limits

- SENTINEL currently uses a shared local SQLite database and controls one Windows machine. Firebase allowlisting is deliberately restricted to one owner UID. Do not enable multiple unrelated Firebase users until per-user ownership is implemented for conversations, messages, memories, activity, files, permissions, and device commands.
- A cloud-hosted backend cannot reach a Windows Companion bound to `127.0.0.1` on a user's computer. Firebase authentication does not provide that network route. Keep backend + companion together on the trusted Windows machine for local desktop control. Remote desktop control needs a separately designed authenticated encrypted VPN/tunnel or managed relay, device pairing, revocation, and authorization.
- Do not expose the Companion port (8765) directly to the public internet.
- Keep HTTPS enabled at the public edge, restrict CORS to exact origins, rotate service credentials if exposed, and protect the hosting provider account.
- This pass does not include an external penetration test, Windows-host execution testing, load testing, or a full frontend production build.

## Verification performed in this environment

- Python bytecode compilation: passed.
- JavaScript syntax check for `frontend/src/services/api.js`: passed.
- JSON parsing for `railway.json` and `frontend/package.json`: passed.
- Focused regression suite: 34 tests passed.
- Full test collection is currently blocked in this environment because `langgraph` is not installed and outbound package access is unavailable. Install `backend/requirements.txt` and run the complete suite on the target machine before deployment.
- Frontend dependency installation/build could not be run here because outbound package access is unavailable.
