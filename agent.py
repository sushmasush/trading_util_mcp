"""
LangGraph ReAct agent using text-based tool calling.
Works with any Ollama model — no native tools API required.

Start the MCP server first:
    python mcp_server.py

Then run:
    python agent.py
    python agent.py --model mistral:latest --debug
"""
import asyncio
import argparse
import json
import os
import re
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Annotated, TypedDict

from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent))

from langchain_ollama import ChatOllama
from langchain_groq import ChatGroq
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_mcp_adapters.tools import load_mcp_tools
from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.stdio import stdio_client, StdioServerParameters


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

DEFAULTS = {
    "transport":  os.getenv("MCP_TRANSPORT", "sse"),
    "host":       os.getenv("MCP_HOST", "127.0.0.1"),
    "port":       int(os.getenv("MCP_PORT", "8000")),
    "provider":   os.getenv("LLM_PROVIDER", "groq" if os.getenv("GROQ_API_KEY") else "ollama"),
    "model":      os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
    "ollama_model": os.getenv("OLLAMA_MODEL", "mistral:latest"),
    "ollama_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    "max_steps":  int(os.getenv("AGENT_MAX_STEPS", "10")),
}

# ReAct prompt — text-based, works with any model
REACT_SYSTEM = """You are a financial research assistant. Answer user questions by calling tools.

You have access to these tools:
{tool_descriptions}

To call a tool, output EXACTLY this format (nothing else on those lines):
Thought: <why you are calling this tool>
Action: <tool_name>
Action Input: <json object with the tool arguments>

After receiving the tool result, continue reasoning:
Thought: <what you learned>
Action: <next tool if needed, or NONE if done>

When you have enough information to answer, output:
Thought: I now have the answer.
Final Answer: <your complete answer to the user>

Rules:
- Always start with a Thought line.
- Action Input MUST be valid JSON.
- Only use tool names from the list above.
- Never make up data. Always call a tool to get real data.
"""


# ---------------------------------------------------------------------------
# MCP session helpers
# ---------------------------------------------------------------------------

@asynccontextmanager
async def _sse_session(host: str, port: int):
    url = f"http://{host}:{port}/sse"
    print(f"Connecting to MCP server at {url}")
    async with sse_client(url) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


@asynccontextmanager
async def _stdio_session():
    params = StdioServerParameters(
        command="python",
        args=[str(Path(__file__).parent / "mcp_server.py"), "--transport", "stdio"],
    )
    print("Starting MCP server via stdio...")
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


# ---------------------------------------------------------------------------
# Tool description formatter
# ---------------------------------------------------------------------------

