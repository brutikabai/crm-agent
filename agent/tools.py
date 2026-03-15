"""
agent/tools.py
==============
CRM business logic — all 8 original tools + smart search.

New in this version:
  - search_customers()      — search by name, email, status, plan,
                              industry, last_active_days, total_spend
  - find_customer_by_name() — find by partial name match

Run standalone to test:
    python agent/tools.py
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

# ── Settings ───────────────────────────────────────────────
CSV_PATH         = os.getenv("CSV_PATH", "data/customers.csv")
LOG_FILE         = "data/action_log.json"
INACTIVE_DAYS    = 60
HIGH_VALUE_SPEND = 10000
CHURN_STATUS     = "churn_risk"


# ── Helper: load CSV ───────────────────────────────────────

def load_customers() -> pd.DataFrame:
    """Read customers.csv into a pandas DataFrame."""
    path = Path(CSV_PATH)
    if not path.exists():
        raise FileNotFoundError(
            f"Cannot find customers.csv at: {path}\n"
            "Make sure you are running from inside the crm-agent/ folder."
        )
    df = pd.read_csv(path)
    df["last_active_days"] = pd.to_numeric(df["last_active_days"], errors="coerce")
    df["total_spend"]      = pd.to_numeric(df["total_spend"],      errors="coerce")
    return df


# ── TOOL 1: Get all customers ──────────────────────────────

def get_all_customers() -> str:
    """Return a summary of all customers with totals by status."""
    df = load_customers()
    total    = len(df)
    active   = len(df[df["status"] == "active"])
    inactive = len(df[df["status"] == "inactive"])
    churn    = len(df[df["status"] == CHURN_STATUS])

    summary = (
        f"CRM Overview — {total} total customers\n"
        f"  Active:     {active}\n"
        f"  Inactive:   {inactive}\n"
        f"  Churn risk: {churn}\n\n"
        f"Full customer list:\n"
    )
    for _, row in df.iterrows():
        summary += (
            f"  [{row['customer_id']}] {row['name']}"
            f" | {row['plan'].upper()}"
            f" | ${row['total_spend']:,.0f}"
            f" | {row['last_active_days']} days ago"
            f" | {row['status']}\n"
        )
    return summary


# ── TOOL 2: Find inactive customers ───────────────────────

def find_inactive_customers(threshold_days: int = INACTIVE_DAYS) -> str:
    """Find customers inactive for more than threshold_days days."""
    df       = load_customers()
    inactive = df[df["last_active_days"] > threshold_days].copy()
    inactive = inactive.sort_values("last_active_days", ascending=False)

    if inactive.empty:
        return f"No customers inactive for more than {threshold_days} days!"

    result = f"Inactive customers (>{threshold_days} days): {len(inactive)} found\n\n"
    for _, row in inactive.iterrows():
        result += (
            f"  [{row['customer_id']}] {row['name']} ({row['email']})\n"
            f"     Last active : {row['last_active_days']} days ago\n"
            f"     Plan        : {row['plan']}\n"
            f"     Spend       : ${row['total_spend']:,.0f}\n"
            f"     Industry    : {row.get('industry', 'N/A')}\n"
            f"     Notes       : {row.get('notes', 'None')}\n\n"
        )
    return result.strip()


# ── TOOL 3: Find churn-risk customers ─────────────────────

def find_churn_risk_customers() -> str:
    """Find all customers flagged as churn risk."""
    df    = load_customers()
    churn = df[df["status"] == CHURN_STATUS].copy()
    churn = churn.sort_values("total_spend", ascending=False)

    if churn.empty:
        return "No customers currently flagged as churn risk."

    result = f"CHURN RISK — {len(churn)} customers need urgent attention\n\n"
    for _, row in churn.iterrows():
        urgency = "HIGH" if row["total_spend"] > HIGH_VALUE_SPEND else "MEDIUM"
        result += (
            f"  [{urgency}] [{row['customer_id']}] {row['name']} ({row['email']})\n"
            f"     Inactive for: {row['last_active_days']} days\n"
            f"     Plan        : {row['plan']}\n"
            f"     Spend       : ${row['total_spend']:,.0f}\n"
            f"     Industry    : {row.get('industry', 'N/A')}\n"
            f"     Notes       : {row.get('notes', 'None')}\n\n"
        )
    return result.strip()


# ── TOOL 4: Find high-value customers ─────────────────────

def find_high_value_customers(min_spend: int = HIGH_VALUE_SPEND) -> str:
    """Find customers with total_spend above min_spend."""
    df         = load_customers()
    high_value = df[df["total_spend"] > min_spend].copy()
    high_value = high_value.sort_values("total_spend", ascending=False)

    if high_value.empty:
        return f"No customers with spend above ${min_spend:,}."

    total_rev = high_value["total_spend"].sum()
    result = (
        f"High-value customers (>${min_spend:,}): {len(high_value)} found\n"
        f"Combined revenue: ${total_rev:,.0f}\n\n"
    )
    for _, row in high_value.iterrows():
        icon = "OK" if row["status"] == "active" else "AT RISK"
        result += (
            f"  [{icon}] [{row['customer_id']}] {row['name']} ({row['email']})\n"
            f"     Spend   : ${row['total_spend']:,.0f}\n"
            f"     Plan    : {row['plan']}\n"
            f"     Status  : {row['status']}\n"
            f"     Inactive: {row['last_active_days']} days\n"
            f"     Notes   : {row.get('notes', 'None')}\n\n"
        )
    return result.strip()


# ── TOOL 5: Get customer by ID ────────────────────────────

def get_customer_by_id(customer_id: str) -> str:
    """Return full profile for a specific customer by their ID."""
    df    = load_customers()
    match = df[df["customer_id"].str.upper() == customer_id.upper()]

    if match.empty:
        return f"No customer found with ID: {customer_id}"

    row = match.iloc[0]

    if row["status"] == "active" and row["last_active_days"] <= 30:
        health = "Excellent"
    elif row["last_active_days"] <= INACTIVE_DAYS:
        health = "Good"
    elif row["status"] == CHURN_STATUS:
        health = "At Risk"
    else:
        health = "Needs Attention"

    return (
        f"Customer Profile\n"
        f"{'─' * 35}\n"
        f"  ID       : {row['customer_id']}\n"
        f"  Name     : {row['name']}\n"
        f"  Email    : {row['email']}\n"
        f"  Plan     : {row['plan'].upper()}\n"
        f"  Status   : {row['status']}\n"
        f"  Health   : {health}\n"
        f"  Inactive : {row['last_active_days']} days\n"
        f"  Spend    : ${row['total_spend']:,.0f}\n"
        f"  Industry : {row.get('industry', 'N/A')}\n"
        f"  Notes    : {row.get('notes', 'None')}\n"
    )


# ── TOOL 6: Find customer by name ─────────────────────────

def find_customer_by_name(name: str) -> str:
    """
    Search for a customer by partial name (case-insensitive).

    Examples:
        find_customer_by_name("alice")       → finds Alice Johnson
        find_customer_by_name("martinez")    → finds Bob Martinez + Leo Martinez
    """
    df      = load_customers()
    matches = df[df["name"].str.lower().str.contains(name.lower())]

    if matches.empty:
        return (
            f"No customer found with name containing '{name}'.\n"
            f"All names: {', '.join(df['name'].tolist())}"
        )

    if len(matches) == 1:
        return get_customer_by_id(matches.iloc[0]["customer_id"])

    result = f"Found {len(matches)} customers matching '{name}':\n\n"
    for _, row in matches.iterrows():
        result += (
            f"  [{row['customer_id']}] {row['name']}"
            f" | {row['plan'].upper()}"
            f" | {row['status']}"
            f" | ${row['total_spend']:,.0f}\n"
        )
    result += "\nUse get_customer_by_id with the specific ID for full details."
    return result


# ── TOOL 7: Smart search ──────────────────────────────────

def search_customers(
    name:             Optional[str] = None,
    email:            Optional[str] = None,
    status:           Optional[str] = None,
    plan:             Optional[str] = None,
    industry:         Optional[str] = None,
    min_spend:        Optional[int] = None,
    max_spend:        Optional[int] = None,
    min_active_days:  Optional[int] = None,
    max_active_days:  Optional[int] = None,
) -> str:
    """
    Search customers by any combination of fields.

    Supported filters:
        name            — partial name match (e.g. "alice")
        email           — partial email match (e.g. "techcorp")
        status          — exact: "active", "inactive", "churn_risk"
        plan            — exact: "basic", "pro", "enterprise"
        industry        — partial match (e.g. "tech", "health")
        min_spend       — minimum total spend in dollars
        max_spend       — maximum total spend in dollars
        min_active_days — minimum days since last active
        max_active_days — maximum days since last active

    Examples:
        search_customers(status="churn_risk", plan="pro")
        search_customers(industry="technology", min_spend=10000)
        search_customers(max_active_days=30)   → recently active
        search_customers(min_active_days=60)   → inactive customers
    """
    df = load_customers()

    # Apply each filter if provided
    if name:
        df = df[df["name"].str.lower().str.contains(name.lower())]

    if email:
        df = df[df["email"].str.lower().str.contains(email.lower())]

    if status:
        df = df[df["status"].str.lower() == status.lower()]

    if plan:
        df = df[df["plan"].str.lower() == plan.lower()]

    if industry:
        df = df[df["industry"].str.lower().str.contains(industry.lower())]

    if min_spend is not None:
        df = df[df["total_spend"] >= min_spend]

    if max_spend is not None:
        df = df[df["total_spend"] <= max_spend]

    if min_active_days is not None:
        df = df[df["last_active_days"] >= min_active_days]

    if max_active_days is not None:
        df = df[df["last_active_days"] <= max_active_days]

    if df.empty:
        # Build a helpful message about what was searched
        filters = []
        if name:            filters.append(f"name contains '{name}'")
        if email:           filters.append(f"email contains '{email}'")
        if status:          filters.append(f"status = '{status}'")
        if plan:            filters.append(f"plan = '{plan}'")
        if industry:        filters.append(f"industry contains '{industry}'")
        if min_spend:       filters.append(f"spend >= ${min_spend:,}")
        if max_spend:       filters.append(f"spend <= ${max_spend:,}")
        if min_active_days: filters.append(f"inactive >= {min_active_days} days")
        if max_active_days: filters.append(f"inactive <= {max_active_days} days")
        return f"No customers found matching: {', '.join(filters)}"

    # Sort by total_spend descending so highest value appears first
    df = df.sort_values("total_spend", ascending=False)

    # Build summary header
    filters_used = []
    if name:            filters_used.append(f"name~'{name}'")
    if email:           filters_used.append(f"email~'{email}'")
    if status:          filters_used.append(f"status='{status}'")
    if plan:            filters_used.append(f"plan='{plan}'")
    if industry:        filters_used.append(f"industry~'{industry}'")
    if min_spend:       filters_used.append(f"spend>=${min_spend:,}")
    if max_spend:       filters_used.append(f"spend<=${max_spend:,}")
    if min_active_days: filters_used.append(f"inactive>={min_active_days}d")
    if max_active_days: filters_used.append(f"inactive<={max_active_days}d")

    result = (
        f"Search results ({', '.join(filters_used)}): "
        f"{len(df)} customer(s) found\n\n"
    )

    for _, row in df.iterrows():
        result += (
            f"  [{row['customer_id']}] {row['name']}\n"
            f"     Email    : {row['email']}\n"
            f"     Plan     : {row['plan'].upper()}\n"
            f"     Status   : {row['status']}\n"
            f"     Industry : {row.get('industry', 'N/A')}\n"
            f"     Inactive : {row['last_active_days']} days\n"
            f"     Spend    : ${row['total_spend']:,.0f}\n"
            f"     Notes    : {row.get('notes', 'None')}\n\n"
        )
    return result.strip()


# ── TOOL 8: Suggest next action ───────────────────────────

def suggest_next_action(customer_id: str) -> str:
    """Suggest the best next action for a specific customer."""
    df    = load_customers()
    match = df[df["customer_id"].str.upper() == customer_id.upper()]

    if match.empty:
        return f"No customer found with ID: {customer_id}"

    row    = match.iloc[0]
    name   = row["name"]
    days   = row["last_active_days"]
    status = row["status"]
    spend  = row["total_spend"]
    plan   = row["plan"]

    actions = []

    if status == CHURN_STATUS:
        actions.append(f"URGENT: Schedule a win-back call with {name} immediately.")
        if spend > HIGH_VALUE_SPEND:
            actions.append("High-value account — offer a custom retention discount.")
        else:
            actions.append("Send a personalised re-engagement email.")
    elif days > INACTIVE_DAYS:
        actions.append(f"{name} has been inactive for {days} days.")
        actions.append("Send a friendly 'we miss you' email with product updates.")
    elif plan == "basic" and spend > 5000:
        actions.append(f"Upsell: {name} is on Basic but spent ${spend:,.0f}.")
        actions.append("Suggest upgrading to Pro or Enterprise.")
    elif status == "active" and days <= 14:
        actions.append(f"{name} is highly active — great time to ask for a referral.")
    else:
        actions.append(f"Schedule a routine check-in call with {name}.")
        actions.append("Share relevant product updates or new features.")

    return (
        f"Suggested actions for {name} ({customer_id}):\n"
        + "\n".join(f"  {i+1}. {a}" for i, a in enumerate(actions))
    )


# ── TOOL 9: Generate follow-up email ──────────────────────

def generate_followup_email(customer_id: str, context: Optional[str] = None) -> str:
    """Use Gemini to write a personalised follow-up email for a customer."""
    df    = load_customers()
    match = df[df["customer_id"].str.upper() == customer_id.upper()]

    if match.empty:
        return f"No customer found with ID: {customer_id}"

    row = match.iloc[0]

    prompt = f"""You are a friendly, professional CRM assistant writing a follow-up email.

