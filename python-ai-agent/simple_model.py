# standard library imports
import os

# third-party imports
from types import SimpleNamespace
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

IMPORTANT INSTRUCTIONS:
1. For questions about current information, always use web_search.
2. When searching for current information, include today's date or current year in the search query.
3. Never assume that information from your training data is still accurate.
4. Prefer recent and authoritative sources.
5. Check publication dates and verify whether the information is still valid.
6. If search results are outdated or insufficient, search again.
7. Don't invent facts or tool results. If a tool fails, say so.

Answer clearly in simple language, under 100 words.
"""

messages.append({
    "role": "system",
    "content": SYSTEM_PROMPT
})

def stream_chat(history):
    stream = client.chat.completions.create(
        model = MODEL,
        messages = history,
        tools = TOOLS,
        stream = True
    )

    full_response = ""
    calls = {}
    label_printed = False

    # Streaming started
    try:
        for chunk in stream:
            if not chunk.choices:
                continue

            delta = chunk.choices[0].delta

            #1. Content Streaming: Do we have the message content?
            if delta.content:
                if not label_printed:
                    print("Assistant: ", end="", flush=True)
                    label_printed = True
                print(delta.content, end="", flush=True)
                full_response += delta.content

            #2. Tool Calls: Did the model request a tool call?
            for tc in delta.tool_calls or []:
                obj = calls.setdefault(
                    tc.index,
                    SimpleNamespace(id=None, function=SimpleNamespace(name="", arguments="")),
                )
                if tc.id:
                    obj.id = tc.id
                if tc.function and tc.function.name:
                    obj.function.name += tc.function.name
                if tc.function and tc.function.arguments:
                    obj.function.arguments += tc.function.arguments

    except KeyboardInterrupt:
        print("Interrupted by you. Stopping the stream.")
        calls = {}

    if label_printed:
        print()  # Move to the next line after streaming content

    calls_list = []
    for key in sorted(calls):
        calls_list.append(calls[key])

    return full_response, calls_list


def build_tool_calls_payload(tool_calls):
    """
    Converts our collected tool calls into the dict format expected by the OpenAI API.
    """
    payload = []
    for tool_call in tool_calls:
        tool_call_dict = {
            "id": tool_call.id,
            "type": "function",
            "function": {
                "name": tool_call.function.name,
                "arguments": tool_call.function.arguments
            }
        }
        payload.append(tool_call_dict)
    return payload

while True:
    user_input = input("\nRitesh: ")

    if user_input.lower() in ["exit", "quit", "bye"]:
        print("Exiting the chat. Goodbye!")
        break

    messages.append({"role": "user", "content": user_input})

    # Chained Tool Calling
    for step in range(MAX_STEPS):
        full_response, tool_calls = stream_chat(messages)

        # msg = response.choices[0].message

        if not tool_calls:
            break

        log(f"Step {step + 1}: Model Requested {len(tool_calls)} tool call(s).")

        messages.append({
            "role": "assistant",
            "content": full_response,
            "tool_calls": build_tool_calls_payload(tool_calls)
        })

        for tool_call in tool_calls:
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
        print(f"Assistant: {fallback}")
        continue

