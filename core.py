"""Partner deal registration: storage, duplicate/conflict detection and attribution rules."""
import re
import sqlite3
from datetime import date, timedelta
from difflib import SequenceMatcher
from pathlib import Path

DB = Path(__file__).parent / "data" / "portal.db"
PROTECTION_DAYS = 90          # a registered deal is protected for the first partner for 90 days
MATCH_THRESHOLD = 0.85        # fuzzy company-name similarity treated as the same account
SUFFIXES = r"\b(inc|ltd|limited|plc|gmbh|ag|sa|corp|corporation|llc|group|co)\b\.?"


def connect(path=DB):
    Path(path).parent.mkdir(exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript("""
    create table if not exists deals (
        id integer primary key, partner text, company text, company_key text, contact_email text,
        est_value_usd integer, stage text, registered_on text, status text, note text);
    create table if not exists crm_accounts (company text, owner text, stage text);
    """)
    return con


def company_key(name):
    s = re.sub(SUFFIXES, "", name.lower())
    return re.sub(r"[^a-z0-9]", "", s)


def similarity(a, b):
    return SequenceMatcher(None, company_key(a), company_key(b)).ratio()


def find_conflicts(con, company, today=None):
    """Existing protected registrations or CRM opportunities for the same (fuzzy-matched) company."""
    today = today or date.today()
    out = []
    for d in con.execute("select * from deals where status in ('approved','pending')"):
        age = (today - date.fromisoformat(d["registered_on"])).days
        if age <= PROTECTION_DAYS and similarity(company, d["company"]) >= MATCH_THRESHOLD:
            out.append({"type": "registered", "partner": d["partner"], "company": d["company"],
                        "days_left": PROTECTION_DAYS - age})
    for a in con.execute("select * from crm_accounts"):
        if similarity(company, a["company"]) >= MATCH_THRESHOLD:
            out.append({"type": "crm", "owner": a["owner"], "company": a["company"], "stage": a["stage"]})
    return out


def register_deal(con, partner, company, contact_email, est_value_usd, today=None):
    """Apply attribution rules and store the deal. Returns (status, message)."""
    today = today or date.today()
    conflicts = find_conflicts(con, company, today)
    other_partner = [c for c in conflicts if c["type"] == "registered" and c["partner"] != partner]
    same_partner = [c for c in conflicts if c["type"] == "registered" and c["partner"] == partner]
    in_crm = [c for c in conflicts if c["type"] == "crm"]
    if same_partner:
        return "duplicate", f"You already registered {same_partner[0]['company']}."
    if other_partner:
        status, note = "rejected", (f"{other_partner[0]['company']} is protected for another partner for "
                                    f"{other_partner[0]['days_left']} more days.")
    elif in_crm:
        status, note = "pending", (f"{in_crm[0]['company']} is already an open opportunity ({in_crm[0]['stage']}, "
                                   f"owner {in_crm[0]['owner']}). Sent to the partner manager to agree co-sell.")
    else:
        status, note = "approved", f"Approved. Protected for you until {today + timedelta(days=PROTECTION_DAYS)}."
    con.execute("insert into deals (partner, company, company_key, contact_email, est_value_usd, stage, registered_on, status, note)"
                " values (?,?,?,?,?,?,?,?,?)",
                (partner, company, company_key(company), contact_email, est_value_usd, "registered", today.isoformat(), status, note))
    con.commit()
    return status, note


def seed(con):
    if con.execute("select count(*) from crm_accounts").fetchone()[0]:
        return
    con.executemany("insert into crm_accounts values (?,?,?)", [
        ("NordFreight AG", "sara@company.example", "Pilot"),
        ("ChemCo plc", "mike@company.example", "Negotiation"),
    ])
    t = date.today()
    for p, c, v, d in [("SAP", "AutoWerk GmbH", 400000, 10), ("Accenture", "TruckLine Corporation", 650000, 30),
                       ("Capgemini", "RetailMax", 250000, 120), ("Deloitte", "GlobalParts Inc.", 300000, 5)]:
        register_deal(con, p, c, f"cio@{company_key(c)}.example", v, t - timedelta(days=d))
