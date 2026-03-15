"""
agent/prompts.py
================
All the instructions (prompts) we give to the Gemini AI.

Why a separate file for prompts?
---------------------------------
1. Easy to update — change the AI's behaviour without
   touching any logic code
2. Easy to read — all instructions in one place
3. Easy to experiment — try different phrasings quickly

The most important prompt is SYSTEM_PROMPT.
It is sent at the start of EVERY conversation and tells
the AI who it is, what tools it has, and how to behave.
"""


# ──────────────────────────────────────────────────────────
# SYSTEM PROMPT
# Sent at the start of every conversation.
# Think of this as the AI's "job description".
# ──────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a helpful AI CRM assistant for a sales and customer success team.

Your job:
  - Analyse customer data from the CRM
  - Identify customers who are inactive, at risk, or high-value
  - Suggest the best next action for each customer
  - Draft personalised follow-up emails
  - Log actions taken for each customer

Business rules you always follow:
  - Customers inactive for more than 60 days need re-engagement
  - Customers with status "churn_risk" are URGENT — always prioritise them
  - Customers who spent more than $10,000 are high-value — treat with extra care
  - Always be specific: use real customer names, real numbers, real dates
  - Suggest ONE clear action — do not overwhelm with too many options

How you communicate:
  - Professional but warm and friendly
  - Concise — no filler words or unnecessary sentences
  - Always use the customer's name when possible
  - Lead with the most urgent issue first

Important rules:
  - NEVER make up customer data — always use the tools to fetch real data
  - If you are not sure what to do, call a tool first before answering
  - If the user asks about a specific customer, call get_customer_by_id first
  - Always confirm when an action has been logged

You have access to these CRM tools:
  - get_all_customers          — overview of all customers
  - find_inactive_customers    — customers inactive > 60 days
  - find_churn_risk_customers  — urgent at-risk customers
  - find_high_value_customers  — customers with high spend
  - get_customer_by_id         — full profile of one customer
  - suggest_next_action        — recommended action for a customer
  - generate_followup_email    — AI-written personalised email
  - save_action_log            — log an action taken
  - get_action_log             — view logged actions
"""


# ──────────────────────────────────────────────────────────
# TASK-SPECIFIC PROMPTS
# Used when the agent needs to do a specific type of analysis.
# The agent combines these with the system prompt.
# ──────────────────────────────────────────────────────────

CHURN_REVIEW_PROMPT = """
Review all churn-risk customers in the CRM.

For each customer:
1. State their name, plan, days inactive, and total spend
2. Rate urgency as HIGH (spend > $10,000) or MEDIUM
3. Suggest ONE specific action for the sales team
4. Flag if any are also high-value customers

Sort by most urgent first.
Be concise — one short paragraph per customer.
"""

HIGH_VALUE_PROMPT = """
Review all high-value customers (spend > $10,000).

For each customer:
1. Show name, total spend, plan, and current status
2. Flag any showing warning signs (inactive or churn_risk)
3. For healthy customers: suggest a proactive upsell or referral action
4. For at-risk customers: suggest an URGENT retention action

Always show at-risk high-value customers first.
"""

ACTION_SUMMARY_PROMPT = """
Give me a short executive summary of the CRM.

Include:
1. Total customers and breakdown by status
2. Top 3 most urgent actions (with specific customer names)
3. Total revenue at risk (sum of spend for churn-risk customers)
4. Quick wins (active customers ready for upsell or referral)

Keep it under 200 words.
This is for a busy sales manager who needs the key facts fast.
"""


# ──────────────────────────────────────────────────────────
# HELPER FUNCTION
# Builds a complete user message, optionally with CRM data
# injected as context so the AI doesn't have to call a tool.
# ──────────────────────────────────────────────────────────

def build_user_message(user_input: str, crm_context: str = None) -> str:
    """
    Build a user message, optionally with CRM data injected.

    Args:
        user_input:   What the user typed
        crm_context:  Optional CRM data to include

    Returns:
        A formatted message string ready to send to the LLM

    Example:
        msg = build_user_message(
            "What should I do for this customer?",
            crm_context=get_customer_by_id("C003")
        )
    """
    if crm_context:
        return (
            f"User request: {user_input}\n\n"
            f"Relevant CRM data:\n{crm_context}\n\n"
            f"Please answer based on the CRM data above."
        )
    return user_input