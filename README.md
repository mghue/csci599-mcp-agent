# CSCI 599 Assignment 1 - MCP Tool-Using Agent

Live Cloud Run URL: https://csci599-a1-453342228305.us-west1.run.app

## Overview

This project implements an LLM-powered agent exposed through a FastAPI `/chat` endpoint. The agent uses LangGraph for the ReAct-style reasoning loop, LangGraph `MemorySaver` for session-scoped conversational memory, and `langchain-mcp-adapters` to discover and invoke tools from three real MCP servers.

The implementation uses free-tier-friendly services:

- LLM backend: NVIDIA NIM hosted API
- Model: `nvidia/nemotron-3.5-lightning-30b-a3b`
- MCP server 1: `@modelcontextprotocol/server-filesystem`
- MCP server 2: `mcp-server-fetch`
- MCP server 3: student-authored `local_info_server.py`
- Deployment: Google Cloud Run, `us-west1`, `min-instances=0`, `max-instances=1`

## API

### POST `/chat`

Request:

```json
{
  "query": "string",
  "session_id": "string"
}
```

Response:

```json
{
  "response": "string"
}
```

Example:

```bash
curl -X POST https://csci599-a1-453342228305.us-west1.run.app/chat \
  -H "Content-Type: application/json" \
  -d '{"query":"Say hello in one short sentence.","session_id":"demo"}'
```

## Local Setup

Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env` from the example:

```bash
cp .env.example .env
```

Fill in:

```bash
GCP_PROJECT_ID=csci599-509705
OPENAI_API_KEY=your_nvidia_nim_key
OPENAI_BASE_URL=https://integrate.api.nvidia.com/v1
OPENAI_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
MCP_SERVERS_CONFIG=mcp_config.json
```

Run locally:

```bash
python main.py
```

Test:

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"query":"Say hello in one short sentence.","session_id":"local-test"}'
```

## MCP Servers

The project uses three MCP servers configured in `mcp_config.json`.

### Filesystem MCP

Package: `@modelcontextprotocol/server-filesystem`

Purpose: allows the agent to read and write files only inside the configured `workspace` directory.

Example verified query:

```text
Use the filesystem tool to read notes.txt and tell me exactly what it says.
```

### Fetch MCP

Package: `mcp-server-fetch`

Purpose: allows the agent to fetch web content through the MCP protocol.

Example verified query:

```text
Use the fetch tool to fetch https://example.com and summarize it in one sentence.
```

Both servers are loaded with `MultiServerMCPClient`, which performs MCP tool discovery and tool invocation.

### Local Info MCP

File: `local_info_server.py`

Purpose: a student-authored MCP server that exposes simple project-local tools, including the current UTC time and a short project summary. This server is included as the additional MCP server beyond the two required servers.

Example verified query:

```text
Use the local_info tool to tell me the project summary.
```

All three servers are loaded with `MultiServerMCPClient`, which performs MCP tool discovery and tool invocation.

## Memory

The app uses LangGraph `MemorySaver` as the checkpointer. The `session_id` from the request is passed as the LangGraph `thread_id`, so separate sessions keep separate memory while the Cloud Run instance remains running.

Verified memory test:

```text
Turn 1: My favorite MCP server is filesystem. Remember that.
Turn 2: What is my favorite MCP server?
Response: Your favorite MCP server is filesystem.
```

## Error Handling

The API catches startup errors and request-time agent errors so the server returns a JSON response instead of crashing. The agent prompt also instructs the model to explain tool failures clearly and continue gracefully.

Handled categories include:

- MCP startup or transport failure
- Tool execution failure
- LLM or agent invocation failure

## Docker

Build locally:

```bash
docker build -t csci599-a1-local .
```

Run locally:

```bash
docker run --rm -p 8081:8080 \
  --env-file .env \
  -e MCP_SERVERS_CONFIG=/app/mcp_config.json \
  csci599-a1-local
```

## Deployment

Deploy to Cloud Run:

```bash
./deploy.sh
```

The deployment script:

1. Loads `.env`
2. Selects the configured GCP project
3. Enables Cloud Run and Cloud Build APIs
4. Builds the Docker image with Cloud Build
5. Deploys to Cloud Run in `us-west1`

The deployed service uses:

- `--min-instances 0`
- `--max-instances 1`
- `--memory 512Mi`
- `--allow-unauthenticated`

## Cost Disclosure

This project uses free-tier-friendly components. NVIDIA NIM is used with a free Developer key. Filesystem, fetch, and local_info MCP servers are local/open-source servers with no paid API dependency. Cloud Run is configured with `min-instances=0`, so idle cost should be near zero. Assignment-scale testing should stay within the USC Google Cloud education credit, and API/cloud usage should still be monitored in the NVIDIA and Google Cloud dashboards.

## Diagram 1 - System Architecture

```mermaid
flowchart LR
    User[User / curl client] --> API[FastAPI POST /chat]
    API --> Graph[LangGraph ReAct Agent]
    Graph --> Memory[MemorySaver Checkpointer]
    Graph --> LLM[NVIDIA NIM LLM]
    Graph --> MCPClient[langchain-mcp-adapters MultiServerMCPClient]
    MCPClient --> FS[Filesystem MCP Server]
    MCPClient --> Fetch[Fetch MCP Server]
    MCPClient --> Local[local_info MCP Server]
    FS --> Workspace[/workspace directory/]
    Fetch --> Web[Web URL content]
    Local --> Info[Project metadata and UTC time]
    LLM --> Graph
    Graph --> API
    API --> User
```

## Diagram 2 - Tool Invocation Flow

```mermaid
flowchart TD
    Q[User query] --> Entry[Agent entry]
    Entry --> Reason[LLM reasoning step]
    Reason --> Decide{Tool needed?}
    Decide -- No --> Final[Final response]
    Decide -- Yes --> Select[Select MCP tool]
    Select --> Call[MCP tools/call request]
    Call --> Server[MCP server executes tool]
    Server --> Result[MCP tool result]
    Result --> Synthesis[LLM synthesis step]
    Synthesis --> More{Need another tool?}
    More -- Yes --> Reason
    More -- No --> Final
```

## Diagram 3 - Deployment Topology

```mermaid
flowchart LR
    Dev[Local development\nPython venv + Docker] --> Env[Local .env\nNVIDIA key + GCP project]
    Dev --> Build[Cloud Build\nDocker image]
    Build --> Registry[gcr.io compatible registry]
    Registry --> Run[Cloud Run service\nus-west1]
    Env --> Deploy[deploy.sh passes env vars\nwith --set-env-vars]
    Deploy --> Run
    Run --> URL[Live HTTPS URL]
    Run --> NIM[NVIDIA NIM API]
    Run --> MCP[MCP servers inside container\nfilesystem + fetch + local_info]
```

## Attribution

External MCP servers used:

- `@modelcontextprotocol/server-filesystem`
- `mcp-server-fetch`

Student-authored MCP server:

- `local_info_server.py`

Frameworks and libraries:

- FastAPI
- LangGraph
- LangChain OpenAI integration
- langchain-mcp-adapters
- Model Context Protocol Python SDK
