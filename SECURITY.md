# Security & Acceptable Use

CyberPhish Lab is a **defensive** security-awareness training platform. This
document describes its security model and the boundaries that make it a training
tool rather than an attack tool.

## Acceptable use

- Use **only** against participants you are **authorized** to test, within a
  **documented scope**. Every campaign requires an authorization reference,
  an approver, and a scope statement.
- Simulation links point **only** at this CyberPhish Lab deployment
  (`PUBLIC_BASE_URL`). Arbitrary external redirect targets are not possible.
- Templates use **fictional** brands and scenarios.

## What CyberPhish Lab deliberately does NOT do

- It does **not** reproduce real services' login pages.
- It does **not** collect or store passwords, OTPs, authentication cookies,
  session tokens, or any form field values from participants. The data model has
  no fields for them.
- It does **not** intercept authentication, bypass MFA, steal sessions, or tunnel
  a capture server to the public internet.
- When a participant follows a simulation link, they always reach an **educational
  awareness page** explaining the warning signs.

## Application security controls

| Area | Control |
|------|---------|
| Passwords | Argon2id hashing (memory-hard), strength policy (≥12 chars, mixed). |
| Authorization | 4-role RBAC: Super Administrator, Campaign Manager, Security Analyst, Viewer. |
| Sessions | HttpOnly, SameSite=Lax, Secure (when `SESSION_COOKIE_SECURE=1`), strong session protection. |
| CSRF | Flask-WTF CSRF tokens on all state-changing forms. |
| Secrets at rest | SMTP passwords and OAuth tokens encrypted with Fernet (`ENCRYPTION_KEY`); never shown in UI, logs or reports. |
| HTTP headers | CSP, X-Frame-Options: DENY, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, HSTS (HTTPS). |
| Rate limiting | Global + stricter limits on login and simulation endpoints. |
| Audit logging | Append-only record of logins, campaign/sender/user/template changes, sends and exports. |
| Input handling | Server-side validation; output escaped by Jinja2 autoescaping. |
| Open redirect | `next` after login restricted to same-site relative paths. |

## URL Security Analyzer — anti-SSRF

- The submitted URL is **untrusted input** and is **never fetched** by the server.
- **No DNS resolution** is performed by default, so the server makes no outbound
  connection toward the analysed host (which could reach internal resources).
- IP-literal hosts are checked locally against private/reserved ranges and flagged.

## Data handling & privacy

- Only the minimum participant data needed to run an exercise is collected
  (email, name, department, consent reference).
- Reports and exports contain only awareness metrics and non-sensitive interaction
  data (timestamps, delivery status).
- Local databases may contain participant PII — they are excluded from version
  control (see `.gitignore`) and should be protected accordingly.

## Reporting a vulnerability

Open a private security advisory on the repository, or contact the Cyber Secret
Society maintainers. Please do not file public issues for security reports.
