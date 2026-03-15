"""
mcp_server/crm_server.py
========================
The MCP (Model Context Protocol) Server for the CRM Agent.

What this file does:
  - Starts an MCP server that exposes all CRM tools
  - Any MCP-compatible AI client (Claude Desktop, Cursor)
    can connect and use your CRM tools directly
  - Tools run from your local customers.csv

How to run:
  python mcp_server/crm_server.py

How to connect to Claude Desktop:
  1. Open: C:/Users/YOUR_NAME/AppData/Roaming/Claude/claude_desktop_config.json
  2. Add:
     {
       "mcpServers": {
         "crm-agent": {
           "command": "python",
           "args": ["C:/full/path/to/crm-agent/mcp_server/crm_server.py"]
         }
       }
     }
  3. Restart Claude Desktop
  4. Click the hammer icon — you will see all 15 tools listed
"""

import asyncio
import sys
from pathlib import Path


# Add project root to path so we can import agent.tools
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

import agent.tools as crm_tools

from mcp.types import Resource, Prompt, PromptArgument, PromptMessage, TextContent, GetPromptResult

# ── Create the MCP server ──────────────────────────────────
app = Server("crm-agent-server")


# ── Register all tools ─────────────────────────────────────

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    """Tell MCP clients what tools this server provides."""
    return [

        # ── Read tools ──────────────────────────────────────
        types.Tool(
            name="get_all_customers",
            description="Get a complete overview of all customers including total count and breakdown by status.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="find_inactive_customers",
            description="Find customers who have not been active for more than threshold_days days. Default is 60 days.",
            inputSchema={
                "type": "object",
                "properties": {
                    "threshold_days": {
                        "type": "integer",
                        "description": "Number of inactive days threshold. Default: 60",
                        "default": 60,
                    }
                },
                "required": [],
            },
        ),
        types.Tool(
            name="find_churn_risk_customers",
            description="Find all customers flagged as churn risk. These are urgent accounts that may cancel soon.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="find_high_value_customers",
            description="Find all high-value customers whose total spend exceeds min_spend dollars. Default is $10,000.",
            inputSchema={
                "type": "object",
                "properties": {
                    "min_spend": {
                        "type": "integer",
                        "description": "Minimum spend threshold in dollars. Default: 10000",
                        "default": 10000,
                    }
                },
                "required": [],
            },
        ),
        types.Tool(
            name="get_customer_by_id",
            description="Get the complete profile for a specific customer using their ID like C001 or C003.",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "The customer ID e.g. C001 or C003",
                    }
                },
                "required": ["customer_id"],
            },
        ),
        types.Tool(
            name="find_customer_by_name",
            description="Find a customer by their name. Supports partial and case-insensitive matching.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Full or partial customer name e.g. Alice or Martinez",
                    }
                },
                "required": ["name"],
            },
        ),
        types.Tool(
            name="search_customers",
            description=(
                "Search customers by any combination of fields. "
                "Supports: name, email, status (active/inactive/churn_risk), "
                "plan (basic/pro/enterprise), industry, min_spend, max_spend, "
                "min_active_days, max_active_days."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "name":            {"type": "string",  "description": "Partial name match"},
                    "email":           {"type": "string",  "description": "Partial email match"},
                    "status":          {"type": "string",  "description": "active, inactive, or churn_risk"},
                    "plan":            {"type": "string",  "description": "basic, pro, or enterprise"},
                    "industry":        {"type": "string",  "description": "Partial industry match"},
                    "min_spend":       {"type": "integer", "description": "Minimum total spend in dollars"},
                    "max_spend":       {"type": "integer", "description": "Maximum total spend in dollars"},
                    "min_active_days": {"type": "integer", "description": "Minimum days inactive"},
                    "max_active_days": {"type": "integer", "description": "Maximum days inactive"},
                },
                "required": [],
            },
        ),

        # ── Action tools ────────────────────────────────────
        types.Tool(
            name="suggest_next_action",
            description="Suggest the best next action for a specific customer based on their activity and status.",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "The customer ID to get suggestions for",
                    }
                },
                "required": ["customer_id"],
            },
        ),
        types.Tool(
            name="generate_followup_email",
            description="Generate a personalised follow-up email draft for a customer using AI.",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "The customer ID to generate the email for",
                    },
                    "context": {
                        "type": "string",
                        "description": "Optional extra context about the customer situation",
                    },
                },
                "required": ["customer_id"],
            },
        ),
        types.Tool(
            name="send_email",
            description="Send an actual email via Gmail to a customer. Always confirm with user before sending.",
            inputSchema={
                "type": "object",
                "properties": {
                    "to_email": {"type": "string", "description": "Recipient email address"},
                    "subject":  {"type": "string", "description": "Email subject line"},
                    "body":     {"type": "string", "description": "Email body text"},
                },
                "required": ["to_email", "subject", "body"],
            },
        ),

        # ── Log tools ───────────────────────────────────────
        types.Tool(
            name="save_action_log",
            description="Save a note or action taken for a customer to the CRM action log.",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "The customer ID"},
                    "action":      {"type": "string", "description": "Description of the action taken"},
                    "notes":       {"type": "string", "description": "Optional additional notes", "default": ""},
                },
                "required": ["customer_id", "action"],
            },
        ),
        types.Tool(
            name="get_action_log",
            description="Retrieve the CRM action log. Optionally filter by customer ID.",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Optional: filter log for a specific customer ID",
                    }
                },
                "required": [],
            },
        ),

        # ── New analytical tools ────────────────────────────
        types.Tool(
            name="get_crm_summary_report",
            description=(
                "Generate a full CRM executive summary with customer counts, "
                "revenue at risk, top 3 urgent accounts, and quick wins."
            ),
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="update_customer_status",
            description=(
                "Update a customer's status in the CRM. "
                "Valid statuses: active, inactive, churn_risk. "
                "Saves permanently to the database."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID e.g. C003",
                    },
                    "new_status": {
                        "type": "string",
                        "description": "New status: active, inactive, or churn_risk",
                    },
                },
                "required": ["customer_id", "new_status"],
            },
        ),
        types.Tool(
            name="add_customer_note",
            description="Add or update the notes field for a specific customer. Saves permanently to the database.",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID e.g. C003",
                    },
                    "note": {
                        "type": "string",
                        "description": "The note text to save for this customer",
                    },
                },
                "required": ["customer_id", "note"],
            },
        ),
        types.Tool(
            name="get_industry_report",
            description=(
                "Generate a breakdown of customers and revenue grouped by industry, "
                "including churn risk count per industry."
            ),
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),

        types.Tool(
    name="run_sql_query",
    description="Run a read-only SQL SELECT query on the CRM database. Use for complex queries the standard tools cannot handle. Only SELECT allowed.",
    inputSchema={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "A valid SQL SELECT statement",
            }
        },
        "required": ["query"],
    },
),
    ]


