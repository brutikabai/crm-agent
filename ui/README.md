# AI CRM Agent

An intelligent CRM assistant powered by **LangGraph · LangChain · Gemini AI · MCP · Streamlit**

Ask questions about your customers. The agent reads your data, detects churn risk, suggests next actions, sends personalized emails, and exposes a full MCP server with tools, resources, and prompts.

---

## Overview

Traditional CRMs require navigating dashboards, applying filters, and interpreting tables manually. This project replaces all of that with a conversational AI agent.

You type a question. The agent thinks, queries your customer database, and responds with a clear answer and recommended actions.

```
You:   Who are my churn risk customers?

Agent: Found 4 customers at churn risk:

       [HIGH]   Eve Singh · Education · $8,000 · 120 days inactive
                Action: Schedule a win-back call immediately.

       [HIGH]   Leo Martinez · Technology · $6,000 · 150 days inactive
                Action: Funding ran out — offer a flexible payment plan.

       [MEDIUM] Henry Davis · Automotive · $3,000 · 200 days inactive
                Action: Contract expires in 30 days. Send renewal offer.

       [MEDIUM] Carol White · Healthcare · $2,500 · 90 days inactive
                Action: Complained about pricing. Offer a custom discount.
```

```
You:   Generate and send a follow-up email to Carol White

Agent: Generated and sent email to carol@healthinc.com
       Subject: A note for your healthcare team, Carol
       Action logged automatically.
```

```
You:   Show me revenue by industry

Agent: [runs SQL query]
       Technology   — 4 customers — $156,000
       Finance      — 1 customer  — $78,000
       Consulting   — 1 customer  — $32,000
       ...
```

---

## Features

| Feature | Description |
|---------|-------------|
| Customer overview | Full summary of all customers with status breakdown |
| Churn detection | Finds all churn-risk accounts sorted by revenue at risk |
| Inactive detection | Flags customers past the inactivity threshold (60 days default) |
| High-value identification | Surfaces big accounts and warns if any are at risk |
| Smart search | Search by name, email, plan, status, industry, spend, or activity |
| Next best action | Rule-based recommendations tailored to each customer |
| Email generation | Gemini reads customer data and writes a personalized email |
| Email sending | Sends emails directly via Gmail integration |
| Action logging | Saves notes and actions to a persistent log per customer |
| Status updates | Update a customer's status directly from chat |
| Customer notes | Add or update notes for any customer from chat |
| Industry report | Revenue and churn breakdown grouped by industry |
| Executive summary | Full CRM briefing in one command |
| SQL queries | Run raw SQL SELECT queries on the CRM database |
| Chat history | All conversations auto-saved and resumable |
| MCP server | Full MCP implementation — tools, resources, and prompts |

---

## Tech Stack

| Technology | Version | Role |
|-----------|---------|------|
| Python | 3.10+ | Core language |
| LangChain | 0.3+ | Connects Python to Gemini — handles prompts, tools, responses |
| LangGraph | 0.2+ | Builds the agent loop — think → call tool → think → answer |
| Google Gemini | 2.5 flash lite | Large language model — reasoning and generation |
| MCP | 1.0+ | Model Context Protocol — full server with tools, resources, prompts |
| Pandas | 2.0+ | Reads and filters customer data |
| SQLite | built-in | Production database — upgraded from CSV |
| Streamlit | 1.38+ | Web UI built entirely in Python |
| smtplib | built-in | Gmail email sending |
| python-dotenv | 1.0+ | Keeps API keys secure |

### Why This Stack

**LangGraph** manages the agent loop automatically. Without it, the think → call tool → think → answer cycle needs to be written manually with while loops and error handling.

**Gemini** has a genuine free tier with no credit card required. It supports tool use (function calling), which is how the agent calls CRM functions instead of guessing answers.

**MCP** decouples the CRM tools from any specific AI client. The same tools work in the LangGraph agent, Claude Desktop, and Cursor — without changing any code.

**SQLite** is a production-grade database that ships built into Python. Zero setup, fast queries, and supports raw SQL — a significant upgrade from a plain CSV file.

