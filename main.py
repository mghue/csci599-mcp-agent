import json
import os
from contextlib import asynccontextmanager
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent


load_dotenv()

agent = None
startup_error: Optional[str] = None


class ChatRequest(BaseModel):
    query: str
    session_id: str


class ChatResponse(BaseModel):
    response: str


def load_mcp_config() -> dict:
    config_path = os.getenv("MCP_SERVERS_CONFIG", "mcp_config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent, startup_error

    try:
        llm = ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"),
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL", "https://integrate.api.nvidia.com/v1"),
            temperature=0,
        )

        client = MultiServerMCPClient(load_mcp_config(), tool_name_prefix=True)
        tools = await client.get_tools()

        checkpointer = MemorySaver()

        agent = create_react_agent(
            llm,
            tools,
            checkpointer=checkpointer,
            prompt=(
                "You are a helpful tool-using agent. Use filesystem tools for file questions, "
                "fetch tools for URL or web-content questions, and local_info tools for project "
                "metadata or current UTC time. Answer directly when no tool is needed. "
                "If a tool fails, explain the issue clearly and continue gracefully."
            ),
        )
    except Exception as exc:
        startup_error = str(exc)
        agent = None

    yield


app = FastAPI(title="CSCI 599 Assignment 1 MCP Agent", lifespan=lifespan)


@app.get("/")
async def root():
    return {"status": "ok", "service": "csci599-a1"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if agent is None:
        return ChatResponse(
            response=(
                "The agent could not initialize its MCP tools. "
                f"Startup error: {startup_error or 'unknown error'}"
            )
        )

    try:
        result = await agent.ainvoke(
            {"messages": [("user", request.query)]},
            config={"configurable": {"thread_id": request.session_id}},
        )
        return ChatResponse(response=result["messages"][-1].content)
    except Exception as exc:
        return ChatResponse(
            response=(
                "I hit an error while handling that request, but the server is still running. "
                f"Error: {exc}"
            )
        )


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8080"))
    uvicorn.run("main:app", host="0.0.0.0", port=port)
