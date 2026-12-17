"""Defensive, heuristic URL analyzer.

Design principles (anti-SSRF):
  * The submitted URL is treated as UNTRUSTED input.
  * The URL is NEVER fetched or opened server-side.
  * No DNS resolution is performed by default, so the server makes no outbound
    request toward the analysed host (which could reach internal resources).
  * IP-literal hosts are checked locally against private/reserved ranges and
    flagged — the analyzer reports, it does not connect.

Optional VirusTotal lookups run ONLY when VIRUSTOTAL_API_KEY is set, and send
just the URL (not any user data) to VirusTotal.
"""
from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit

_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*:")


def _safe_port(parts):
    try:
        return parts.port
    except ValueError:
        return None

# Common URL-shortener hosts
SHORTENERS = {
    "bit.ly", "tinyurl.com", "goo.gl", "t.co", "ow.ly", "is.gd", "buff.ly",
    "cutt.ly", "rebrand.ly", "bl.ink", "shorturl.at", "rb.gy", "tiny.cc",
}

# Brand names commonly targeted by typosquatting
BRANDS = [
    "google", "facebook", "instagram", "microsoft", "apple", "amazon", "paypal",
    "netflix", "linkedin", "whatsapp", "outlook", "office365", "dropbox", "github",
    "coinbase", "binance", "wellsfargo", "chase", "bankofamerica", "icloud",
]

SUSPICIOUS_TLDS = {
    "zip", "mov", "xyz", "top", "gq", "ml", "cf", "tk", "work", "click", "link",
    "country", "kim", "science", "party", "review", "stream",
}

_HOST_RE = re.compile(r"^[a-zA-Z0-9.\-:_\[\]]+$")


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _classify(score: int) -> str:
    if score >= 6:
        return "high"
    if score >= 3:
        return "medium"
    return "low"


def analyze(url: str) -> dict:
    url = (url or "").strip()
    indicators: list[dict] = []
    score = 0

    def add(weight: int, title: str, detail: str):
        nonlocal score
        score += weight
        indicators.append({"title": title, "detail": detail, "weight": weight})

    if len(url) > 2048:
        return {"url": url[:120] + "…", "risk": "high", "score": 10,
                "indicators": [{"title": "Excessively long URL",
                                "detail": "URL exceeds 2048 characters.", "weight": 10}],
                "parsed": None, "recommendations": _recs("high")}

    parts = urlsplit(url if _SCHEME_RE.match(url) else "http://" + url)
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    port = _safe_port(parts)

    if scheme in {"javascript", "data", "file", "vbscript"}:
        add(8, "Dangerous scheme", f"The '{scheme}:' scheme can execute code or read local files.")
    elif scheme == "http":
        add(2, "No HTTPS", "The link uses plain HTTP; traffic is not encrypted.")

    if not host or not _HOST_RE.match(host):
        add(3, "Malformed or missing host", "The host portion looks invalid.")
        return _finish(url, parts, score, indicators)

    # '@' in the authority (credential-in-URL / obfuscation)
    if "@" in (parts.netloc or ""):
        add(5, "Credentials or obfuscation in URL",
            "An '@' in the address can hide the real destination that follows it.")

    # IP-literal host
    ip_obj = None
    try:
        ip_obj = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        ip_obj = None
    if ip_obj is not None:
        add(4, "IP address instead of a domain",
            "Legitimate services almost always use a domain name, not a raw IP.")
        if (ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local
                or ip_obj.is_reserved):
            add(5, "Points at an internal/private address",
                f"{host} is a private/reserved address — treat as internal and do not fetch.")
    else:
        labels = host.split(".")
        tld = labels[-1] if len(labels) > 1 else ""

        # Punycode / IDN homograph
        if "xn--" in host:
            add(5, "Internationalized (punycode) domain",
                "Punycode domains can imitate real brands using look-alike characters.")

        # Shortener
        reg = ".".join(labels[-2:]) if len(labels) >= 2 else host
        if reg in SHORTENERS:
            add(3, "URL shortener", f"{reg} hides the true destination behind a redirect.")

        # Suspicious TLD
        if tld in SUSPICIOUS_TLDS:
            add(2, "Low-reputation TLD", f".{tld} is frequently abused for malicious sites.")

        # Excessive subdomains
        if len(labels) >= 5:
            add(2, "Many subdomains", f"{len(labels)} labels — brand names are often buried in subdomains.")

        # Hyphen-heavy
        if host.count("-") >= 3:
            add(1, "Hyphen-heavy host", "Many hyphens are common in fake look-alike domains.")

        # Brand look-alike / typosquatting
        for brand in BRANDS:
            if brand in host and brand not in {reg.split('.')[0]}:
                add(3, "Brand name in subdomain/path position",
                    f"'{brand}' appears outside the registered domain — a common spoofing trick.")
                break
            for lbl in labels[:-1]:
                d = _levenshtein(lbl, brand)
                if 0 < d <= 2 and abs(len(lbl) - len(brand)) <= 2 and len(brand) >= 5:
                    add(4, "Possible typosquatting",
                        f"'{lbl}' is one or two characters away from '{brand}'.")
                    break

    # Non-standard port
    if port and port not in (80, 443):
        add(1, "Non-standard port", f"Port {port} is unusual for web traffic.")

    # Encoded characters in path/query
    if "%" in (parts.path + "?" + parts.query) and re.search(r"%[0-9a-fA-F]{2}", url):
        add(1, "Percent-encoded characters", "Encoding can be used to disguise the real path.")

    return _finish(url, parts, score, indicators)


def _finish(url, parts, score, indicators) -> dict:
    risk = _classify(score)
    return {
        "url": url,
        "risk": risk,
        "score": score,
        "indicators": indicators or [{"title": "No strong indicators found",
                                      "detail": "No common phishing signals detected by the heuristics. "
                                      "This is not a guarantee of safety.", "weight": 0}],
        "parsed": {
            "scheme": parts.scheme, "host": parts.hostname, "port": _safe_port(parts),
            "path": parts.path, "query": parts.query,
        },
        "recommendations": _recs(risk),
    }


def _recs(risk: str) -> list[str]:
    base = [
        "Do not enter credentials or personal data on a page reached from an unexpected link.",
        "Hover over links to confirm the real domain before clicking.",
        "Report suspicious links to your security team.",
    ]
    if risk == "high":
        return ["Do not open this URL. Treat it as hostile until proven otherwise."] + base
    if risk == "medium":
        return ["Open only if you are certain of the source; verify the domain carefully."] + base
    return base
