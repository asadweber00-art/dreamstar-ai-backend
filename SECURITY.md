# Dreamstar AI Studio security notes

## Public website vs private control
The GitHub Pages website is intentionally public so visitors can open it. A public repository lets people read and download the source; it does not give them permission to push changes to the original repository. Only the owner and explicitly granted collaborators with write access can change the canonical source. Keep repository write access limited to trusted accounts and enable two-factor authentication on the GitHub account.

## Backend requirements before enabling generation
- Set `APP_ACCESS_KEY` to a randomly generated secret with at least 32 characters.
- Keep `ENGINE_ACCESS_TOKEN` and `HF_TOKEN` in server-side environment variables / GitHub Actions secrets only. Never put provider tokens in `index.html`, `app.js`, APK assets, or public files.
- Set `CORS_ALLOWED_ORIGINS` to the exact frontend origin(s), comma-separated. Default: `https://asadweber00-art.github.io`.
- Do not configure a test-only ZeroGPU endpoint as the production feature-film provider.
- Keep backend logs and environment variables private. Rotate any key immediately if it was pasted into a public issue, chat, source file, or screenshot.

## API protections in this build
- Generation, job status, and GPU test endpoints require `X-API-Key`.
- The API fails closed when the backend key is missing or shorter than 32 characters.
- Invalid-key attempts are throttled per client address.
- CORS is restricted to the configured frontend origin(s).
- API documentation routes are disabled; security headers are added; public health output omits local database paths.
- Prompt, image, and voice-profile payloads are validated and bounded.

## Generated video link protection
Generated MP4 files are served only through HMAC-signed links that expire after 24 hours. The signature is tied to the relative file path and expiry, and files are restricted to the generated-output directory. Anyone holding an active signed link can view that video until it expires; do not treat these links as private to a named account. The signing key is the server-side APP_ACCESS_KEY and must remain secret.

## Before first production launch
1. Configure a strong `APP_ACCESS_KEY` and exact CORS origins in the backend host.
2. Keep the repository's Hugging Face write token in GitHub Actions Secrets as `HF_TOKEN`.
3. Review GitHub collaborators and remove anyone who does not need write access.
4. Confirm APP_ACCESS_KEY is configured in the backend host; otherwise protected API calls and signed video delivery fail closed.
5. Verify the deployed backend rejects requests with no key and with a wrong key, and that unsigned/expired video links are rejected.
6. Verify the real GPU provider and storage are operational before enabling public generation.
