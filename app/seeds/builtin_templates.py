"""Built-in, fictional security-awareness templates.

All brands below are FICTIONAL. These templates never reproduce a real
service's login page; following a simulation link always leads to an
educational awareness page. Supported placeholders in email_body:
  {{first_name}}  {{brand}}  {{link}}
"""
from __future__ import annotations

_WARNING_SIGNS_COMMON = """
<ul>
  <li><strong>Sense of urgency</strong> — real services rarely demand action "within 24 hours".</li>
  <li><strong>Mismatched or look-alike links</strong> — hover a link before clicking and read the real domain.</li>
  <li><strong>Generic greetings</strong> — "Dear customer" instead of your name.</li>
  <li><strong>Requests for credentials or payment</strong> — legitimate providers don't ask for passwords by email.</li>
  <li><strong>Unexpected attachments</strong> — don't open files you weren't expecting.</li>
</ul>
"""


def _landing(body_intro: str) -> str:
    return (
        f"<p>{body_intro}</p>"
        "<p>If this had been a real phishing attack, clicking the link could have "
        "exposed your account or your organization. Here's what gave it away:</p>"
        f"{_WARNING_SIGNS_COMMON}"
        "<p><strong>What to do next time:</strong> report suspicious messages to your "
        "security team, don't click unknown links, and verify requests through a channel "
        "you trust.</p>"
    )


