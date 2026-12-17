"""End-to-end smoke tests for CyberPhish Lab."""
import datetime as dt
import io

from app.extensions import db
from app.models import Campaign, CampaignParticipant, CampaignStatus, Participant
from app.services.url_analyzer import analyze


# --- auth & security ---------------------------------------------------------
def test_login_required_redirect(client):
    assert client.get("/").status_code == 302


def test_csrf_enforced(app):
    app.config["WTF_CSRF_ENABLED"] = True
    c = app.test_client()
    assert c.post("/login", data={"email": "admin@cyberphish.local",
                                  "password": "ChangeMe-Admin-2026"}).status_code == 400


def test_login_and_dashboard(auth):
    assert auth.get("/").status_code == 200


def test_bad_login_message(client):
    r = client.post("/login", data={"email": "admin@cyberphish.local", "password": "nope"})
    assert b"Invalid email or password" in r.data


def test_security_headers(auth):
    h = auth.get("/").headers
    assert h.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in h
    assert h.get("X-Content-Type-Options") == "nosniff"


def test_all_sections_load(auth):
    for path in ["/campaigns/", "/templates/", "/participants/", "/senders/",
                 "/reports/", "/url-analyzer/", "/settings/", "/docs/"]:
        assert auth.get(path).status_code == 200, path


# --- campaign lifecycle + educational landing --------------------------------
def test_campaign_flow_and_landing(app, auth):
    with app.app_context():
        p = Participant(email="x@corp.example", first_name="X", last_name="Y")
        db.session.add(p)
        db.session.commit()
        pid = p.id

    future = (dt.datetime.utcnow() + dt.timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
    r = auth.post("/campaigns/new", data={
        "name": "Test C", "template_id": "1", "sender_id": "0",
        "authorization_reference": "T-1", "authorized_by": "CISO",
        "authorized_scope": "scope", "expires_at": future})
    assert r.status_code == 302
    cid = int(r.headers["Location"].rstrip("/").split("/")[-1])

    auth.post(f"/campaigns/{cid}/participants", data={"participant_ids": str(pid)})
    auth.post(f"/campaigns/{cid}/status", data={"status": "active"})

    with app.app_context():
        enr = CampaignParticipant.query.filter_by(campaign_id=cid).first()
        token = enr.token

    r = auth.get(f"/s/{token}")
    assert r.status_code == 200
    assert b"simulated phishing" in r.data.lower()
    assert b'type="password"' not in r.data  # never a login form

    auth.post(f"/s/{token}/complete")
    with app.app_context():
        enr = CampaignParticipant.query.filter_by(campaign_id=cid).first()
        assert enr.opened_at is not None
        assert enr.training_completed_at is not None

    assert auth.get(f"/campaigns/{cid}/export.csv").status_code == 200
    assert auth.get(f"/reports/campaign/{cid}/report.pdf").data[:5] == b"%PDF-"


def test_invalid_simulation_link(client):
    assert client.get("/s/does-not-exist").status_code == 404


# --- participants import -----------------------------------------------------
def test_participant_import(app, auth):
    csv_data = b"email,first_name,department\nimp@corp.example,Imp,Ops\nBAD,No,X\n"
    auth.post("/participants/import",
              data={"file": (io.BytesIO(csv_data), "p.csv")},
              content_type="multipart/form-data")
    with app.app_context():
        assert Participant.query.filter_by(email="imp@corp.example").first() is not None
        assert Participant.query.filter_by(email="bad").first() is None


# --- RBAC --------------------------------------------------------------------
def test_viewer_cannot_create_campaign(app):
    from app.models import User, Role
    with app.app_context():
        v = User(email="v@corp.example", role=Role.VIEWER, is_active=True)
        v.set_password("ViewerPass-2026")
        db.session.add(v)
        db.session.commit()
    c = app.test_client()
    c.post("/login", data={"email": "v@corp.example", "password": "ViewerPass-2026"})
    assert c.get("/campaigns/new").status_code == 403
    assert c.get("/").status_code == 200


# --- URL analyzer ------------------------------------------------------------
def test_url_analyzer_classifies(app):
    with app.app_context():
        assert analyze("https://www.google.com")["risk"] == "low"
        assert analyze("http://192.168.0.1/admin")["risk"] == "high"
        assert analyze("javascript:alert(1)")["risk"] == "high"
        r = analyze("https://paypa1.com/login")
        assert r["risk"] in ("medium", "high")


def test_url_analyzer_no_crash_on_junk(app):
    with app.app_context():
        for junk in ["", "::::", "http://", "data:text/html,<x>", "a b c"]:
            assert "risk" in analyze(junk)