---

## System Architecture

```
+------------------------------------------------------------------+
|                        User Interfaces                           |
|                                                                  |
|      Streamlit Web App                   Terminal Chat           |
|   +------------+----------+             python app.py            |
|   |    Chat    | Customer |                                       |
|   |            |   Data   |                                       |
|   |            | Action   |                                       |
|   |            |   Log    |                                       |
|   +------------+----------+                                       |
+-------------------------+----------------------------------------+
                          |
                          | user message
                          v
+------------------------------------------------------------------+
|                       LangGraph Agent                            |
|                         (graph.py)                               |
|                                                                  |
|   START --> agent_node                                           |
|                  |                                               |
|         Gemini decides: need a tool?                             |
|                  |                                               |
|           YES <--+--> NO                                         |
|            |              |                                      |
|            v              v                                      |
|        tools_node        END                                     |
|            |                                                     |
|            +-----> back to agent_node (loop)                     |
|                                                                  |
|   Components: System prompt · CRMState · 16 tool definitions     |
+-------------------------+----------------------------------------+
                          |
                          | tool calls
                          v
+------------------------------------------------------------------+
|                       CRM Tools Layer                            |
|                         (tools.py)                               |
|                                                                  |
|   get_all_customers()          find_inactive_customers()         |
|   find_churn_risk_customers()  find_high_value_customers()       |
|   get_customer_by_id()         find_customer_by_name()           |
|   search_customers()           suggest_next_action()             |
|   generate_followup_email()    send_email()                      |
|   save_action_log()            get_action_log()                  |
|   get_crm_summary_report()     update_customer_status()          |
|   add_customer_note()          get_industry_report()             |
|   run_sql_query()                                                |
|                                                                  |
|   Pure Python functions — no AI dependency, fully testable       |
+-------------------------+----------------------------------------+
                          |
                          | reads / writes
                          v
+------------------------------------------------------------------+
|                         Data Layer                               |
|                                                                  |
|   data/crm.db              <-- SQLite database (primary)         |
|   data/customers.csv       <-- CSV backup / seed file            |
|   data/action_log.json     <-- auto-generated on log             |
|   data/chat_history.json   <-- auto-generated on chat            |
+------------------------------------------------------------------+
                          |
                          | (optional)
                          v
+------------------------------------------------------------------+
|                         MCP Server                               |
|                       (crm_server.py)                            |
|                                                                  |
|   Tools     16   read, write, analyse, email, log, SQL           |
|   Resources  5   direct data access via URI                      |
|   Prompts    4   daily review, analysis, weekly report, rescue   |
|                                                                  |
|   Compatible with Claude Desktop, Cursor, any MCP client         |
+------------------------------------------------------------------+
```

---

## MCP Server — Full Implementation

This project implements all three MCP primitives, making it a complete MCP server rather than just a tool wrapper.

### Tools (16)

Functions the AI calls to read and write data.

```
Read     get_all_customers, find_inactive_customers,
         find_churn_risk_customers, find_high_value_customers,
         get_customer_by_id, find_customer_by_name, search_customers

Action   suggest_next_action, generate_followup_email, send_email

Write    update_customer_status, add_customer_note

Report   get_crm_summary_report, get_industry_report

Log      save_action_log, get_action_log

SQL      run_sql_query
```

### Resources (5)

Data the AI reads directly via URI — no function call needed.

```
crm://customers/all           Complete customer database
crm://customers/churn-risk    All churn-risk accounts
crm://customers/high-value    All high-value accounts
crm://reports/summary         Executive summary report
crm://reports/industry        Industry breakdown report

---

## Agent Loop — How It Works

```
1. Message received
   Your question enters the agent as a HumanMessage.

2. agent_node runs
   Gemini receives: system prompt + conversation history + 16 tool definitions.
   It responds with either a tool call or a final answer.

3. Routing decision
   Tool call in response? --> go to tools_node
   Plain text response?   --> go to END

4. tools_node executes
   The requested CRM function runs against SQLite or CSV.
   Real data is returned as a ToolMessage.