BUILTIN_TEMPLATES = [
    {
        "name": "Suspicious Email Awareness",
        "category": "suspicious-email",
        "brand_label": "NimbusMail",
        "subject": "[Action Required] Unusual activity on your NimbusMail account",
        "email_body": (
            "<p>Hi {{first_name}},</p>"
            "<p>We detected an unusual sign-in attempt on your <strong>{{brand}}</strong> "
            "account. For your protection, please review this activity immediately.</p>"
            "<p><a href=\"{{link}}\">Review sign-in activity</a></p>"
            "<p>If you do not act within 24 hours your account may be limited.</p>"
            "<p>— The {{brand}} Security Team</p>"
        ),
        "scenario": "A classic 'suspicious activity' lure pressuring the recipient to click quickly.",
        "landing_headline": "This was a simulated phishing test",
        "landing_body": _landing(
            "You clicked a link in a simulated phishing email as part of an authorized "
            "security-awareness exercise. No account was affected and nothing was collected."
        ),
        "awareness_message": "Pause before you click. Urgency is a pressure tactic.",
    },
    {
        "name": "Fake Delivery Notification Awareness",
        "category": "delivery",
        "brand_label": "GlobalParcel",
        "subject": "Your GlobalParcel delivery could not be completed",
        "email_body": (
            "<p>Hello {{first_name}},</p>"
            "<p>Our courier attempted to deliver your package but a small customs fee "
            "is outstanding. Confirm your details to reschedule delivery.</p>"
            "<p><a href=\"{{link}}\">Reschedule my delivery</a></p>"
            "<p>Tracking ref: GP-{{first_name}}-8841</p>"
            "<p>{{brand}} Logistics</p>"
        ),
        "scenario": "Package-delivery lure requesting a 'small fee' and personal details.",
        "landing_headline": "This was a simulated phishing test",
        "landing_body": _landing(
            "You followed a fake delivery notification in an authorized awareness exercise. "
            "Real couriers don't collect fees through emailed links like this."
        ),
        "awareness_message": "Unexpected delivery fees by email are a common scam.",
    },
    {
        "name": "Password Security Awareness",
        "category": "password",
        "brand_label": "Acme Corp IT",
        "subject": "Your password expires today — action needed",
        "email_body": (
            "<p>Dear {{first_name}},</p>"
            "<p>Your corporate password expires <strong>today</strong>. To avoid losing "
            "access, update it now using the secure portal below.</p>"
            "<p><a href=\"{{link}}\">Update my password</a></p>"
            "<p>{{brand}} Service Desk</p>"
        ),
        "scenario": "Password-expiry lure driving the user to a fake 'portal'.",
        "landing_headline": "This was a simulated phishing test",
        "landing_body": _landing(
            "You clicked a password-expiry lure in an authorized awareness exercise. "
            "No password was requested or collected."
        ),
        "awareness_message": "Change passwords only through bookmarked, known-good portals.",
    },
    {
        "name": "Social Engineering Awareness",
        "category": "social-engineering",
        "brand_label": "Office of the CEO",
        "subject": "Quick favour — are you at your desk?",
        "email_body": (
            "<p>Hi {{first_name}},</p>"
            "<p>I'm in back-to-back meetings and need you to handle something discreetly. "
            "Can you action the request at this link right away? I'm counting on you.</p>"
            "<p><a href=\"{{link}}\">Open the request</a></p>"
            "<p>Sent from my phone</p>"
        ),
        "scenario": "CEO-impersonation / pretexting lure exploiting authority and urgency.",
        "landing_headline": "This was a simulated phishing test",
        "landing_body": _landing(
            "You responded to a simulated 'executive request' (a pretexting attack) in an "
            "authorized awareness exercise."
        ),
        "awareness_message": "Verify unusual requests from leadership through a second channel.",
    },
    {
        "name": "Suspicious Attachment Awareness",
        "category": "attachment",
        "brand_label": "FinServe Billing",
        "subject": "Invoice #44921 attached — payment overdue",
        "email_body": (
            "<p>Hello {{first_name}},</p>"
            "<p>Please find your overdue invoice. Open the attached document to review "
            "the outstanding balance and avoid late fees.</p>"
            "<p><a href=\"{{link}}\">Open invoice document</a></p>"
            "<p>{{brand}}</p>"
        ),
        "scenario": "Invoice lure encouraging the user to open a malicious 'attachment'.",
        "landing_headline": "This was a simulated phishing test",
        "landing_body": _landing(
            "You opened a simulated malicious attachment lure in an authorized awareness "
            "exercise. No file was downloaded."
        ),
        "awareness_message": "Don't open invoices or attachments you weren't expecting.",
    },
    {
        "name": "Account Security Notification Awareness",
        "category": "account-security",
        "brand_label": "StreamVault",
        "subject": "New device signed in to your StreamVault account",
        "email_body": (
            "<p>Hi {{first_name}},</p>"
            "<p>A new device just signed in to your <strong>{{brand}}</strong> account. "
            "If this wasn't you, secure your account now.</p>"
            "<p><a href=\"{{link}}\">Secure my account</a></p>"
            "<p>{{brand}} Trust &amp; Safety</p>"
        ),
        "scenario": "'New device sign-in' lure prompting the user to 'secure' their account.",
        "landing_headline": "This was a simulated phishing test",
        "landing_body": _landing(
            "You clicked a 'new device sign-in' lure in an authorized awareness exercise."
        ),
        "awareness_message": "Check account activity from the app, not from email links.",
    },
    {
        "name": "Corporate Security Awareness",
        "category": "corporate",
        "brand_label": "Acme Corp Security",
        "subject": "Mandatory security policy acknowledgement",
        "email_body": (
            "<p>Dear {{first_name}},</p>"
            "<p>All staff must acknowledge the updated security policy today. Failure to "
            "comply may affect system access. Acknowledge via the portal below.</p>"
            "<p><a href=\"{{link}}\">Acknowledge policy</a></p>"
            "<p>{{brand}}</p>"
        ),
        "scenario": "Compliance-pressure lure impersonating an internal security team.",
        "landing_headline": "This was a simulated phishing test",
        "landing_body": _landing(
            "You followed a simulated internal 'policy acknowledgement' lure in an "
            "authorized awareness exercise."
        ),
        "awareness_message": "Confirm internal mandates through your intranet, not email links.",
    },
]
