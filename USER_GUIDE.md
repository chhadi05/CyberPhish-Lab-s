# User Guide

This guide walks through running an authorized awareness exercise end to end.

## Roles

| Role | Can do |
|------|--------|
| **Super Administrator** | Everything, incl. user management. |
| **Campaign Manager** | Create/manage campaigns, templates, participants, senders; send emails. |
| **Security Analyst** | View dashboards, reports and the audit log; use the URL analyzer. |
| **Viewer** | Read-only dashboards and reports. |

## 1. Sign in

Go to `http://<host>:5000/` and sign in with your administrator account. Change
your password from the top-right **Password** link on first use.

## 2. Add a sender account

**Sender Accounts → New sender.** Configure SMTP (host/port/credentials) or Gmail
(OAuth — see [CONFIGURATION.md](CONFIGURATION.md)). Click **Test** to verify.
Secrets are stored encrypted and never displayed again.

## 3. Add participants

**Participants → Add participant**, or **Import CSV** with columns:

```
email,first_name,last_name,department,consent_reference
```

Record a consent/authorization reference so the basis for inclusion is documented.

## 4. Choose or create a template

**Templates** ships 7 built-in fictional scenarios. Preview any of them. To
customize, **Duplicate** a built-in (or **New template**) and edit the email and
the **educational landing page**. Placeholders: `{{first_name}}`, `{{brand}}`, `{{link}}`.

> The landing page must educate the participant — never recreate a login form.

## 5. Create a campaign

**Campaigns → New campaign.** Provide:
- name & description;
- the template and (optionally now) a sender;
- an **authorization record** — reference, approver, and scope (required);
- an optional schedule and a **link expiry** time.

## 6. Enrol participants & activate

On the campaign page, **Add participants**. Each gets a unique, unguessable
simulation link. Set a future expiry, then **Activate**.

## 7. Send training emails

With the campaign active and a verified sender attached, click **Send training
emails**. Sending is rate-limited; each recipient's status updates to sent/failed.
You can also copy individual links for manual distribution.

## 8. Track results

Participants who open their link reach the educational page and can mark training
complete. The **Dashboard** and **Reports** show delivery, open and completion
rates and an awareness funnel.

## 9. Export reports

**Reports → (campaign) → Export PDF / CSV.** Reports contain only awareness metrics
and non-sensitive interaction data.

## 10. Wrap up

Move the campaign to **Completed** (or let links expire). Use the recommendations
in the report to plan the next exercise.
