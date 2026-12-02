from pathlib import Path
import asyncio
import os

from dotenv import load_dotenv
load_dotenv()                                   # read AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT from .env

from langchain.chat_models import init_chat_model
from langchain.mcp import MCPAdapter            # LangChain's MCP client (+ converter to LangChain tools)
from deepagents import create_deep_agent
from deepagents.backends import CompositeBackend, FilesystemBackend, StoreBackend
from deepagents.middleware.filesystem import FilesystemPermission
from langchain.agents.middleware import TodoListMiddleware
from langgraph.store.memory import InMemoryStore
from langgraph.checkpoint.memory import MemorySaver

from prompts import (
    SUPERVISOR_PROMPT,
    PETITION_DESCRIPTION, PETITION_PROMPT,
    INSTRUCTOR_DESCRIPTION, INSTRUCTOR_PROMPT,
    ACADEMIC_DESCRIPTION, ACADEMIC_PROMPT,
)
from tools import list_faculty

# ---------------------------------------------------------------- 1. the model
# Azure AI Foundry, through its OpenAI-compatible v1 endpoint. The key stays in .env.
# (The old Groq setup is kept in agent_groq.py.)
model = init_chat_model(
    "openai:gpt-5-mini",                                              # the Azure deployment name
    base_url=os.environ["AZURE_OPENAI_ENDPOINT"],                    # your Azure endpoint, from .env
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
)

# ------------------------------------------------- 2. where things live on disk
WORKSPACE = Path(__file__).parent / "workspace"
# campus_advisor\campus_advisor\agent.py  ->  campus_advisor\ro_mcp_server\server.py
MCP_SERVER = Path(__file__).parent.parent / "ro_mcp_server" / "server.py"


# ------------------------------------------------- 3. memory: one per student
def student_namespace(runtime):
    return ("memory", runtime.context["lums_id"])


backend = CompositeBackend(
    default=FilesystemBackend(root_dir=WORKSPACE, virtual_mode=True),   # everything else
    routes={"/memories/": StoreBackend(namespace=student_namespace)},   # memory only
)

# ------------------------------------------- 4. subagent with a LOCAL tool
petition = {
    "name": "petition",
    "description": PETITION_DESCRIPTION,
    "system_prompt": PETITION_PROMPT,
    "tools": [],              # only file tools, no inherited tools
    "skills": ["/skills"],    # subagents don't inherit skills
}

instructor_profile = {
    "name": "instructor_profile",
    "description": INSTRUCTOR_DESCRIPTION,
    "system_prompt": INSTRUCTOR_PROMPT,
    "tools": [list_faculty],                  # a normal Python function from tools.py
}


# ------------------------- 5. build everything that needs the MCP server
async def build_supervisor():
    # 5a. Connect to the MCP server and get its tools.
    #     Starts server.py as a subprocess (stdio) -> server reads the local memo file
    #     -> initialize -> tools/list -> 8 LangChain tools (stand-ins)
    mcp_tools = await MCPAdapter(MCP_SERVER).list_tools()
    print("MCP tools:", [t.name for t in mcp_tools])

    # 5b. Subagent with REMOTE tools (the stand-ins)
    academic_planning = {
        "name": "academic_planning",
        "description": ACADEMIC_DESCRIPTION,
        "system_prompt": ACADEMIC_PROMPT,
        "tools": mcp_tools,
    }

    # 5c. The supervisor, with its subagents
    return create_deep_agent(
        model=model,
        system_prompt=SUPERVISOR_PROMPT,
        backend=backend,
        subagents=[instructor_profile, academic_planning],
        middleware=[TodoListMiddleware()],
        store=InMemoryStore(),
        checkpointer=MemorySaver(),
        memory=["/memories/AGENTS.md"],
        permissions=[
            FilesystemPermission(operations=["write"], paths=["/rules/**", "/skills/**"], mode="deny"),
        ],
    )


# ------------------------------------------------- 6. ask questions (streamed)
def show(namespace, update):
    """Print one step of the run: who acted, which tool it called, what came back."""
    who = "subagent" if namespace else "supervisor"     # namespace is empty for the supervisor
    for node, value in update.items():
        if not isinstance(value, dict):
            continue
        for msg in value.get("messages", []):
            kind = type(msg).__name__
            if kind == "AIMessage" and msg.tool_calls:
                for call in msg.tool_calls:
                    print(f"  [{who}] calls {call['name']}({call['args']})")
            elif kind == "ToolMessage":
                text = msg.content if isinstance(msg.content, str) else " ".join(
                    part.get("text", "") for part in msg.content if isinstance(part, dict))
                print(f"  [{who}] {msg.name} returned: {text[:200].replace(chr(10), ' ')}")
            elif kind == "AIMessage" and msg.content:
                print(f"  [{who}] says: {str(msg.content)[:300]}")


async def main():
    supervisor = await build_supervisor()          # steps 5a-5c happen here, once

    questions = [
        "I have done ACCT 100 and ACCT 220 and I'm a Senior. Can I take ACCT 370?",
        "Can I repeat a course if I got a C-? How will it affect my CGPA?",
        # Opens Chrome on the RO portal; log in there. Comment this out to skip it.
        "Please get the latest Fall 2026 Course Memo from the RO portal, then tell me if ACCT 370 is offered.",
    ]
    for q in questions:
        print("\nQ:", q)
        final = None
        # astream = ainvoke, but gives each step as it happens.
        # subgraphs=True also shows the steps inside the subagent.
        async for namespace, update in supervisor.astream(
            {"messages": [{"role": "user", "content": q}]},
            config={"configurable": {"thread_id": q}},
            context={"lums_id": "00000000"},  # demo student ID (memory is saved per ID)
            stream_mode="updates",
            subgraphs=True,
        ):
            show(namespace, update)
            if not namespace:                      # remember the supervisor's latest message
                for value in update.values():
                    if isinstance(value, dict) and value.get("messages"):
                        final = value["messages"][-1]
        print("A:", final.content if final else "(no answer)")


# ------------------------------------------------- 7. start
if __name__ == "__main__":
    asyncio.run(main())                            # start Python's async loop and run main()