5. Loop back to agent_node
   Gemini now has the tool result.
   It either calls another tool or writes the final answer.

6. Final answer returned
   extract_final_response() scans all messages and returns
   the last non-empty AI text response.
```

---

## Email Generation and Sending

```
Input: "Generate and send a follow-up email to Carol White"

Step 1: find_customer_by_name("Carol White")
        --> loads C003 profile from database

Step 2: generate_followup_email("C003")
        Customer data injected into Gemini prompt:
        - Name, industry, plan, status, spend, notes
        Gemini writes a unique personalized email

Step 3: send_email(carol@healthinc.com, subject, body)
        Sends via Gmail SMTP (SSL port 465)

Step 4: save_action_log("C003", "Email sent", ...)
        Auto-logged with timestamp

Output: Real email delivered to inbox — not a template
```

---

## SQL Query Examples

```sql
-- Top customers by spend
SELECT name, total_spend, status
FROM customers
ORDER BY total_spend DESC
LIMIT 5

-- Revenue by industry
SELECT industry, COUNT(*) as customers,
       SUM(total_spend) as total_revenue
FROM customers
GROUP BY industry
ORDER BY total_revenue DESC

-- Churn risk on pro or enterprise plans
SELECT name, plan, total_spend, last_active_days
FROM customers
WHERE status = 'churn_risk'
AND plan IN ('pro', 'enterprise')

-- Recently active high spenders
SELECT name, last_active_days, total_spend
FROM customers
WHERE last_active_days <= 30
AND total_spend > 5000
ORDER BY total_spend DESC
```

---

## Business Logic

```
last_active_days > 60            -->  Inactive — needs re-engagement
status == "churn_risk"           -->  Urgent — escalate immediately
total_spend > $10,000            -->  High-value — handle with care
plan == "basic" + high spend     -->  Upsell candidate
status == "active" + days <= 14  -->  Ask for referral
```

---

## Folder Structure

```
crm-agent/
|
+-- app.py                      Terminal chat interface
+-- requirements.txt            All Python dependencies
+-- .env.example                Environment variables template
+-- .gitignore
+-- README.md
|
+-- data/
|   +-- customers.csv           Seed data — 16 customers
|   +-- crm.db                  SQLite database (auto-created)
|   +-- action_log.json         Auto-created when actions are logged
|   +-- chat_history.json       Auto-created when chats are saved
|
+-- agent/
|   +-- __init__.py
|   +-- tools.py                17 CRM functions — pure Python, no AI
|   +-- state.py                LangGraph CRMState TypedDict
|   +-- prompts.py              System prompt and task prompts
|   +-- graph.py                LangGraph agent — 16 tools registered
|
+-- mcp_server/
|   +-- __init__.py
|   +-- crm_server.py           Full MCP server — tools, resources, prompts
|
+-- ui/
    +-- streamlit_app.py        Professional two-column web UI
```

---

## Customer Data Schema

| Field | Type | Description |
|-------|------|-------------|
| customer_id | string | Unique ID — C001 to C016 |
| name | string | Full customer name |
| email | string | Contact email address |
| last_active_days | integer | Days since last login |
| plan | string | basic / pro / enterprise |
| total_spend | integer | Total revenue paid in USD |
| status | string | active / inactive / churn_risk |
| industry | string | Customer business sector |
| notes | string | Sales team observations |

---

## What I Learned Building This

- LangGraph agent architecture — stateful multi-step AI workflows with conditional routing
- LangChain tool use — converting Python functions into AI-callable tools with @tool decorator
- Full MCP protocol — implementing all three primitives: tools, resources, and prompts
- Prompt engineering — writing system prompts that produce reliable data-grounded responses
- SQLite integration — upgrading from CSV to a proper database with raw SQL support
- Gmail SMTP — sending real emails programmatically from an AI agent
- Streamlit — building a production-quality web UI entirely in Python

---

*Built with Python · LangGraph · LangChain · Gemini AI · MCP · SQLite · Streamlit*