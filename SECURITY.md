# Security Policy

> Detailed architecture controls and the threat model are documented in [docs/08-security-and-privacy.md](docs/08-security-and-privacy.md).

---

## 1. Reporting a Vulnerability

If you discover a security issue in SAARTHI:

1. **Do not** open a public GitHub issue containing exploit details, secrets, or personal data.
2. Report it privately to the repository maintainers via GitHub Security Advisories (or the designated team maintainer contact once published — `OPEN DECISION`).
3. Include:
   - Affected component/endpoint
   - Steps to reproduce (using test/non-production data)
   - Potential impact and suggested remediation (if known)

---

## 2. Secret Handling

- **Never commit** API keys (`GEMINI_API_KEY`), JWT secrets, database passwords, or `.env` files.
- Keep all external API keys **exclusively on the backend**. Never prefix secret variables with `VITE_`.
- If a secret is accidentally committed, **rotate/revoke it immediately**—removing it in a later commit does not erase it from Git history.

---

## 3. Contributor Security Baseline

Before opening a PR, verify:
- Inputs are validated strictly via Pydantic (backend) and form checks (frontend).
- Database queries are parameterized via SQLAlchemy (no raw string concatenation).
- Protected endpoints enforce server-side role checks (`require_role`).
- User-submitted text and AI output are never injected as raw HTML (`dangerouslySetInnerHTML`, unsafe Leaflet popups).
- File uploads validate extension, MIME type, magic bytes, and size (`≤ 5 MB`).
- Logs omit passwords, tokens, API keys, and PII.

---

## 4. Scope Disclaimer

SAARTHI is a production-minded hackathon prototype. While we follow industry-standard secure development practices, no software can be claimed completely unhackable. Always verify dependencies and configuration before deploying to any public environment.
