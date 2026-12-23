from datetime import datetime
import requests
from tavily import TavilyClient
from dotenv import load_dotenv
from Utilities.utilities import log
import json
import os

load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

tavily = TavilyClient(api_key=TAVILY_API_KEY)

def web_search(query: str):
    try:
        response = tavily.search(
            query=query,
            search_depth="basic",
            max_results=5
        )

        results = []

        for item in response["results"]:
            results.append({
                "title": item["title"],
                "url": item["url"],
                "content": item["content"]
            })

        return results

    except Exception as e:
        return f"Search failed: {str(e)}"

def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_city_weather(city):
    url = f"https://wttr.in/{city}?format=3"
    response = requests.get(url, timeout=10)
    response.raise_for_status()  # Raise an error for bad responses
    return response.text

def get_user_city():
    return "Bengaluru"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Returns the current date and time in the format YYYY-MM-DD HH:MM:SS.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_city_weather",
            "description": "Returns the current weather in a specified city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "The name of the city to get the current weather for."
                    }
                },
                "required": ["city"],
                "additionalProperties": False
            }
        }
    },
    
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the internet for information. "
                "Use this tool when the user asks about recent events, "
                "latest news, current information, or facts you are "
                "not confident about."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to look up on the internet."
                    }
                },
                "required": ["query"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_user_city",
            "description": "Returns the user's city based on their IP address.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False
            }
        }
    }

]

FUNCTION_NAME_TO_TOOL_MAPPING = {
    "get_current_time": get_current_time,
    "get_city_weather": get_city_weather,
    "web_search": web_search,
    "get_user_city": get_user_city
}

def run_tool(tool_call):
    func_name = tool_call.function.name
    func_args = {}
    try:
        func_args = json.loads(tool_call.function.arguments or "{}")
        log(f"🔧 {func_name}({func_args})")
        fn = FUNCTION_NAME_TO_TOOL_MAPPING[func_name]
        result = fn(**func_args)
    except Exception as e:
        result = f"Error executing tool '{func_name}': {str(e)}"
    log(f"  ↳ {result}")
    return str(result)