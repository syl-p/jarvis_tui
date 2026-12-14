from jarvis_tui.agent import build_agent
import logfire

logfire.configure()
logfire.instrument_pydantic_ai()

app = build_agent().to_web()
