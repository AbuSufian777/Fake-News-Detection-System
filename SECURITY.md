# Security policy

## Supported versions

| Version | Supported |
| --- | --- |
| 2.x | Yes |
| 1.x | No |

## Reporting a vulnerability

Do not open a public issue. Send a private report through GitHub Security Advisories on this repository, or contact the maintainer through the profile page. Include the version, the steps to reproduce and the impact. You get an answer within seven days.

## Risks this app already handles

- **Server-side request forgery (SSRF).** `fnd/scraper.py` accepts only `http` and `https`, rejects credentials in the URL, resolves the host name and refuses private, loopback, link-local, reserved and multicast addresses. `FND_ALLOW_PRIVATE_URLS` switches this off and must stay `false` on a public server.
- **Oversized requests.** `FND_MAX_UPLOAD_BYTES` caps the body; a larger request gets HTTP 413.
- **Debug mode.** `FND_DEBUG` is `false` by default. Never enable it on a public server, because the debugger allows code execution.
- **Untrusted HTML.** Evidence titles are escaped by Jinja2, and evidence links use `rel="noopener noreferrer nofollow"`.

## Risks to watch when you deploy

- Put the app behind a reverse proxy with TLS, a request rate limit and a request timeout.
- Run it as a non-root user, as the Dockerfile does.
- API keys are optional and off by default. Set `FND_API_KEYS` (and keep `.env` out of Git) or put a gateway in front before you expose `/api/*` to the internet. HTML form routes are not protected by API keys; rate-limit them at the proxy.
- `validate_url` resolves a host name and then fetches it, so a very fast DNS change (DNS rebinding) can slip past. For a hostile audience, pin the resolved IP and connect to it directly.
