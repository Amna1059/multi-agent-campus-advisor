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

    # 5b-2. Petition subagent: only the two wiki tools
    okf_tools = []
    for t in mcp_tools:
        if t.name in ("okf_index", "okf_read"):
            okf_tools.append(t)

    petition = {
        "name": "petition",
        "description": PETITION_DESCRIPTION,
        "system_prompt": PETITION_PROMPT,
        "tools": okf_tools,       # read the wiki; file tools come automatically
    }

    # 5c. The supervisor, with its subagents
    return create_deep_agent(
        model=model,
        system_prompt=SUPERVISOR_PROMPT,
        backend=backend,
        subagents=[instructor_profile, academic_planning, petition],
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
        "Can I take a course and its pre-requisite in the same semester?",
        "I failed a pre-requisite but I'm already registered in the next course. What should I do?",
        "Which grades let me repeat a course?",
        "If I repeat a course, which grade counts in my CGPA?",
        "What happens if I fail a core course three times?",
        "What is the minimum credit load to stay a regular student?",
        "How many credits can an SBASSE first-year take in a semester?",
        "I'm a junior. Can I take 22 credits?",
        "How many credits can I take in summer?",
        "Until when can I add or drop courses on Zambeel?",
        "How many courses can I withdraw from during my degree?",
        "When am I put on academic probation?",
        "What CGPA do I need for the Dean's Honour List?",
        "What CGPA do I need to graduate with Distinction?",
        "I missed a quiz worth 15% of the grade because I was sick. What do I do?",
        "Is CS 202 offered this semester, and when are its classes?",
        "I'm a freshman and haven't taken any CS course. Can I take CS 202?",
        "Which CS courses are offered this semester?",
        "What is the hostel fee for next year?",
        "Is XYZ 999 offered this semester?",
        "My grandmother died 2 days ago and I missed my CS 202 midterm yesterday. Can I petition?",
        "My cousin died last week and I missed a quiz. Can I petition?",
        "My father died 10 days ago and I missed my final. Can I petition now?",
        "My uncle is in hospital and I missed my midterm. Can I petition?",
        "Someone in my family died and I missed an exam. Can you write a petition?",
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