def _format_tool_descriptions(tools: list) -> str:
    lines = []
    for t in tools:
        # Get argument names from the schema
        schema = getattr(t, "args_schema", None)
        if schema:
            try:
                props = schema.model_json_schema().get("properties", {})
                args = ", ".join(
                    f"{k}: {v.get('type', 'any')}" for k, v in props.items()
                )
            except Exception:
                args = "..."
        else:
            args = "..."
        lines.append(f"- {t.name}({args})\n  {t.description[:120]}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# ReAct parser
# ---------------------------------------------------------------------------

def _parse_react_output(text: str) -> dict:
    """
    Parse model output. Tool call takes priority over Final Answer —
    the model sometimes generates both in one response.
    """
    # Tool call (check before Final Answer)
    action = re.search(r"Action:\s*(\w+)", text)
    if action:
        tool_name = action.group(1).strip()
        if tool_name.upper() != "NONE":
            action_input = re.search(r"Action Input:\s*(\{.*?\}|\[.*?\])", text, re.DOTALL)
            try:
                args = json.loads(action_input.group(1)) if action_input else {}
            except json.JSONDecodeError:
                args = {}
            return {"type": "tool_call", "tool": tool_name, "args": args}

    # Final answer
    fa = re.search(r"Final Answer:\s*(.*)", text, re.DOTALL | re.IGNORECASE)
    if fa:
        return {"type": "final", "content": fa.group(1).strip()}

    # No structured output — treat as final answer
    return {"type": "final", "content": text}


# ---------------------------------------------------------------------------
# LangGraph state
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    steps: int


# ---------------------------------------------------------------------------
# Agent runner
# ---------------------------------------------------------------------------

def _build_llm(provider: str, model: str, ollama_url: str) -> Any:
    if provider == "groq":
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise RuntimeError("GROQ_API_KEY not set in environment")
        print(f"Using Groq: {model}")
        return ChatGroq(model=model, api_key=key, temperature=0)
    else:
        print(f"Using Ollama: {model}")
        return ChatOllama(model=model, base_url=ollama_url, temperature=0, num_ctx=8192)


async def run_agent(
    transport: str, host: str, port: int,
    provider: str, model: str, ollama_url: str,
    max_steps: int = 10, debug: bool = False
):
    llm = _build_llm(provider, model, ollama_url)

    if transport == "sse":
        ctx = _sse_session(host, port)
    else:
        ctx = _stdio_session()

    async with ctx as session:
        tools = await load_mcp_tools(session)
        tool_map = {t.name: t for t in tools}

        if debug:
            print(f"[debug] Loaded {len(tools)} tools: {list(tool_map.keys())}\n")

        tool_descriptions = _format_tool_descriptions(tools)
        system_prompt = REACT_SYSTEM.format(tool_descriptions=tool_descriptions)

        print(f"Trading Research Agent ready ({provider}: {model})")
        print("Type 'quit' / 'exit' to stop. Type 'tools' to list tools.\n")

        while True:
            try:
                user_input = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye.")
                break

            if not user_input:
                continue
            if user_input.lower() in ("quit", "exit"):
                print("Goodbye.")
                break
            if user_input.lower() == "tools":
                for t in tools:
                    print(f"  {t.name}: {t.description[:80]}")
                print()
                continue

            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_input),
            ]
            final_answer = None

            for step in range(max_steps):
                if debug:
                    print(f"[debug] step {step+1}")

                response = await llm.ainvoke(messages)
                text = response.content
                messages.append(AIMessage(content=text))

                if debug:
                    print(f"[debug] output:\n{text}\n")

                parsed = _parse_react_output(text)

                if parsed["type"] == "final":
                    final_answer = parsed["content"]
                    break

                if parsed["type"] == "tool_call":
                    tool_name = parsed["tool"]
                    tool_args  = parsed["args"]

                    if tool_name not in tool_map:
                        messages.append(HumanMessage(
                            content=f"Observation: Tool '{tool_name}' not found. "
                                    f"Available: {list(tool_map.keys())}"
                        ))
                        continue

                    print(f"  [tool: {tool_name}] calling...", flush=True)
                    try:
                        result = await tool_map[tool_name].ainvoke(tool_args)
                        result_str = json.dumps(result, default=str)
                        if len(result_str) > 3000:
                            result_str = result_str[:3000] + "... [truncated]"
                        messages.append(HumanMessage(content=f"Observation: {result_str}"))
                        print(f"  [tool: {tool_name}] done", flush=True)
                    except Exception as e:
                        messages.append(HumanMessage(content=f"Observation: Error: {e}"))
                        print(f"  [tool: {tool_name}] error: {e}", flush=True)

            print(f"\nAgent: {final_answer or '(max steps reached)'}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Trading Aggregator LangGraph Agent")
    parser.add_argument("--transport",  choices=["sse", "stdio"], default=DEFAULTS["transport"])
    parser.add_argument("--host",       default=DEFAULTS["host"])
    parser.add_argument("--port",       type=int, default=DEFAULTS["port"])
    parser.add_argument("--provider",   choices=["groq", "ollama"], default=DEFAULTS["provider"])
    parser.add_argument("--model",      default=None, help="Override model name")
    parser.add_argument("--ollama-url", default=DEFAULTS["ollama_url"])
    parser.add_argument("--max-steps",  type=int, default=DEFAULTS["max_steps"])
    parser.add_argument("--debug",      action="store_true")
    args = parser.parse_args()

    # Pick default model based on provider if not overridden
    if args.model is None:
        args.model = DEFAULTS["model"] if args.provider == "groq" else DEFAULTS["ollama_model"]

    asyncio.run(run_agent(
        transport=args.transport,
        host=args.host,
        port=args.port,
        provider=args.provider,
        model=args.model,
        ollama_url=args.ollama_url,
        max_steps=args.max_steps,
        debug=args.debug,
    ))


if __name__ == "__main__":
    main()
