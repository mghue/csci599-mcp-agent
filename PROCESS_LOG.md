# PROCESS_LOG

## 1. AI tools used

I used ChatGPT/Codex to help plan, implement, debug, and document this assignment. I used it for step-by-step guidance, code generation, Docker debugging, Cloud Run deployment commands, and README/process-log drafting. I also used NVIDIA NIM as the deployed LLM backend for the actual agent.

## 2. Development narrative

I started by reading the assignment requirements and choosing the LangGraph path because it was the recommended and tested stack for the course. My first goal was to keep the project free-tier friendly, so I chose NVIDIA NIM instead of a paid OpenAI key and selected local/open-source MCP servers instead of paid search APIs. I created a FastAPI app with a `/chat` endpoint, connected it to LangGraph's ReAct agent, and used `MemorySaver` so conversations could be remembered by `session_id`.

The original MCP plan used filesystem and SQLite. The filesystem MCP server worked, but the npm package for the SQLite MCP server was not available from the registry in my environment, which caused MCP startup to fail. After debugging the traceback, I replaced SQLite with `mcp-server-fetch`, which still satisfied the two-server MCP requirement while staying free. I tested MCP discovery and confirmed the app loaded tools such as `filesystem_read_text_file` and `fetch_fetch`.

Some useful AI prompts I used included asking for help building the assignment one step at a time, asking how to use only free tiers, asking how to get an NVIDIA API key, and debugging the Docker container error where `python-dotenv` was missing inside the runtime image. The Docker issue was fixed by changing the Dockerfile to install dependencies into `/usr/local` instead of a root-only user directory.

## 3. Verification narrative

I verified the project in several stages instead of only running it once. First, I tested the local FastAPI health endpoint with `curl http://localhost:8080/`. Then I tested the `/chat` endpoint with a direct question and confirmed the NVIDIA NIM model returned `Hello!`. I tested the filesystem MCP server by asking the deployed agent to read `notes.txt`, and it correctly returned the file contents. I tested the fetch MCP server by asking it to fetch `https://example.com` and summarize the result.

I also verified memory by sending two requests with the same `session_id`: first telling the agent that my favorite deployment region was `us-west1`, then asking what region I had mentioned. The agent correctly remembered the prior turn. After local testing, I built and ran the Docker container locally and repeated a chat test and a filesystem MCP test through the container. Finally, I deployed to Cloud Run and repeated the chat, filesystem, and memory tests against the live Cloud Run URL.

## 4. What I learned

I learned a lot about MCP through this project. The AI tool helped generate code and commands quickly, but it could not know ahead of time that the SQLite MCP npm package would fail in my environment. I had to read the actual error output and change the design to use a different free MCP server. I also learned that Docker user permissions matter: installing Python packages into a root user directory can break after switching to a non-root runtime user.
