import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.capabilities import LocalWorkspace, WebFetch, WebSearch
from pydantic_ai.models.ollama import OllamaModel
from pydantic_ai.providers.ollama import OllamaProvider
from pydantic_ai_harness import Skills

from jarvis_tui.tools import TOOLS

# Charge .env à la racine du projet, puis celui du dossier courant si besoin.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")
load_dotenv()


def build_agent() -> Agent:
    modele = OllamaModel(
        os.getenv("LLM_MODEL", "qwen3:4b"),
        provider=OllamaProvider(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
        ),
    )
    instructions = os.getenv("JARVIS_INSTRUCTIONS", "").strip()
    return Agent(
        model=modele,
        instructions=instructions or None,
        capabilities=[
            LocalWorkspace("."),
            Skills(".agents/skills"),
            WebSearch(native=False, local="duckduckgo"),
            WebFetch(local=True),
        ],
        tools=TOOLS,
    )
