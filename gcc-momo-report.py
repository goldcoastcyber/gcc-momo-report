#!/usr/bin/env python3
"""
GoldCoast Cyber - gcc-momo-report
Consent-based Mobile Money scam report collector & pattern analyzer for Ghana.

Usage:
  python3 gcc-momo-report.py add
  python3 gcc-momo-report.py analyze
  python3 gcc-momo-report.py export-victim <report_id>
"""
import sys, json, os, datetime, re, csv, uuid

DATA_DIR = "data"
REPORTS_DIR = "reports"
DB_FILE = os.path.join(DATA_DIR, "momo_reports.json")

SCAM_KEYWORDS = [
    "wrong transfer", "cash out", "otp", "pin", "agent", "urgent",
    "refund", "double", "promo", "prize", "winner", "loan",
    "verify", "blocked", "suspended", "customer care", "momo"
]

def ensure_dirs():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)

def load_db():
    ensure_dirs()
    if not os.path.exists(DB_FILE):
        return []
    with open(DB_FILE) as f:
        return json.load(f)

def save_db(data):
    ensure_dirs()
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=2)

def mask_phone(phone):
    p = re.sub(r"\D", "", phone or "")
    if len(p) >= 4:
        return "*" * (len(p) - 4) + p[-4:]
    return "**"

def add_report():
    print("=== GoldCoast Cyber MoMo Scam Report ===")
    print("Do NOT enter your own PIN, OTP, or passwords.\n")

    number = input("Scammer phone number (or leave blank): ").strip()
    message = input("Scam message text (what they sent): ").strip()
    amount = input("Amount involved (GHS, or 0 if none): ").strip()
    channel = input("Channel (MoMo / SMS / WhatsApp / Call / Other): ").strip() or "Other"
    date = input("Date of incident (YYYY-MM-DD, or leave blank for today): ").strip()
    if not date:
        date = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d")

    consent = input("Do you consent to anonymously include this report in scam pattern analysis? (yes/no): ").strip().lower()
    if consent not in ("yes", "y"):
        print("[!] Consent is required to store this report. Exiting.")
        return

    report_id = str(uuid.uuid4())[:8]
    lower_msg = (message or "").lower()
    hits = [kw for kw in SCAM_KEYWORDS if kw in lower_msg]

    record = {
        "report_id": report_id,
        "created": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "scammer_number": number,
        "scammer_number_masked": mask_phone(number),
        "message": message,
        "amount_ghs": amount,
        "channel": channel,
        "incident_date": date,
        "keyword_hits": hits,
        "consent": True
    }

    db = load_db()
    db.append(record)
    save_db(db)

    print(f"\n[+] Report saved. ID: {report_id}")
    print(f"[+] Masked number: {record['scammer_number_masked']}")
    if hits:
        print(f"[+] Scam keyword indicators: {', '.join(hits)}")
    print("[*] Keep this report ID. You can export a victim report to submit to CSA / Police.")

    # Auto-generate victim report
    export_victim(report_id)