Customer details:
- Name: {row['name']}
- Industry: {row.get('industry', 'N/A')}
- Plan: {row['plan']}
- Status: {row['status']}
- Days since last active: {row['last_active_days']}
- Total spend: ${row['total_spend']:,.0f}
- Sales notes: {row.get('notes', 'None')}
{f'- Extra context: {context}' if context else ''}

Write a short, warm, professional follow-up email from "The CRM Team".
Rules:
- Subject must be specific (NOT generic like "Following up")
- Body under 120 words
- Mention their industry naturally
- ONE clear call-to-action
- No placeholder text like [Your Name]

Format:
Subject: ...
Body:
...
"""
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        llm = ChatGoogleGenerativeAI(
            model=os.getenv("LLM_MODEL", "gemini-2.5-flash-lite"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.7,
        )
        return llm.invoke(prompt).content
    except Exception as e:
        return f"Error generating email: {str(e)}"


# ── TOOL 10: Save action log ──────────────────────────────

def save_action_log(customer_id: str, action: str, notes: str = "") -> str:
    """Save a note or action taken for a customer to the log file."""
    log_path = Path(LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    log = []
    if log_path.exists():
        with open(log_path, "r") as f:
            log = json.load(f)

    entry = {
        "timestamp"   : datetime.now().isoformat(),
        "customer_id" : customer_id.upper(),
        "action"      : action,
        "notes"       : notes,
    }
    log.append(entry)

    with open(log_path, "w") as f:
        json.dump(log, f, indent=2)

    return f"Logged for {customer_id}: '{action}' at {entry['timestamp'][:19]}"


def get_action_log(customer_id: Optional[str] = None) -> str:
    """Read the action log, optionally filtered by customer_id."""
    log_path = Path(LOG_FILE)

    if not log_path.exists():
        return "No actions logged yet."

    with open(log_path, "r") as f:
        log = json.load(f)

    if customer_id:
        log = [e for e in log if e["customer_id"] == customer_id.upper()]

    if not log:
        return f"No logged actions for {customer_id}." if customer_id else "No actions logged yet."

    result = f"Action Log ({len(log)} entries):\n\n"
    for entry in reversed(log):
        result += f"  [{entry['timestamp'][:19]}] {entry['customer_id']}\n"
        result += f"     Action : {entry['action']}\n"
        if entry.get("notes"):
            result += f"     Notes  : {entry['notes']}\n"
        result += "\n"
    return result.strip()

# ─────────────────────────────────────────────────────────
# TOOL: Send email via Gmail
# Paste this into agent/tools.py
# Place it BEFORE the if __name__ == "__main__": block
# ─────────────────────────────────────────────────────────

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def send_email(to_email: str, subject: str, body: str) -> str:
    """
    Send an actual email via Gmail SMTP.

    How it works:
      1. Reads your Gmail address and App Password from .env
      2. Builds the email with subject + body
      3. Connects to Gmail's SMTP server securely (SSL port 465)
      4. Logs the action to action_log.json automatically

    Requires in .env:
      GMAIL_ADDRESS=your.email@gmail.com
      GMAIL_APP_PASSWORD=your16charpassword

    Args:
        to_email: Recipient email address
        subject:  Email subject line
        body:     Email body text

    Returns:
        Success or error message as a string
    """
    gmail_address  = os.getenv("GMAIL_ADDRESS")
    gmail_password = os.getenv("GMAIL_APP_PASSWORD")

    # Check credentials are configured
    if not gmail_address:
        return (
            "Error: GMAIL_ADDRESS not set in .env\n"
            "Add: GMAIL_ADDRESS=your.email@gmail.com"
        )
    if not gmail_password:
        return (
            "Error: GMAIL_APP_PASSWORD not set in .env\n"
            "Add: GMAIL_APP_PASSWORD=your16charpassword"
        )

    try:
        # Build the email message
        msg = MIMEMultipart()
        msg["From"]    = gmail_address
        msg["To"]      = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        # Connect to Gmail SMTP and send
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(gmail_address, gmail_password)
            server.sendmail(gmail_address, to_email, msg.as_string())

        # Auto-log the action
        save_action_log(
            customer_id="EMAIL",
            action=f"Email sent to {to_email}",
            notes=f"Subject: {subject}",
        )

        return (
            f"Email sent successfully!\n"
            f"  To:      {to_email}\n"
            f"  Subject: {subject}\n"
            f"  Action logged automatically."
        )

    except smtplib.SMTPAuthenticationError:
        return (
            "Authentication failed. Check your GMAIL_APP_PASSWORD.\n"
            "Make sure you are using an App Password, not your regular Gmail password.\n"
            "Generate one at: myaccount.google.com/security -> App Passwords"
        )
    except smtplib.SMTPException as e:
        return f"SMTP error sending email: {str(e)}"
    except Exception as e:
        return f"Unexpected error: {str(e)}"
    

    # ─────────────────────────────────────────────────────────
# NEW TOOLS — paste these into agent/tools.py
# Place them BEFORE the if __name__ == "__main__": block
# ─────────────────────────────────────────────────────────


# ── NEW TOOL 1: CRM Executive Summary ─────────────────────

def get_crm_summary_report() -> str:
    """
    Generate a full CRM executive summary in one call.

    Combines:
      - Total customer count and status breakdown
      - Revenue at risk (churn customers' total spend)
      - Top 3 most urgent accounts
      - Quick wins (active customers ready for upsell/referral)

    The agent calls this when the user asks for a
    daily briefing or executive summary.
    """
    df = load_customers()

    total      = len(df)
    active     = len(df[df["status"] == "active"])
    inactive   = len(df[df["status"] == "inactive"])
    churn      = df[df["status"] == CHURN_STATUS]
    high_value = df[df["total_spend"] > HIGH_VALUE_SPEND]
    at_risk_rev = churn["total_spend"].sum()

    report = (
        f"CRM Executive Summary\n"
        f"{'='*40}\n"
        f"Total customers : {total}\n"
        f"Active          : {active}\n"
        f"Inactive        : {inactive}\n"
        f"Churn risk      : {len(churn)}\n"
        f"High-value      : {len(high_value)}\n"
        f"Revenue at risk : ${at_risk_rev:,.0f}\n\n"
    )

    # Top 3 churn risk by spend (most valuable at-risk first)
    report += "Top urgent accounts:\n"
    top_churn = churn.sort_values("total_spend", ascending=False).head(3)
    for i, (_, row) in enumerate(top_churn.iterrows(), 1):
        report += (
            f"  {i}. {row['name']} ({row['customer_id']})"
            f" — {row['last_active_days']} days inactive"
            f", ${row['total_spend']:,.0f} spend\n"
        )

    # Quick wins — active customers ready for upsell or referral
    report += "\nQuick wins:\n"
    quick_wins = df[
        (df["status"] == "active") &
        (df["last_active_days"] <= 14)
    ].head(3)

    if quick_wins.empty:
        report += "  No quick wins right now.\n"
    else:
        for _, row in quick_wins.iterrows():
            report += (
                f"  - {row['name']} ({row['customer_id']})"
                f" — active {row['last_active_days']} days ago"
                f", ${row['total_spend']:,.0f} spend\n"
            )

    return report.strip()


# ── NEW TOOL 2: Update Customer Status ────────────────────

def update_customer_status(customer_id: str, new_status: str) -> str:
    """
    Update a customer's status in the CRM database.

    This writes directly to customers.csv so the change
    is permanent and reflected in all future queries.

    Valid statuses: active, inactive, churn_risk

    Args:
        customer_id: The customer ID (e.g. C003)
        new_status:  New status — active / inactive / churn_risk

    Returns:
        Confirmation message with old and new status.
    """
    valid_statuses = ["active", "inactive", "churn_risk"]

    if new_status not in valid_statuses:
        return (
            f"Invalid status: '{new_status}'\n"
            f"Must be one of: {', '.join(valid_statuses)}"
        )

    df   = load_customers()
    mask = df["customer_id"].str.upper() == customer_id.upper()

    if not mask.any():
        return f"No customer found with ID: {customer_id}"

    name       = df.loc[mask, "name"].values[0]
    old_status = df.loc[mask, "status"].values[0]

    if old_status == new_status:
        return f"{name} is already marked as {new_status}. No change made."

    # Update the status
    df.loc[mask, "status"] = new_status

    # Save back to CSV
    df.to_csv(CSV_PATH, index=False)

    # Auto-log the change
    save_action_log(
        customer_id,
        f"Status updated: {old_status} → {new_status}",
        notes="Updated via CRM agent",
    )

    return (
        f"Status updated for {name} ({customer_id})\n"
        f"  Before : {old_status}\n"
        f"  After  : {new_status}\n"
        f"  Saved to customers.csv and logged automatically."
    )


# ── NEW TOOL 3: Add Customer Note ─────────────────────────

def add_customer_note(customer_id: str, note: str) -> str:
    """
    Add or update the notes field for a specific customer.

    Sales reps can update notes via the agent without
    touching the CSV file directly. The change is saved
    permanently to customers.csv.

    Args:
        customer_id: The customer ID (e.g. C003)
        note:        The note text to save

    Returns:
        Confirmation message.
    """
    df   = load_customers()
    mask = df["customer_id"].str.upper() == customer_id.upper()

    if not mask.any():
        return f"No customer found with ID: {customer_id}"

    name     = df.loc[mask, "name"].values[0]
    old_note = df.loc[mask, "notes"].values[0]

    # Update the note
    df.loc[mask, "notes"] = note

    # Save back to CSV
    df.to_csv(CSV_PATH, index=False)

    # Auto-log
    save_action_log(
        customer_id,
        "Note updated",
        notes=note,
    )

    return (
        f"Note updated for {name} ({customer_id})\n"
        f"  Previous : {old_note}\n"
        f"  New note : {note}\n"
        f"  Saved to customers.csv."
    )


# ── NEW TOOL 4: Industry Report ───────────────────────────

def get_industry_report() -> str:
    """
    Generate a breakdown of customers and revenue by industry.

    For each industry shows:
      - Number of customers
      - Total revenue
      - Average spend per customer
      - Number of churn-risk accounts

    Useful for understanding which industries are
    performing well and which need attention.
    """
    df = load_customers()

    report = "Industry Breakdown\n" + "=" * 40 + "\n\n"

    # Group by industry, sort by total revenue descending
    grouped = df.groupby("industry")
    industry_revenue = df.groupby("industry")["total_spend"].sum()
    sorted_industries = industry_revenue.sort_values(ascending=False).index

    for industry in sorted_industries:
        group       = grouped.get_group(industry)
        churn_count = len(group[group["status"] == CHURN_STATUS])
        active_count = len(group[group["status"] == "active"])
        avg_spend   = group["total_spend"].mean()
        total_rev   = group["total_spend"].sum()

        # Add a warning if churn risk is high in this industry
        warning = " ⚠ HIGH CHURN" if churn_count > 0 else ""

        report += (
            f"{industry}{warning}\n"
            f"  Customers  : {len(group)} "
            f"({active_count} active, {churn_count} churn risk)\n"
            f"  Revenue    : ${total_rev:,.0f}\n"
            f"  Avg spend  : ${avg_spend:,.0f}\n\n"
        )

    return report.strip()


def run_sql_query(query: str) -> str:
    """
    Run a read-only SQL SELECT query on the CRM database.
    Only SELECT queries are allowed for safety.
    """
    import sqlite3

    db_path = os.getenv("SQLITE_PATH", "data/crm.db")

    if not query.strip().upper().startswith("SELECT"):
        return "Only SELECT queries are allowed for safety."

    if not Path(db_path).exists():
        return f"Database not found at {db_path}. Run the SQLite setup command first."

    try:
        conn = sqlite3.connect(db_path)
        df   = pd.read_sql_query(query, conn)
        conn.close()

        if df.empty:
            return "Query returned no results."

        return f"Query returned {len(df)} rows:\n\n" + df.to_string(index=False)

    except Exception as e:
        return f"SQL error: {str(e)}"


# ── Quick test ─────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 55)
    print("  TOOLS.PY — Testing smart search")
    print("=" * 55)

    print("\n[1] Search by name 'alice':")
    print(find_customer_by_name("alice"))

    print("\n[2] Search by status=churn_risk and plan=pro:")
    print(search_customers(status="churn_risk", plan="pro"))

    print("\n[3] Search by industry='technology':")
    print(search_customers(industry="technology"))

    print("\n[4] Search high spenders (>$30,000):")
    print(search_customers(min_spend=30000))

    print("\n[5] Search recently active (<=14 days):")
    print(search_customers(max_active_days=14))

    print("\n[6] Search inactive enterprise customers:")
    print(search_customers(plan="enterprise", min_active_days=50))

    print("\n[7] Search by email domain:")
    print(search_customers(email="techcorp"))