@app.list_resources()
async def list_resources() -> list[types.Resource]:
    """
    Expose CRM data as readable resources.
    Resources are data the AI can read directly —
    like files — without calling a function.
    """
    return [
        types.Resource(
            uri="crm://customers/all",
            name="All Customers",
            description="Complete customer database with all fields",
            mimeType="text/plain",
        ),
        types.Resource(
            uri="crm://customers/churn-risk",
            name="Churn Risk Customers",
            description="All customers currently flagged as churn risk",
            mimeType="text/plain",
        ),
        types.Resource(
            uri="crm://customers/high-value",
            name="High Value Customers",
            description="All customers with total spend above $10,000",
            mimeType="text/plain",
        ),
        types.Resource(
            uri="crm://reports/summary",
            name="CRM Summary Report",
            description="Full executive summary of the CRM",
            mimeType="text/plain",
        ),
        types.Resource(
            uri="crm://reports/industry",
            name="Industry Report",
            description="Customer breakdown grouped by industry",
            mimeType="text/plain",
        ),
    ]


@app.read_resource()
async def read_resource(uri: str) -> str:
    """Read a resource by its URI and return the content."""
    if uri == "crm://customers/all":
        return crm_tools.get_all_customers()
    elif uri == "crm://customers/churn-risk":
        return crm_tools.find_churn_risk_customers()
    elif uri == "crm://customers/high-value":
        return crm_tools.find_high_value_customers()
    elif uri == "crm://reports/summary":
        return crm_tools.get_crm_summary_report()
    elif uri == "crm://reports/industry":
        return crm_tools.get_industry_report()
    else:
        return f"Resource not found: {uri}"

