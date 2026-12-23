# standard library imports
import os

# third-party imports
from dotenv import load_dotenv
from openai import OpenAI
from datetime import datetime

# local imports
from Utilities.utilities import log

load_dotenv()

from tools import TOOLS, run_tool

api_key = os.getenv("OPENROUTER_API_KEY")
# api_key = os.getenv("GROQ_API_KEY")
MODEL = os.getenv("MODEL")

client = OpenAI(
    base_url = "https://openrouter.ai/api/v1",
    # base_url = "https://api.groq.com/openai/v1",
    api_key = api_key
)

messages = []

MAX_STEPS = 5

current_date = datetime.now().strftime("%Y-%m-%d")

SYSTEM_PROMPT = f"""
You are a helpful AI assistant. Today's date is {current_date}.
Use tools when needed, especially web_search for current information.
Don't invent facts or tool results. If a tool fails, say so.
Answer clearly in simple language, under 100 words.
"""

messages.append({
    "role": "system",
    "content": SYSTEM_PROMPT
})

while True:
    user_input = input("\nRitesh: ")

    if user_input.lower() in ["exit", "quit", "bye"]:
        print("Exiting the chat. Goodbye!")
        break

    messages.append({"role": "user", "content": user_input})

    # Chained Tool Calling
    for step in range(MAX_STEPS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
        )

        msg = response.choices[0].message

        if not msg.tool_calls:
            break

        log(f"Step {step + 1}: Model Requested {len(msg.tool_calls)} tool call(s).")

        messages.append(msg)

        for tool_call in msg.tool_calls:
            result = run_tool(tool_call)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": str(result)
            })

    else:
        fallback = "Sorry, i couldn't finish this task within the steps limit."
        messages.append({
            "role": "assistant",
            "content": fallback
        })
        print(f"\nAssistant: {fallback}")
        continue

    # Final response from the model
    messages.append({
        "role": "assistant",
        "content": msg.content
    })

    print("Assistant: " + (msg.content or ""))
