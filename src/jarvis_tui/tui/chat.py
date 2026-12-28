import asyncio
from contextlib import suppress
import logging
from pathlib import Path

import logfire
from pydantic_ai import (
    PartStartEvent,
    TextPart,
    PartDeltaEvent,
    TextPartDelta,
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    AgentRunResultEvent,
    ThinkingPart,
    ThinkingPartDelta,
    PartEndEvent,
)
from textual import on, work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll, Horizontal
from textual.widgets import Collapsible, Header, Input, Static, Footer, Markdown, DirectoryTree

from jarvis_tui.agent import build_agent
from jarvis_tui.tui.document_screen import DocumentScreen
from jarvis_tui.tui.sidebar import Sidebar


class ChatApp(App):
    TITLE = "JARVIS"
    SUB_TITLE = "Ton assistant créatif."
    BINDINGS = [
        ("ctrl+q", "quit", "Quitter"),
        ("escape", "cancel", "Annuler"),
        ("ctrl+l", "reset", "Nouvelle conversation"),
        ("ctrl+r", "dayli", "Revue du jour"),
        ("ctrl+t", "mails", "Mails non lus")
    ]

    CSS = """
    Screen { layout: vertical; }
    #chat { width: 2fr; }
    #documents { width: 1fr; border-left: solid $primary; }
    #conversation {
        height: 1fr;
        padding: 0 1;
    }
    .message {
        padding: 0 1;
    }
    .thinking {
        margin: 0 2;
        background: transparent;
        border-top: none;
    }
    .thinking CollapsibleTitle {
        color: $text-muted;
        text-style: italic;
    }
    .thinking Markdown {
        color: $text-muted;
        text-style: italic;
    }
    .tool {
        margin: 0 2 1 2;
        background: transparent;
        border-top: none;
    }
    .tool CollapsibleTitle {
        color: $text-muted;
    }
    .tool Markdown {
        color: $text-muted;
    }
    .message.agent {
        background: $secondary 15%;
        padding: 0 1;
        margin: 1 12 1 0;
    }
    .message.user {
        background: $primary 15%;
        padding: 0 1;
        margin: 1 0 1 12;
    }
    .message.error {
        background: $error 15%;
    }
    .loading { color: $text 60%; }
    #status {
        height: auto;
        min-height: 1;
        padding: 0 2;
        color: $text-muted;
        text-style: italic;
    }
    """

    def __init__(self) -> None:
        super().__init__()
        self.agent = build_agent()
        self.history = []
        self._worker = None

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal():
            with VerticalScroll(id="chat"):
                yield VerticalScroll(id="conversation")
                yield Static(id="status")
                yield Input(placeholder="Écrivez votre message…", id="prompt")
            yield Sidebar("workspace", id="documents")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#prompt", Input).focus()

    def action_cancel(self) -> None:
        if self._worker is not None and self._worker.is_running:
            self._worker.cancel()

    def action_reset(self) -> None:
        if self._worker is not None and self._worker.is_running:
            self._worker.cancel()

        conversation = self.query_one("#conversation", VerticalScroll)
        conversation.remove_children()

        self.history = []
        self.sub_title = "Ton assistant créatif."

    def action_mails(self) -> None:
        prompt_text = (
            "Fais la revue des mails non lus : liste-les, lis ceux qui semblent demander "
            "une action, puis rédige un résumé concis avec les actions à entreprendre. "
            "Ne marque aucun mail comme lu."
        )
        self.show_message(prompt_text, classes="user")
        self._worker = self.get_response(prompt_text)

    def action_dayli(self) -> None:
        prompt_text = (
            "Fais la revue du jour : charge d'abord le skill `revue-du-jour` via "
            "`load_capability`, puis suis exactement sa structure en collectant les notes "
            "d'aujourd'hui, les tâches ouvertes et les mails non lus, et enregistre le rapport."
        )
        self.show_message(prompt_text, classes="user")
        self._worker = self.get_response(prompt_text)

    @on(Input.Submitted, "#prompt")
    def send_message(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        if not text:
            return
        event.input.value = ""
        self.show_message(text, classes="user")
        self._worker = self.get_response(text)

    def show_message(
        self, text: str, with_markdown: bool = False, classes: str = ""
    ) -> None:
        conversation = self.query_one("#conversation", VerticalScroll)

        if with_markdown:
            conversation.mount(Markdown(text, classes=classes))
        else:
            conversation.mount(Static(text, classes=f"message {classes}"))
        conversation.anchor()

    @work(exclusive=True)
    async def get_response(self, text: str) -> None:
        prompt = self.query_one("#prompt", Input)
        status = self.query_one("#status", Static)
        status.content = "◌  En cours…"
        conversation = self.query_one("#conversation", VerticalScroll)
        prompt.disabled = True
        response = Markdown(classes="message agent")
        await conversation.mount(response)

        conversation.anchor()

        flux = Markdown.get_stream(response)
        flux_thinking = None
        think_box = None
        try:
            async with self.agent.run_stream_events(
                text, message_history=self.history
            ) as stream:
                async for event in stream:
                    match event:
                        # THINKING
                        case PartStartEvent(part=ThinkingPart(content=txt)):
                            status.content = "◌  Réflexion en cours…"

                            # Mount think box
                            think_box = Collapsible(
                                title="💭 Réflexion…", collapsed=True, classes="thinking"
                            )
                            thinking = Markdown()
                            await conversation.mount(think_box, before=response)
                            await think_box.query_one(Collapsible.Contents).mount(thinking)
                            flux_thinking = Markdown.get_stream(thinking)

                            if txt:
                                await flux_thinking.write(txt)
                        case PartDeltaEvent(
                            delta=ThinkingPartDelta(content_delta=txt)
                        ) if txt and flux_thinking:
                            await flux_thinking.write(txt)
                        case PartEndEvent(part=ThinkingPart()) if flux_thinking:
                            with suppress(asyncio.CancelledError):
                                await flux_thinking.stop()
                            status.content = ""
                            flux_thinking = None

                        # WRITING...
                        case PartStartEvent(part=TextPart(content=txt)) if txt:
                            status.content = "◌  Réponse en cours…"
                            await flux.write(txt)
                        case PartDeltaEvent(delta=TextPartDelta(content_delta=txt)) if (
                            txt
                        ):
                            await flux.write(txt)

                        # TOOLING
                        case FunctionToolCallEvent(part=part):
                            status.content = "◌  Appel d’un outil…"
                            # await flux.write(f"\n\n> 🔧 `{part.tool_name}`\n\n")
                        case FunctionToolResultEvent(part=part):
                            output = str(part.content).strip()

                            # Mount tool result box
                            tool_result_box = Collapsible(
                            Markdown(output),
                                title=f"🔧 {part.tool_name}",
                                collapsed=True,
                                classes="tool",
                            )
                            await conversation.mount(tool_result_box, before=response)

                            if part.tool_name in {"write_note"}:
                                path = Path(str(part.content))
                                if path.exists() and path.suffix == ".md":
                                    await self.push_screen(DocumentScreen(path))
                                    await self.query_one(
                                        "#documents", DirectoryTree
                                    ).reload()
                                else:
                                    self.notify(
                                        "La note n'a pas été créée.", severity="warning"
                                    )

                        # Ending
                        case AgentRunResultEvent(result=result):
                            self.history = result.all_messages()
                            self.sub_title = f"Tokens: {result.usage.total_tokens}"
        except asyncio.CancelledError:
            raise
        except Exception as error:
            self.show_message(f"⚠️ {error}", classes="error")
        finally:
            with suppress(asyncio.CancelledError):
                await flux.stop()
            if flux_thinking:
                with suppress(asyncio.CancelledError):
                    await flux_thinking.stop()

            # Update widget states
            prompt.disabled = False
            prompt.focus()
            conversation.anchor()
            status.content = ""


app = ChatApp()

if __name__ == "__main__":
    logfire.configure()
    logfire.instrument_pydantic_ai()
    logging.basicConfig(filename=".assistant.log", level=logging.INFO)
    app.run()