# ── Handle tool calls ──────────────────────────────────────

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """Execute a tool and return the result."""

    try:

        # ── Read tools ──────────────────────────────────────
        if name == "get_all_customers":
            result = crm_tools.get_all_customers()

        elif name == "find_inactive_customers":
            result = crm_tools.find_inactive_customers(
                arguments.get("threshold_days", 60)
            )

        elif name == "find_churn_risk_customers":
            result = crm_tools.find_churn_risk_customers()

        elif name == "find_high_value_customers":
            result = crm_tools.find_high_value_customers(
                arguments.get("min_spend", 10000)
            )

        elif name == "get_customer_by_id":
            result = crm_tools.get_customer_by_id(
                arguments.get("customer_id", "")
            )

        elif name == "find_customer_by_name":
            result = crm_tools.find_customer_by_name(
                arguments.get("name", "")
            )

        elif name == "search_customers":
            result = crm_tools.search_customers(
                name            = arguments.get("name"),
                email           = arguments.get("email"),
                status          = arguments.get("status"),
                plan            = arguments.get("plan"),
                industry        = arguments.get("industry"),
                min_spend       = arguments.get("min_spend"),
                max_spend       = arguments.get("max_spend"),
                min_active_days = arguments.get("min_active_days"),
                max_active_days = arguments.get("max_active_days"),
            )


        # ── Action tools ────────────────────────────────────
        elif name == "suggest_next_action":
            result = crm_tools.suggest_next_action(
                arguments.get("customer_id", "")
            )

        elif name == "generate_followup_email":
            result = crm_tools.generate_followup_email(
                arguments.get("customer_id", ""),
                arguments.get("context"),
            )

        elif name == "send_email":
            result = crm_tools.send_email(
                arguments.get("to_email", ""),
                arguments.get("subject", ""),
                arguments.get("body", ""),
            )

        # ── Log tools ───────────────────────────────────────
        elif name == "save_action_log":
            result = crm_tools.save_action_log(
                arguments.get("customer_id", ""),
                arguments.get("action", ""),
                arguments.get("notes", ""),
            )

        elif name == "get_action_log":
            result = crm_tools.get_action_log(
                arguments.get("customer_id")
            )

        # ── New analytical tools ────────────────────────────
        elif name == "get_crm_summary_report":
            result = crm_tools.get_crm_summary_report()

        elif name == "update_customer_status":
            result = crm_tools.update_customer_status(
                arguments.get("customer_id", ""),
                arguments.get("new_status", ""),
            )

        elif name == "add_customer_note":
            result = crm_tools.add_customer_note(
                arguments.get("customer_id", ""),
                arguments.get("note", ""),
            )

        elif name == "get_industry_report":
            result = crm_tools.get_industry_report()


        elif name == "run_sql_query":
            result = crm_tools.run_sql_query(
            arguments.get("query", "")
            )    

        else:
            result = f"Unknown tool: {name}"

    except Exception as e:
        result = f"Error running tool '{name}': {str(e)}"

    return [types.TextContent(type="text", text=result)]


