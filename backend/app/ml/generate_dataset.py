"""
Generates a labeled dataset of ~200 realistic IT helpdesk tickets.
Run: python -m app.ml.generate_dataset
Outputs: app/ml/data/tickets_dataset.csv with columns: subject, description, category, priority
"""
import csv
import random
from pathlib import Path

random.seed(42)

OUT_PATH = Path(__file__).resolve().parent / "data" / "tickets_dataset.csv"

# Each entry: (category, priority, list of (subject, description) templates)
TEMPLATES = {
    "Password Reset": {
        "templates": [
            ("Locked out of my account", "I typed my password wrong too many times and now I'm locked out of my {system} account. Can someone reset it?"),
            ("Forgot my password", "I forgot my password for {system} and the reset email never arrived. Please help."),
            ("Need password reset", "Can you reset my {system} password? I can't remember it and the self-service portal isn't working."),
            ("Password expired", "My password for {system} expired and I can't log in this morning. Need it reset ASAP."),
            ("Can't log into email", "I can't log into my {system} email account, it says invalid credentials even though I'm sure it's right."),
            ("Reset AD password", "HR asked me to reset my Active Directory password but I'm not sure how, can IT do it for me?"),
            ("Account locked after vacation", "I just got back from vacation and my {system} account is locked. Please unlock and reset password."),
            ("New employee password setup", "I'm a new hire and need my temporary {system} password reset to something I can remember."),
        ],
        "systems": ["Windows", "Outlook", "Okta", "Salesforce", "SAP", "Workday", "company laptop", "VPN portal"],
        "priority_bias": "Medium",
    },
    "VPN": {
        "templates": [
            ("Can't connect to VPN", "Can't connect to VPN from home, it keeps timing out at 90% connection. I need it for work today."),
            ("VPN disconnects randomly", "My VPN connection keeps dropping every 10 minutes while working remotely, very disruptive."),
            ("VPN client won't install", "The VPN client fails to install on my new laptop with a certificate error."),
            ("Remote access not working", "I'm traveling and can't get remote access through the VPN, getting authentication failed."),
            ("VPN slow speeds", "VPN connection is extremely slow today, taking forever to load internal tools."),
            ("Need VPN access setup", "I just switched teams and need VPN access configured for the new network segment."),
            ("VPN certificate expired", "Getting a certificate expired error when connecting to VPN, please renew or reissue."),
            ("Working from home VPN issue", "Can't connect to the office VPN from home network, error code 809."),
        ],
        "systems": [],
        "priority_bias": "High",
    },
    "Hardware": {
        "templates": [
            ("Laptop won't turn on", "My laptop won't turn on at all, tried charging overnight and still nothing happens."),
            ("Monitor not displaying", "My second monitor isn't displaying anything, cables seem fine, tried different ports."),
            ("Keyboard keys not working", "Several keys on my laptop keyboard stopped working, need a replacement or repair."),
            ("Laptop overheating", "My laptop is overheating and shutting down randomly during meetings."),
            ("Need new mouse", "My wireless mouse stopped responding, could I get a replacement from IT?"),
            ("Docking station not working", "My docking station isn't charging my laptop or connecting to external monitors."),
            ("Laptop screen cracked", "I accidentally cracked my laptop screen, need a repair or loaner device."),
            ("Printer not working", "The office printer on the 3rd floor is jammed and won't print anything."),
            ("Battery not holding charge", "My laptop battery drains extremely fast, dies within an hour even when full."),
            ("Requesting new laptop", "My laptop is 5 years old and very slow, requesting a replacement for better performance."),
        ],
        "systems": [],
        "priority_bias": "Medium",
    },
    "Software": {
        "templates": [
            ("App keeps crashing", "{app} keeps crashing every time I try to open a large file, losing my work."),
            ("Software installation needed", "I need {app} installed on my machine for a project starting next week."),
            ("Update causing issues", "After the latest {app} update, it freezes constantly and won't respond."),
            ("License expired", "My {app} license shows expired even though I know it was renewed by the team."),
            ("Cannot open file type", "I can't open .xlsx files anymore, {app} gives an unexpected error."),
            ("Software running slow", "{app} has become extremely slow to load since this week, taking minutes to start."),
            ("Need software upgrade", "Can IT upgrade my version of {app} to the latest release for compatibility?"),
            ("Application error message", "Getting a strange error code every time I launch {app}, screenshot attached."),
        ],
        "systems": ["Excel", "Photoshop", "Slack", "Zoom", "Outlook", "Teams", "Jira", "Adobe Acrobat", "Chrome", "Tableau"],
        "priority_bias": "Low",
    },
    "Access Request": {
        "templates": [
            ("Need admin access", "Need admin access to {system} to complete my current project, manager approved."),
            ("Request folder permissions", "Requesting access to the shared drive folder for the finance team project."),
            ("New system access needed", "I was moved to a new team and need access provisioned to {system}."),
            ("Access request for contractor", "Our new contractor needs read-only access to {system} starting Monday."),
            ("Elevated privileges request", "Requesting elevated privileges on {system} to install approved tools."),
            ("Database access needed", "Need read access to the production database in {system} for reporting."),
            ("Remove access for offboarding", "Please remove {system} access for an employee who left the company last week."),
            ("Access to shared mailbox", "Requesting access to the shared support mailbox for {system} customer emails."),
        ],
        "systems": ["Salesforce", "AWS Console", "GitHub", "SAP", "internal wiki", "Jira", "SharePoint", "Snowflake"],
        "priority_bias": "Low",
    },
    "Network": {
        "templates": [
            ("Internet not working", "The internet connection in our whole office wing has been down for an hour."),
            ("Wifi keeps dropping", "Office wifi keeps disconnecting every few minutes, affecting the whole team."),
            ("Cannot access shared drive", "I can't access the shared network drive, getting a network path not found error."),
            ("Network extremely slow", "The network has been extremely slow all morning across multiple floors."),
            ("No network connection at desk", "My desk has no network connection, ethernet cable seems fine but no lights on the port."),
            ("Server unreachable", "Our team can't reach the internal file server, it seems to be down for everyone."),
            ("DNS resolution failing", "Getting DNS errors trying to reach internal sites, external sites work fine."),
            ("Guest wifi not working", "Guest wifi network isn't working for visitors in the conference room."),
        ],
        "systems": [],
        "priority_bias": "High",
    },
}

