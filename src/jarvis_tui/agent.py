import os
from pathlib import Path

from dotenv import load_dotenv
from jarvis_tui.mail import MAIL_TOOLS
from pydantic_ai import Agent
from pydantic_ai.capabilities import LocalWorkspace, WebFetch, WebSearch
from pydantic_ai.models.ollama import OllamaModel
from pydantic_ai.providers.ollama import OllamaProvider
from pydantic_ai_harness import FileSystem, Skills, SubAgent, SubAgents

from jarvis_tui.tools import (
    TOOLS,
    add_task,
    list_notes,
    list_tasks,
    write_note,
)

# Charge .env à la racine du projet, puis celui du dossier courant si besoin.
project_root = Path(__file__).resolve().parents[2]
load_dotenv(project_root / ".env")
load_dotenv()
model = OllamaModel(
    os.getenv("LLM_MODEL", "qwen3:4b"),
    provider=OllamaProvider(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
    ),
)

reader_agent = Agent(
    model=model,
    name="lecteur",
    description="Use for any question about the content of JARVIS's notes or tasks. Finds and reads them.",
    instructions=(
        "Use FileSystem tools to read/search files in the workspace (notes/ and tasks.md). "
        "Use list_notes to list recent notes by date, and list_tasks/add_task for tasks. "
        "Answer only from those sources. Cite file paths."
    ),
    capabilities=[
        LocalWorkspace(project_root / "workspace"),
        FileSystem(read_only=True),
    ],
    tools=[list_notes, list_tasks, add_task],
)
writter_agent = Agent(
    model=model,
    name="synthetiseur",
    description="Writes a Markdown document and saves it.",
    instructions="Produce concise Markdown, then save it.",
    tools=[write_note],
)


def build_agent() -> Agent:
    instructions = os.getenv("JARVIS_INSTRUCTIONS", "").strip()
    return Agent(
        model=model,
        instructions=instructions or None,
        capabilities=[
            LocalWorkspace(project_root / "workspace"),
            Skills(project_root / ".agents/skills"),
            WebSearch(native=False, local="duckduckgo"),
            WebFetch(local=True),
            SubAgents(
                agents=[
                    SubAgent(
                        reader_agent,
                        description="Use for ANY question about notes or tasks (search, list, read, add). Always delegate these.",
                    ),
                    SubAgent(
                        writter_agent,
                        description="Use to draft and save a Markdown document from gathered information.",
                    ),
                ],
                max_depth=2,
                forward_usage=True,
            ),
        ],
        tools=[*TOOLS, *MAIL_TOOLS],
    )
