# notifications.py

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import date
from dotenv import load_dotenv
import os

load_dotenv()

SENDER = os.getenv("EMAIL_SENDER")
PASSWORD = os.getenv("EMAIL_APP_PASSWORD")
RECEIVER = os.getenv("EMAIL_RECEIVER")

# How many days before expiry to start warning
WARNING_DAYS = 30


def check_due_dates(vehicles: list) -> list:
    """
    Goes through all vehicles and returns a list of alerts.
    Each alert is a dict with vehicle number, field name, days left.
    """
    alerts = []
    today = date.today()

    for v in vehicles:
        checks = [
            ("Insurance",   v.insurance_expiry),
            ("FC",          v.fc_due_date),
            ("Service",     v.next_service_date),
            ("Tax",         v.tax_due_date),
        ]

        for label, due_date in checks:
            if not due_date:
                continue
            days_left = (due_date - today).days

            if days_left < 0:
                alerts.append({
                    "vehicle": v.vehicle_number,
                    "field": label,
                    "days_left": days_left,
                    "status": "OVERDUE",
                    "due_date": due_date
                })
            elif days_left <= WARNING_DAYS:
                alerts.append({
                    "vehicle": v.vehicle_number,
                    "field": label,
                    "days_left": days_left,
                    "status": "DUE SOON",
                    "due_date": due_date
                })

    return alerts


def build_email_body(user_name: str, alerts: list) -> str:
    """Build a clean HTML email from the alerts list."""

    rows = ""
    for a in alerts:
        color = "#e63946" if a["status"] == "OVERDUE" else "#f4a261"
        days_text = (
            f"<strong style='color:{color}'>{abs(a['days_left'])} days overdue</strong>"
            if a["days_left"] < 0
            else f"<strong style='color:{color}'>{a['days_left']} days left</strong>"
        )
        rows += f"""
        <tr>
          <td style='padding:10px; border-bottom:1px solid #eee;'>{a['vehicle']}</td>
          <td style='padding:10px; border-bottom:1px solid #eee;'>{a['field']}</td>
          <td style='padding:10px; border-bottom:1px solid #eee;'>{a['due_date']}</td>
          <td style='padding:10px; border-bottom:1px solid #eee;'>{days_text}</td>
        </tr>
        """

    return f"""
    <html><body style='font-family:Segoe UI,sans-serif; color:#1a1a2e;'>
      <div style='max-width:600px; margin:auto;'>
        <div style='background:#14213d; padding:20px; border-radius:8px 8px 0 0;'>
          <h2 style='color:#32e0c4; margin:0;'>⚙ Vehicle Management System</h2>
          <p style='color:#ccc; margin:4px 0 0;'>Alert Summary for {user_name}</p>
        </div>
        <div style='background:#fff; padding:20px; border:1px solid #dee2e6;'>
          <p>Hi <strong>{user_name}</strong>, the following items need your attention:</p>
          <table width='100%' style='border-collapse:collapse; margin-top:16px;'>
            <thead>
              <tr style='background:#0d7377; color:white;'>
                <th style='padding:10px; text-align:left;'>Vehicle</th>
                <th style='padding:10px; text-align:left;'>Item</th>
                <th style='padding:10px; text-align:left;'>Due Date</th>
                <th style='padding:10px; text-align:left;'>Status</th>
              </tr>
            </thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
        <div style='background:#f0f4f8; padding:12px; text-align:center;
                    border-radius:0 0 8px 8px; font-size:12px; color:#6c757d;'>
          Sent by Vehicle Management System · localhost
        </div>
      </div>
    </body></html>
    """


def send_alert_email(user_name: str, alerts: list):
    """
    Sends the alert email if there are any alerts.
    Call this from your login route.
    """
    if not alerts:
        return  # Nothing to send

    if not SENDER or not PASSWORD:
        print("Email credentials not configured — skipping email.")
        return

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"⚠ Vehicle Alerts for {user_name} — {len(alerts)} item(s) need attention"
        msg["From"] = SENDER
        msg["To"] = RECEIVER

        html_body = build_email_body(user_name, alerts)
        msg.attach(MIMEText(html_body, "html"))

        # Connect to Gmail's SMTP server
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SENDER, PASSWORD)
            server.sendmail(SENDER, RECEIVER, msg.as_string())

        print(f"Alert email sent — {len(alerts)} alert(s)")

    except Exception as e:
        # Never crash the app because of email failure
        print(f"Email send failed: {e}")