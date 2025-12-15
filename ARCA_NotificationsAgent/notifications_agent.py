"""
Robust ARCA Notifications Agent (final, safe)

- Default: dry-run (no email sent).
- To send real email: populate user_preferences.json with app password and run with --send.
- Accepts two user_preferences formats:
  1) Flat:
     { "email": "you@gmail.com", "email_password": "xxx", ... }
  2) Nested:
     { "email": { "sender": "...", "app_password": "...", "receiver": "..." }, ... }

Usage:
  python notifications_agent.py --dry-run   # preview (safe)
  python notifications_agent.py --send      # attempt to send (requires password)
"""
# -*- coding: utf-8 -*-
import sys
# Force UTF-8 encoding for stdout and stderr to handle emojis
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except AttributeError:
    # Python < 3.7 fallback (less likely needed but good for safety)
    import codecs
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
    sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())

import json
import smtplib
import argparse
from pathlib import Path
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

# Paths (using your actual file locations)
RESEARCHER_UPDATES = PROJECT_ROOT / "outputs" / "researcher_output_chroma.json"
AUDITOR_UPDATES = PROJECT_ROOT / "AuditorAgent" / "outputs" / "auditor_output.json"
GENERATOR_REPORT = PROJECT_ROOT / "GeneratorAgent" / "outputs" / "final_report.json"

USER_PREFS = BASE_DIR / "user_preferences.json"
HTML_TEMPLATE = BASE_DIR / "templates" / "email_template.html"
TXT_TEMPLATE = BASE_DIR / "templates" / "email_template.txt"
NEWSLETTERS_DIR = BASE_DIR / "outputs" / "newsletters"
LOGS_DIR = BASE_DIR / "outputs" / "logs"
STATE_FILE = BASE_DIR / "outputs" / "last_state.json"
DIRECT_NOTIFICATION_FILE = BASE_DIR / "outputs" / "temp_notification.json"

def safe_print(text):
    """Safely print text, removing emojis if encoding fails only for the terminal output."""
    try:
        print(text)
    except UnicodeEncodeError:
        # Fallback: remove non-ascii characters for console print
        print(text.encode('ascii', 'ignore').decode('ascii'))


