"""Render simulation template content with safe placeholder substitution.

Supported placeholders: {{first_name}} {{last_name}} {{brand}} {{link}}
Only these tokens are replaced; no template-engine evaluation is performed on
admin-authored content, so there is no server-side template injection surface.
"""
from __future__ import annotations

import html


def render_content(text: str, *, first_name: str = "", last_name: str = "",
                   brand: str = "", link: str = "") -> str:
    if not text:
        return ""
    mapping = {
        "{{first_name}}": first_name or "there",
        "{{last_name}}": last_name or "",
        "{{brand}}": brand or "",
        "{{link}}": link or "#",
    }
    out = text
    for token, value in mapping.items():
        out = out.replace(token, value)
    return out


def sample_context(template) -> dict:
    return {
        "first_name": "Alex",
        "last_name": "Taylor",
        "brand": template.brand_label or "Example Brand",
        "link": "#simulation-link",
    }
