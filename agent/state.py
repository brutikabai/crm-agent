"""
agent/state.py
==============
Defines the "state" that travels through our LangGraph agent.

What is state?
--------------
LangGraph builds your AI agent as a graph of steps (called nodes).
Each step receives the current state, does something with it,
and passes the updated state to the next step.

Think of it like a baton in a relay race —
each runner (node) carries the baton (state) and passes it forward.

Our CRMState holds everything the agent needs to remember
as it works through a user's request.
"""

from typing import TypedDict, Annotated, Optional
from langgraph.graph.message import add_messages


class CRMState(TypedDict):
    """
    The state object that travels through every node in our agent.

    Fields explained simply:

    messages
        The full conversation history — every message the user
        sent and every reply the AI gave. We use `add_messages`
        as the type annotation because LangGraph uses it to
        APPEND new messages instead of replacing old ones.
        This is what gives the agent "memory" of the conversation.

    task
        A short label for what the agent is currently doing.
        Examples: "find_churn", "generate_email", "overview"
        Helps with debugging — you can print state["task"]
        to see what the agent thinks it is doing.

    customer_id
        If the conversation is about a specific customer,
        their ID goes here (e.g. "C003").
        None if no specific customer is being discussed.

    crm_data
        Raw text data returned by a CRM tool.
        Stored here so other steps can read it without
        calling the tool again.

    final_answer
        The agent's final response to the user.
        Populated by the last node before the graph ends.

    error
        If something went wrong, the error message goes here.
        Makes debugging much easier.
    """

    messages:     Annotated[list, add_messages]
    task:         Optional[str]
    customer_id:  Optional[str]
    crm_data:     Optional[str]
    final_answer: Optional[str]
    error:        Optional[str]