@app.list_prompts()
async def list_prompts() -> list[types.Prompt]:
    """
    Expose reusable prompt templates.
    Prompts are pre-built instructions the AI can use
    to run common CRM workflows in one click.
    """
    return [
        types.Prompt(
            name="daily-crm-review",
            description="Run a complete daily CRM review — churn risk, inactive accounts, high-value status, and top 3 actions for today",
            arguments=[],
        ),
        types.Prompt(
            name="customer-full-analysis",
            description="Full analysis of a specific customer — profile, health score, suggested action, and email draft",
            arguments=[
                types.PromptArgument(
                    name="customer_id",
                    description="The customer ID to analyse e.g. C003",
                    required=True,
                )
            ],
        ),
        types.Prompt(
            name="weekly-sales-report",
            description="Generate a weekly sales report — revenue summary, at-risk accounts, and recommended actions for the week",
            arguments=[],
        ),
        types.Prompt(
            name="churn-rescue-plan",
            description="Generate a rescue plan for all churn-risk customers — prioritised actions and email drafts",
            arguments=[],
        ),
    ]


@app.get_prompt()
async def get_prompt(name: str, arguments: dict) -> types.GetPromptResult:
    """Return the messages for a specific prompt template."""

    if name == "daily-crm-review":
        return types.GetPromptResult(
            messages=[
                types.PromptMessage(
                    role="user",
                    content=types.TextContent(
                        type="text",
                        text=(
                            "Run my daily CRM review. Please:\n"
                            "1. Show me all churn risk customers with urgency levels\n"
                            "2. Show inactive customers needing re-engagement\n"
                            "3. Flag any high-value accounts at risk\n"
                            "4. Give me the top 3 priority actions for today\n"
                            "5. Mention any quick wins I should act on"
                        ),
                    ),
                )
            ]
        )

    elif name == "customer-full-analysis":
        cid = arguments.get("customer_id", "")
        return types.GetPromptResult(
            messages=[
                types.PromptMessage(
                    role="user",
                    content=types.TextContent(
                        type="text",
                        text=(
                            f"Give me a complete analysis of customer {cid}:\n"
                            "1. Full profile — plan, status, spend, industry, notes\n"
                            "2. Health assessment — how at risk are they?\n"
                            "3. Best next action — what should I do right now?\n"
                            "4. Draft a personalised follow-up email for them"
                        ),
                    ),
                )
            ]
        )

    elif name == "weekly-sales-report":
        return types.GetPromptResult(
            messages=[
                types.PromptMessage(
                    role="user",
                    content=types.TextContent(
                        type="text",
                        text=(
                            "Generate my weekly sales report:\n"
                            "1. Total revenue overview and breakdown by plan\n"
                            "2. Industry breakdown — which sectors are performing best?\n"
                            "3. At-risk accounts — who needs attention this week?\n"
                            "4. Recommended actions for the week ahead\n"
                            "5. Any upsell opportunities I should pursue"
                        ),
                    ),
                )
            ]
        )

    elif name == "churn-rescue-plan":
        return types.GetPromptResult(
            messages=[
                types.PromptMessage(
                    role="user",
                    content=types.TextContent(
                        type="text",
                        text=(
                            "Create a churn rescue plan:\n"
                            "1. List all churn-risk customers sorted by revenue at risk\n"
                            "2. For each one suggest a specific rescue action\n"
                            "3. Draft a personalised email for the highest priority one\n"
                            "4. Calculate total revenue at risk if all churn\n"
                            "5. Suggest which ones to prioritise this week"
                        ),
                    ),
                )
            ]
        )

    else:
        return types.GetPromptResult(
            messages=[
                types.PromptMessage(
                    role="user",
                    content=types.TextContent(
                        type="text",
                        text=f"Unknown prompt: {name}",
                    ),
                )
            ]
        )

# ── Start the server ───────────────────────────────────────

async def main():
    """
    Start the MCP server using stdio transport.

    stdio = Standard Input/Output
    The server communicates via stdin/stdout which is the
    simplest way to run MCP locally — no HTTP port needed.
    """
    print("CRM MCP Server starting...", file=sys.stderr)
    print("Tools registered: 15", file=sys.stderr)
    print("Waiting for client connections...", file=sys.stderr)

    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options(),
        )


if __name__ == "__main__":
    asyncio.run(main())