# ---------------- helpers ----------------
def load_json_safe(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None

def _file_digest(path: Path) -> str:
    if not path.exists():
        return ""
    s = path.stat()
    return f"{int(s.st_mtime)}::{s.st_size}"

def _load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

def _save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")

def build_email_content(updates, recommendation):
    html_template = HTML_TEMPLATE.read_text(encoding="utf-8") if HTML_TEMPLATE.exists() else None
    txt_template = TXT_TEMPLATE.read_text(encoding="utf-8") if TXT_TEMPLATE.exists() else None

    if updates:
        html_updates = "".join(f"<li>{u}</li>" for u in updates)
        txt_updates = "\n - " + "\n - ".join(updates)
    else:
        html_updates = "<li>No updates</li>"
        txt_updates = "No updates"

    if html_template:
        html = html_template.replace("{{updates}}", html_updates).replace("{{recommendation}}", recommendation)
    else:
        html = f"<html><body><ul>{html_updates}</ul><p>{recommendation}</p></body></html>"

    if txt_template:
        text = txt_template.replace("{{updates}}", txt_updates).replace("{{recommendation}}", recommendation)
    else:
        text = f"Updates:\n{txt_updates}\n\nRecommendation: {recommendation}"

    return html, text

def normalize_prefs(raw):
    """
    Accept either flat or nested preference file and return normalized dict:
    {
      "sender": "...",
      "receiver": "...",
      "password": "...",
      "smtp_host": "...",
      "smtp_port": 587,
      other flags...
    }
    """
    if raw is None:
        return None

    # nested style: raw["email"] -> { sender, app_password, receiver, smtp_host,... }
    if isinstance(raw.get("email"), dict):
        e = raw["email"]
        sender = e.get("sender") or e.get("from") or ""
        receiver = e.get("receiver") or e.get("to") or sender
        password = e.get("app_password") or e.get("password") or ""
        smtp_host = raw.get("smtp_host") or e.get("smtp_host") or raw.get("email", {}).get("smtp_host") or "smtp.gmail.com"
        smtp_port = int(raw.get("smtp_port") or e.get("smtp_port") or 587)
    else:
        # flat style
        sender = raw.get("email") or raw.get("sender") or ""
        receiver = raw.get("receiver") or sender
        password = raw.get("email_password") or raw.get("app_password") or ""
        smtp_host = raw.get("smtp_host") or "smtp.gmail.com"
        smtp_port = int(raw.get("smtp_port") or 587)

    prefs = {
        "sender": sender.strip(),
        "receiver": receiver.strip(),
        "password": password.strip(),
        "smtp_host": smtp_host,
        "smtp_port": smtp_port,
        "frequency": raw.get("frequency", "daily"),
        "subscribe_internal": raw.get("subscribe_internal", True),
        "subscribe_national": raw.get("subscribe_national", True),
        "subscribe_international": raw.get("subscribe_international", True),
        "subscribe_high_risk": raw.get("subscribe_high_risk", True),
        "attach_pdf": raw.get("attach_pdf", False)
    }
    return prefs

def detect_updates(prefs, state):
    updates = []
    recommendation = "No new recommendations."

    # Researcher
    if prefs.get("subscribe_internal", True):
        digest = _file_digest(RESEARCHER_UPDATES)
        if digest and state.get("researcher_digest") != digest:
            r = load_json_safe(RESEARCHER_UPDATES)
            if r and isinstance(r, dict) and r.get("query"):
                updates.append(f"📘 Internal policy update detected (query: {r.get('query')}).")
            else:
                updates.append("📘 Internal policy updates detected (Researcher).")
            state["researcher_digest"] = digest

    # Generator
    if prefs.get("subscribe_national", True) or prefs.get("subscribe_international", True):
        digest = _file_digest(GENERATOR_REPORT)
        if digest and state.get("generator_digest") != digest:
            if prefs.get("subscribe_national", True):
                updates.append("🇲🇦 New national regulation or report detected (Generator).")
            if prefs.get("subscribe_international", True):
                updates.append("🌍 International regulation updates detected (Generator).")
            state["generator_digest"] = digest

    # Auditor
    if prefs.get("subscribe_high_risk", True):
        aud = load_json_safe(AUDITOR_UPDATES)
        if aud:
            items = aud.get("results", aud) if isinstance(aud, dict) else aud
            counts = {"HIGH":0,"MEDIUM":0,"LOW":0}
            try:
                for i in items:
                    sev = str(i.get("severity","")).upper() if isinstance(i, dict) else ""
                    if sev in counts:
                        counts[sev]+=1
            except Exception:
                pass
            if counts["HIGH"]>0:
                updates.append(f"⚠️ Auditor detected HIGH risks: {counts['HIGH']}.")
            if counts["MEDIUM"]>0:
                updates.append(f"‼️ Auditor detected MEDIUM risks: {counts['MEDIUM']}.")
            if counts["LOW"]>0 and counts["HIGH"]==0 and counts["MEDIUM"]==0:
                updates.append(f"ℹ️ Auditor detected LOW risks: {counts['LOW']}.")

    # recommendation
    if any("HIGH" in u or "High-risk" in u or "⚠️" in u for u in updates):
        recommendation = "Immediate attention required for HIGH risk items."
    elif any("MEDIUM" in u or "‼️" in u for u in updates):
        recommendation = "Medium-level conflicts detected. Review MEDIUM risks with the compliance team."
    elif updates:
        recommendation = "Review the changes and follow recommended actions."

    return updates, recommendation, state

def send_email_smtp(prefs, to_email, subject, text, html, attach_pdf=False, dry_run=True):
    """
    If dry_run True -> do not send, just return the message.
    If dry_run False -> attempt to send via SMTP using prefs["smtp_host"], prefs["smtp_port"], prefs["sender"], prefs["password"].
    """
    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = prefs.get("sender", "")
    msg["To"] = to_email

    msg.attach(MIMEText(text, "plain"))
    msg.attach(MIMEText(html, "html"))

    if attach_pdf and GENERATOR_REPORT.exists():
        part = MIMEApplication(GENERATOR_REPORT.read_bytes(), _subtype="pdf")
        part.add_header("Content-Disposition", "attachment", filename="ARCA_Report.pdf")
        msg.attach(part)

    if dry_run:
        return msg

    # real send
    password = prefs.get("password", "")
    if not password:
        raise RuntimeError("Email password missing. Put your app password in user_preferences.json.")

    # password must be single line
    if "\n" in password or "\r" in password:
        raise RuntimeError("Email password contains newline characters. Ensure the app password is pasted on ONE line.")

    smtp_host = prefs.get("smtp_host", "smtp.gmail.com")
    smtp_port = int(prefs.get("smtp_port", 587))

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.starttls()
            # if smtp needs username separate from sender, use sender as username
            server.login(prefs.get("sender"), password)
            server.sendmail(prefs.get("sender"), [to_email], msg.as_string())
    except Exception as e:
        raise

    return msg

def main(dry_run=True):
    NEWSLETTERS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

    raw = load_json_safe(USER_PREFS)
    if raw is None:
        print("[ERROR] user_preferences.json missing or invalid JSON. Create it and try again.")
        return

    prefs = normalize_prefs(raw)
    if not prefs.get("sender"):
        print("[ERROR] Sender email missing in preferences. Edit user_preferences.json and add your sender.")
        return

    state = _load_state()
    updates, recommendation, new_state = detect_updates(prefs, state)
    _save_state(new_state)

    if not updates:
        print("[INFO] No updates detected. Nothing to send.")
        return

    html, text = build_email_content(updates, recommendation)
    subject = "📢 ARCA – Compliance Updates"
    to_email = prefs.get("receiver", prefs.get("sender"))

    print("[INFO] Updates detected:")
    for u in updates:
        print(" -", u)
    print("[INFO] Recommendation:", recommendation)
    print("[INFO] Preparing message (dry_run={}):".format(dry_run))

    try:
        msg = send_email_smtp(prefs, to_email, subject, text, html, attach_pdf=prefs.get("attach_pdf", False), dry_run=dry_run)
        ts = datetime.now().strftime("%Y_%m_%d_%H%M%S")
        (NEWSLETTERS_DIR / f"newsletter_{ts}.html").write_text(html, encoding="utf-8")
        (NEWSLETTERS_DIR / f"newsletter_{ts}.txt").write_text(text, encoding="utf-8")
        log = {"sent_at": datetime.now().isoformat(), "updates": updates, "recommendation": recommendation, "dry_run": dry_run}
        (LOGS_DIR / f"log_{ts}.json").write_text(json.dumps(log, indent=2), encoding="utf-8")

        if dry_run:
            print("[DRY RUN] Email prepared but NOT sent (dry-run).")
            print("---- Plain text preview ----")
            print(text)
        else:
            print("[OK] Email sent successfully.")
    except Exception as e:
        print("[ERROR] Failed to send email or prepare it:", repr(e))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--send", action="store_true", help="Send real email (requires password in user_preferences.json)")
    parser.add_argument("--dry-run", action="store_true", help="Dry run (no email sent)")
    parser.add_argument("--direct", action="store_true", help="Send direct notification from temp_notification.json")
    args = parser.parse_args()
    
    # Handle direct notification mode (called by notification_service.py)
    if args.direct:
        try:
            if not DIRECT_NOTIFICATION_FILE.exists():
                safe_print("[ERROR] Direct notification file not found")
                sys.exit(1)
            
            notification_data = load_json_safe(DIRECT_NOTIFICATION_FILE)
            if not notification_data or "notification" not in notification_data:
                safe_print("[ERROR] Invalid notification data")
                sys.exit(1)
            
            payload = notification_data["notification"]
            raw = load_json_safe(USER_PREFS)
            if raw is None:
                safe_print("[ERROR] user_preferences.json missing or invalid JSON")
                sys.exit(1)
            
            prefs = normalize_prefs(raw)
            if not prefs.get("sender"):
                safe_print("[ERROR] Sender email missing in preferences")
                sys.exit(1)
            
            # Build simple email content
            subject = payload.get("subject", "ARCA Notification")
            message = payload.get("message", "")
            to_email = payload.get("to", prefs.get("receiver", prefs.get("sender")))
            
            html = f"<html><body><pre>{message}</pre></body></html>"
            text = message
            
            safe_print(f"[INFO] Sending direct notification to {to_email}")
            safe_print(f"[INFO] Subject: {subject}")
            
            # Always send (not dry-run) for direct notifications
            msg = send_email_smtp(prefs, to_email, subject, text, html, attach_pdf=False, dry_run=False)
            
            # Log the notification
            ts = datetime.now().strftime("%Y_%m_%d_%H%M%S")
            LOGS_DIR.mkdir(parents=True, exist_ok=True)
            log = {"sent_at": datetime.now().isoformat(), "subject": subject, "to": to_email, "direct": True}
            (LOGS_DIR / f"log_{ts}.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
            
            safe_print("[OK] Direct notification sent successfully")
            
            # Clean up temp file
            DIRECT_NOTIFICATION_FILE.unlink()
            
        except Exception as e:
            safe_print(f"[ERROR] Failed to send direct notification: {repr(e)}")
            sys.exit(1)
    else:
        # Normal mode (file watching)
        dry = True if (args.dry_run or not args.send) else False
        main(dry_run=dry)
