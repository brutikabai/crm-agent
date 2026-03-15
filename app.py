"""
app.py
======
The main entry point for the AI CRM Agent.

This gives you a terminal chat interface — you type a question,
the agent thinks, calls tools, and types back an answer.
It keeps conversation history so the agent remembers
what was said earlier in the same session.

How to run:
    python app.py

Example questions to try:
    "Who are my churn risk customers?"
    "Show me inactive customers"
    "Tell me about customer C003"
    "What should I do for Carol White?"
    "Find high value customers"
    "Generate a follow up email for C003"
    "Log that I called Carol White today"
    "Show me the action log"
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()


# ──────────────────────────────────────────────────────────
# CHECK: Make sure API key is set before starting
# ──────────────────────────────────────────────────────────

def check_setup():
    """Verify the environment is correctly configured."""
    key = os.getenv("GOOGLE_API_KEY")

    if not key or key.startswith("your-"):
        print("\n  Missing API key!")
        print("  Please add your GOOGLE_API_KEY to the .env file.")
        print("  Copy .env.example to .env and fill in your key.\n")
        sys.exit(1)


# ──────────────────────────────────────────────────────────
# PRINT: Welcome banner
# ──────────────────────────────────────────────────────────

def print_banner():
    """Print a welcome message when the app starts."""
    print("\n" + "=" * 55)
    print("   AI CRM Agent")
    print("   Powered by LangGraph + Gemini")
    print("=" * 55)
    print("\nTry asking:")
    print("  Who are my churn risk customers?")
    print("  Show me inactive customers")
    print("  Tell me about customer C003")
    print("  Find high value customers")
    print("  Generate an email for C003")
    print("\nType 'help' for more examples.")
    print("Type 'quit' to exit.")
    print("-" * 55 + "\n")


def print_help():
    """Print example queries."""
    print("""
Example queries you can ask:

  OVERVIEW
    Give me a summary of all customers
    What is our CRM overview?

  CHURN AND INACTIVE
    Who are my churn risk customers?
    Show inactive customers
    Which customers haven't logged in for 90 days?

  HIGH VALUE
    Find high value customers
    Who are our biggest spenders?
    Which enterprise customers are at risk?

  SPECIFIC CUSTOMER
    Tell me about C003
    What is the status of Alice Johnson?
    What should I do for customer C012?

  EMAILS
    Generate a follow up email for C003
    Write an email for all churn risk customers

  LOGGING
    Log that I called Carol White today
    Show me the action log
    What actions have been taken for C003?

Special commands:
    help   - show this list
    clear  - clear conversation history
    quit   - exit the app
""")


# ──────────────────────────────────────────────────────────
# MAIN: The chat loop
# ──────────────────────────────────────────────────────────

def run_chat():
    """
    Run the terminal chat loop.

    Keeps a conversation history so the agent remembers
    what was said earlier. For example:
      You:   "Who are churn risk customers?"
      Agent: "Carol White, Eve Singh..."
      You:   "Generate an email for the first one"
      Agent: (knows "first one" = Carol White)
    """
    check_setup()
    print_banner()

    # Import here so any import errors show after the setup check
    from agent.graph import chat
    from langchain_core.messages import HumanMessage, AIMessage

    # Stores the conversation so far
    conversation_history = []

    while True:
        try:
            # Get input from the user
            user_input = input("You: ").strip()

            # Skip empty input
            if not user_input:
                continue

            # Handle special commands
            if user_input.lower() in ("quit", "exit", "q", "bye"):
                print("\nGoodbye!\n")
                break

            if user_input.lower() == "help":
                print_help()
                continue

            if user_input.lower() == "clear":
                conversation_history = []
                print("Conversation history cleared.\n")
                continue

            # Show a thinking indicator
            print("\nAgent is thinking...\n")

            # Build history in the format LangGraph expects
            history_messages = []
            for msg in conversation_history:
                if msg["role"] == "user":
                    history_messages.append(HumanMessage(content=msg["content"]))
                else:
                    history_messages.append(AIMessage(content=msg["content"]))

            # Send to the agent and get response
            response = chat(user_input, history_messages)

            # Print the response
            print(f"Agent: {response}\n")
            print("-" * 55)

            # Save to history (keep last 10 exchanges = 20 messages)
            conversation_history.append({"role": "user",      "content": user_input})
            conversation_history.append({"role": "assistant", "content": response})

            if len(conversation_history) > 20:
                conversation_history = conversation_history[-20:]

        except KeyboardInterrupt:
            print("\n\nInterrupted. Goodbye!\n")
            break

        except Exception as e:
            print(f"\n  Error: {str(e)}")
            print("  Check your API key and internet connection.\n")


# ──────────────────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    run_chat()