# keyword-driven priority escalation words
CRITICAL_WORDS = ["entire office", "whole office", "everyone", "production down", "cannot work at all", "urgent", "asap", "critical", "outage", "down for everyone", "whole team", "all floors", "multiple floors"]
HIGH_WORDS = ["today", "deadline", "important meeting", "traveling", "remote", "losing my work", "keeps crashing", "keeps dropping", "randomly shutting down"]
LOW_WORDS = ["whenever you get a chance", "no rush", "not urgent", "minor", "small issue"]


def pick_priority(base_priority, text):
    text_l = text.lower()
    if any(w in text_l for w in CRITICAL_WORDS):
        return "Critical"
    if any(w in text_l for w in LOW_WORDS):
        return "Low"
    if any(w in text_l for w in HIGH_WORDS):
        # bump one level up from base if possible
        order = ["Low", "Medium", "High", "Critical"]
        idx = order.index(base_priority)
        return order[min(idx + 1, 3)]
    return base_priority


def generate():
    rows = []
    for category, cfg in TEMPLATES.items():
        templates = cfg["templates"]
        systems = cfg["systems"] or ["the system"]
        base_priority = cfg["priority_bias"]
        # generate multiple variations per template using system substitution
        for subject_t, desc_t in templates:
            for system in (systems if systems != ["the system"] else [None]):
                for variant in range(1):
                    subj = subject_t
                    desc = desc_t.format(system=system or "the system", app=system or "the application")
                    priority = pick_priority(base_priority, desc)
                    rows.append((subj, desc, category, priority))

        # Add a few random critical-flavored extra examples per category for balance
        extra_desc_map = {
            "Password Reset": "Entire team is locked out of {system} this morning, everyone needs access urgently.",
            "VPN": "VPN outage is affecting everyone working remotely, production support cannot work at all.",
            "Hardware": "My laptop completely died before an important client deadline today, need urgent replacement.",
            "Software": "Critical outage: {app} crashed for the whole team right before a client demo, urgent.",
            "Access Request": "Urgent: new hire starts today and has zero system access, blocking onboarding entirely.",
            "Network": "Complete network outage across all floors, whole office cannot work at all.",
        }
        if category in extra_desc_map:
            for i in range(3):
                sys_choice = random.choice(systems) if systems != ["the system"] else "the system"
                desc = extra_desc_map[category].format(system=sys_choice, app=sys_choice)
                rows.append((f"Urgent {category} issue", desc, category, "Critical"))

    random.shuffle(rows)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["subject", "description", "category", "priority"])
        for subj, desc, cat, pri in rows:
            writer.writerow([subj, desc, cat, pri])

    print(f"Generated {len(rows)} tickets -> {OUT_PATH}")
    return rows


if __name__ == "__main__":
    generate()
