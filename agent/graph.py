"""
agent/graph.py
==============
LangGraph agent — with Gmail send_email tool added.

Tools registered (12 total):
    get_all_customers, find_inactive_customers,
    find_churn_risk_customers, find_high_value_customers,
    get_customer_by_id, find_customer_by_name,
    search_customers, suggest_next_action,
    generate_followup_email, send_email,
    save_action_log, get_action_log
"""

import os
from typing import Literal

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode

from agent.state import CRMState
from agent.prompts import SYSTEM_PROMPT
import agent.tools as crm

load_dotenv()


# ── Tool wrappers ──────────────────────────────────────────

@tool
def get_all_customers() -> str:
    """Get a complete overview of all customers including status breakdown."""
    return crm.get_all_customers()


@tool
def find_inactive_customers(threshold_days: int = 60) -> str:
    """Find customers who have not been active for more than threshold_days days."""
    return crm.find_inactive_customers(threshold_days)


@tool
def find_churn_risk_customers() -> str:
    """Find all customers flagged as churn risk — urgent accounts that may cancel."""
    return crm.find_churn_risk_customers()


@tool
def find_high_value_customers(min_spend: int = 10000) -> str:
    """Find high-value customers with total spend above min_spend dollars."""
    return crm.find_high_value_customers(min_spend)


@tool
def get_customer_by_id(customer_id: str) -> str:
    """Get the complete profile for a customer using their ID like C001 or C003."""
    return crm.get_customer_by_id(customer_id)


@tool
def find_customer_by_name(name: str) -> str:
    """
    Find a customer by their name (partial, case-insensitive).
    Use this whenever the user mentions a customer's name instead of their ID.
    Examples: 'Alice', 'Bob Martinez', 'carol'
    """
    return crm.find_customer_by_name(name)


@tool
def search_customers(
    name:            str = None,
    email:           str = None,
    status:          str = None,
    plan:            str = None,
    industry:        str = None,
    min_spend:       int = None,
    max_spend:       int = None,
    min_active_days: int = None,
    max_active_days: int = None,
) -> str:
    """
    Search customers by any combination of fields.

    Use this tool for questions like:
      - 'Show me all pro plan customers'            -> search_customers(plan='pro')
      - 'Who is in the healthcare industry?'        -> search_customers(industry='healthcare')
      - 'Customers with spend over $50,000'         -> search_customers(min_spend=50000)
      - 'Active customers in last 30 days'          -> search_customers(max_active_days=30)
      - 'Churn risk enterprise customers'           -> search_customers(status='churn_risk', plan='enterprise')
      - 'Find alice@techcorp.com'                   -> search_customers(email='techcorp')
      - 'Customers inactive for more than 90 days'  -> search_customers(min_active_days=90)
      - 'Basic plan customers spending over $3000'  -> search_customers(plan='basic', min_spend=3000)

    Parameters:
        name            - partial name match
        email           - partial email match
        status          - 'active', 'inactive', or 'churn_risk'
        plan            - 'basic', 'pro', or 'enterprise'
        industry        - partial industry match (e.g. 'tech', 'health')
        min_spend       - minimum total spend in dollars
        max_spend       - maximum total spend in dollars
        min_active_days - minimum days inactive (higher = more inactive)
        max_active_days - maximum days inactive (lower = more recently active)
    """
    return crm.search_customers(
        name=name, email=email, status=status, plan=plan,
        industry=industry, min_spend=min_spend, max_spend=max_spend,
        min_active_days=min_active_days, max_active_days=max_active_days,
    )


@tool
def suggest_next_action(customer_id: str) -> str:
    """Suggest the best next action for a customer based on their status and activity."""
    return crm.suggest_next_action(customer_id)


@tool
def generate_followup_email(customer_id: str, context: str = None) -> str:
    """Generate a personalised follow-up email for a customer."""
    return crm.generate_followup_email(customer_id, context)


@tool
def send_email(to_email: str, subject: str, body: str) -> str:
    """
    Send an actual email via Gmail to a customer.
    Use this after generating an email draft when the user
    confirms they want to send it.
    Always confirm with the user before sending.

    Args:
        to_email: The recipient's email address
        subject:  The email subject line
        body:     The full email body text
    """
    return crm.send_email(to_email, subject, body)


@tool
def save_action_log(customer_id: str, action: str, notes: str = "") -> str:
    """Save a note or action taken for a customer to the CRM log."""
    return crm.save_action_log(customer_id, action, notes)


@tool
def get_action_log(customer_id: str = None) -> str:
    """Retrieve the action log, optionally filtered by customer_id."""
    return crm.get_action_log(customer_id)


@tool
def get_crm_summary_report() -> str:
    """Generate a full CRM executive summary — customer counts,
    revenue at risk, top urgent accounts, and quick wins."""
    return crm.get_crm_summary_report()