def analyze():
    db = load_db()
    if not db:
        print("[!] No reports found.")
        return

    total = len(db)
    number_counts = {}
    keyword_counts = {}
    channel_counts = {}
    amount_total = 0.0

    for r in db:
        num = re.sub(r"\D", "", r.get("scammer_number") or "")
        if num:
            number_counts[num] = number_counts.get(num, 0) + 1
        for kw in r.get("keyword_hits", []):
            keyword_counts[kw] = keyword_counts.get(kw, 0) + 1
        ch = r.get("channel", "Other")
        channel_counts[ch] = channel_counts.get(ch, 0) + 1
        try:
            amount_total += float(r.get("amount_ghs") or 0)
        except Exception:
            pass

    top_numbers = sorted(number_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    top_keywords = sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True)[:10]

    print("\n=== GoldCoast Cyber MoMo Scam Pattern Analysis ===")
    print(f"Total reports: {total}")
    print(f"Total reported amount: GHS {amount_total:,.2f}")
    print("\nTop channels:")
    for ch, c in sorted(channel_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  - {ch}: {c}")
    print("\nTop reported numbers (masked):")
    for num, c in top_numbers:
        print(f"  - {mask_phone(num)}: {c} report(s)")
    print("\nTop scam keywords:")
    for kw, c in top_keywords:
        print(f"  - {kw}: {c}")

    summary = {
        "generated": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "total_reports": total,
        "total_amount_ghs": round(amount_total, 2),
        "top_channels": channel_counts,
        "top_numbers_masked": [{"masked": mask_phone(n), "count": c} for n, c in top_numbers],
        "top_keywords": keyword_counts
    }
    path = os.path.join(REPORTS_DIR, f"momo-pattern-summary-{datetime.datetime.now(datetime.UTC).strftime('%Y%m%d')}.json")
    with open(path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\n[+] Summary saved: {path}")

def export_victim(report_id):
    db = load_db()
    rec = next((r for r in db if r.get("report_id") == report_id), None)
    if not rec:
        print(f"[!] Report ID {report_id} not found.")
        return

    html_path = os.path.join(REPORTS_DIR, f"momo-victim-report-{report_id}.html")
    with open(html_path, "w") as f:
        f.write(build_victim_html(rec))
    print(f"[+] Victim report saved: {html_path}")

    # also save a plain text version for easy copy/paste
    txt_path = os.path.join(REPORTS_DIR, f"momo-victim-report-{report_id}.txt")
    with open(txt_path, "w") as f:
        f.write(build_victim_text(rec))
    print(f"[+] Victim text saved: {txt_path}")

def build_victim_text(rec):
    return f"""GOLDCOAST CYBER - MOMO SCAM REPORT

Report ID: {rec['report_id']}
Date filed: {rec['created']}
Incident date: {rec['incident_date']}
Channel: {rec['channel']}
Scammer number (masked): {rec['scammer_number_masked']}
Amount (GHS): {rec['amount_ghs']}
Message: {rec['message']}

SUBMIT THIS REPORT TO:
- Cyber Security Authority (CSA):
  Call/Text: 292
  WhatsApp: 0501603111
  Email: report@csa.gov.gh
- Ghana Police Cybercrime Unit (if financial loss occurred)

DO NOT share your PIN, OTP, or passwords with anyone.
Prepared by GoldCoast Cyber - Accra, Ghana | +233 249 391 149
"""

def build_victim_html(rec):
    def esc(x):
        return str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    hits = ", ".join(rec.get("keyword_hits", [])) or "None"
    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>GoldCoast Cyber MoMo Scam Report</title>
<style>
body {{ font-family: Arial, sans-serif; background:#f3f4f6; padding:24px; color:#111827; }}
.card {{ max-width:800px; margin:auto; background:#fff; border-radius:12px; box-shadow:0 4px 20px rgba(0,0,0,.08); overflow:hidden; }}
.header {{ background:#0f172a; color:#facc15; padding:20px 28px; }}
.content {{ padding:24px 28px; line-height:1.6; }}
h2 {{ border-bottom:2px solid #facc15; padding-bottom:6px; }}
.label {{ font-weight:bold; }}
.footer {{ background:#f9fafb; padding:16px 28px; font-size:12px; color:#6b7280; border-top:1px solid #e5e7eb; }}
</style></head><body>
<div class="card">
<div class="header"><h1>GoldCoast Cyber</h1><p>MoMo Scam Victim Report</p></div>
<div class="content">
<p><span class="label">Report ID:</span> {esc(rec['report_id'])} &nbsp;|&nbsp; <span class="label">Date filed:</span> {esc(rec['created'])}</p>
<h2>Incident Details</h2>
<p><span class="label">Incident date:</span> {esc(rec['incident_date'])}</p>
<p><span class="label">Channel:</span> {esc(rec['channel'])}</p>
<p><span class="label">Scammer number (masked):</span> {esc(rec['scammer_number_masked'])}</p>
<p><span class="label">Amount (GHS):</span> {esc(rec['amount_ghs'])}</p>
<p><span class="label">Message:</span><br>{esc(rec['message'])}</p>
<p><span class="label">Scam keywords detected:</span> {esc(hits)}</p>
<h2>Submit this report</h2>
<p><strong>Cyber Security Authority (CSA):</strong><br>
Call/Text: 292<br>
WhatsApp: 0501603111<br>
Email: report@csa.gov.gh</p>
<p>If financial loss occurred, also report to the Ghana Police Cybercrime Unit.</p>
<p><strong>Do not share your PIN, OTP, or passwords with anyone.</strong></p>
</div>
<div class="footer">Prepared by GoldCoast Cyber - Accra, Ghana | WhatsApp +233 249 391 149</div>
</div></body></html>"""

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 gcc-momo-report.py [add|analyze|export-victim <id>]")
        sys.exit(1)
    cmd = sys.argv[1].lower()
    if cmd == "add":
        add_report()
    elif cmd == "analyze":
        analyze()
    elif cmd == "export-victim":
        if len(sys.argv) < 3:
            print("Usage: python3 gcc-momo-report.py export-victim <report_id>")
            sys.exit(1)
        export_victim(sys.argv[2])
    else:
        print("Unknown command. Use: add | analyze | export-victim <id>")

if __name__ == "__main__":
    main()
