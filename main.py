# main.py

from typing import TypedDict
from langchain.agents import Tool
from langgraph.graph import StateGraph
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
import os
import requests

# 🔐 Load environment variables
load_dotenv()
API_KEY = os.getenv("OPENWEATHER_API_KEY")

# 🧠 Define shared state
class AppState(TypedDict):
    query: str

# 🌦️ Weather Logic
def get_weather_response(city: str) -> str:
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    try:
        response = requests.get(url)
        data = response.json()
        if data.get("cod") != 200:
            return f"Error: {data.get('message')}"
        temp = data["main"]["temp"]
        condition = data["weather"][0]["description"]
        return f"The weather in {city.title()} is {temp}°C with {condition}."
    except Exception as e:
        return f"Failed to get weather: {str(e)}"

# ➕ Math Logic
def calculate_expression(expr: str) -> str:
    try:
        result = eval(expr)
        return f"The result of {expr} is {result}."
    except Exception as e:
        return f"Error: {str(e)}"

# 🧩 LangGraph nodes
def get_weather(state: AppState) -> AppState:
    return {"query": get_weather_response(state["query"])}

def calculate(state: AppState) -> AppState:
    return {"query": calculate_expression(state["query"])}

def unknown(state: AppState) -> AppState:
    return {"query": "Sorry, I didn’t understand your request."}

# 🔁 Router
def router(state: AppState) -> str:
    query = state["query"]
    if "weather" in query.lower():
        return "weather"
    elif any(op in query for op in "+-*/"):
        return "calculator"
    else:
        return "unknown"

# 🔧 Build LangGraph workflow
graph = StateGraph(AppState)
graph.add_node("router", router)
graph.add_node("weather", get_weather)
graph.add_node("calculator", calculate)
graph.add_node("unknown", unknown)

graph.add_edge("router", "weather")
graph.add_edge("router", "calculator")
graph.add_edge("router", "unknown")

graph.set_entry_point("router")
graph.set_finish_point("weather")
graph.set_finish_point("calculator")
graph.set_finish_point("unknown")

workflow = graph.compile()

# 🚀 MCP Server
mcp = FastMCP("WeatherCalcMCP")

@mcp.tool()
async def process_query(query: str) -> str:
    result = workflow.invoke({"query": query})
    return result["query"]

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