@tool
def update_customer_status(customer_id: str, new_status: str) -> str:
    """Update a customer's status in the CRM. Valid statuses:
    active, inactive, churn_risk. Saves permanently to the database."""
    return crm.update_customer_status(customer_id, new_status)


@tool
def add_customer_note(customer_id: str, note: str) -> str:
    """Add or update the notes field for a specific customer.
    Saves permanently to the database."""
    return crm.add_customer_note(customer_id, note)


@tool
def get_industry_report() -> str:
    """Generate a breakdown of customers and revenue by industry,
    including churn risk count per industry."""
    return crm.get_industry_report()


@tool
def run_sql_query(query: str) -> str:
    """
    Run a read-only SQL SELECT query directly on the CRM database.
    Use this for complex analytical queries the standard tools
    cannot answer. Only SELECT statements are allowed.

    Examples:
      SELECT name, total_spend FROM customers
      WHERE status = 'churn_risk'
      ORDER BY total_spend DESC

      SELECT industry, COUNT(*) as customers,
      SUM(total_spend) as total_revenue
      FROM customers GROUP BY industry
    """
    return crm.run_sql_query(query)


# All 12 tools in one list
ALL_TOOLS = [
    get_all_customers,
    find_inactive_customers,
    find_churn_risk_customers,
    find_high_value_customers,
    get_customer_by_id,
    find_customer_by_name,
    search_customers,
    suggest_next_action,
    generate_followup_email,
    send_email,
    save_action_log,
    get_action_log,
    get_crm_summary_report,      # ← new
    update_customer_status,       # ← new
    add_customer_note,            # ← new
    get_industry_report,  
    run_sql_query,                # ← new

]


# ── LLM setup ──────────────────────────────────────────────

def get_llm():
    """Create Gemini LLM with all CRM tools bound."""
    from langchain_google_genai import ChatGoogleGenerativeAI
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("LLM_MODEL", "gemini-2.5-flash-lite"),
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0.3,
    )
    return llm.bind_tools(ALL_TOOLS)


# ── Graph nodes ────────────────────────────────────────────

def agent_node(state: CRMState) -> CRMState:
    """Main thinking node — Gemini decides what to do next."""
    llm      = get_llm()
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    response = llm.invoke(messages)
    return {"messages": [response]}


def should_continue(state: CRMState) -> Literal["tools", "end"]:
    """Route: tool needed → loop. Done → end."""
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "end"


# ── Build graph ────────────────────────────────────────────

def build_crm_graph():
    """Assemble and compile the LangGraph agent."""
    tool_node = ToolNode(ALL_TOOLS)
    builder   = StateGraph(CRMState)

    builder.add_node("agent", agent_node)
    builder.add_node("tools", tool_node)

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent", should_continue,
        {"tools": "tools", "end": END}
    )
    builder.add_edge("tools", "agent")

    return builder.compile()


# ── Extract final response ─────────────────────────────────

def extract_final_response(messages: list) -> str:
    """
    Scan messages from the end and return the last non-empty
    AI text response.

    Gemini with tool_use sometimes stores the final answer
    in an earlier message, and the very last message in the
    list is an empty AIMessage with no content.
    This walks backwards and finds the first non-empty text.
    """
    for msg in reversed(messages):
        if isinstance(msg, AIMessage):
            content = msg.content

            # String format
            if isinstance(content, str) and content.strip():
                return content.strip()

            # List format (some Gemini versions return this)
            if isinstance(content, list):
                text_parts = []
                for block in content:
                    if isinstance(block, str) and block.strip():
                        text_parts.append(block.strip())
                    elif isinstance(block, dict):
                        if block.get("type") == "text" and block.get("text", "").strip():
                            text_parts.append(block["text"].strip())
                if text_parts:
                    return "\n".join(text_parts)

    return "I retrieved the data but had trouble formatting a response. Please try again."


# ── chat() — main entry point ──────────────────────────────

def chat(user_message: str, conversation_history: list = None) -> str:
    """
    Send a message to the CRM agent and get a response.

    Args:
        user_message:          What the user typed
        conversation_history:  Previous messages for multi-turn memory

    Returns:
        Agent's final response as a non-empty string
    """
    graph    = build_crm_graph()
    history  = conversation_history or []
    messages = history + [HumanMessage(content=user_message)]
    result   = graph.invoke({"messages": messages})
    return extract_final_response(result["messages"])


# ── Quick test ─────────────────────────────────────────────

if __name__ == "__main__":
    print("Testing agent...\n")
    tests = [
        "Tell me about Alice Johnson",
        "Who are my churn risk customers?",
        "Show me all pro plan customers",
    ]
    for q in tests:
        print(f"Q: {q}")
        r = chat(q)
        print(f"A: {r}")
        print("-" * 50)