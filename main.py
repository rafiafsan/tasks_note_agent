"""Command-line entry point.

python main.py                      interactive chat
python main.py "show my tasks"      one request
python main.py --mock               offline mode, no API key needed
"""
import argparse
import json

import config
from agent import MockLLM, OpenAILLM, run_agent


def create_llm(force_mock):
    """Choose the real or mock model and describe the choice."""
    if force_mock or config.mock_mode_requested():
        return MockLLM(), "mock (offline)"
    settings = config.get_llm_settings()
    if settings is None:
        return MockLLM(), "mock (no API key found)"
    return OpenAILLM(settings), f"{settings['provider']} ({settings['model']})"


def show(output):
    print(f"\nAssistant: {output['answer']}")
    print("\nExecution trace:")
    print(json.dumps(output["trace"], indent=2, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="Task & Notes AI Agent")
    parser.add_argument("prompt", nargs="*", help="request to run once")
    parser.add_argument("--mock", action="store_true", help="run offline without an API key")
    args = parser.parse_args()

    try:
        llm, mode = create_llm(args.mock)
    except ImportError:
        raise SystemExit("Missing packages. Run: pip install -r requirements.txt")
    print(f"Mode: {mode}")

    if args.prompt:
        show(run_agent(" ".join(args.prompt), llm))
        return

    print("Type a request, or 'exit' to quit. Each request is handled on its own.")
    while True:
        try:
            prompt = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if prompt.strip().lower() in ("exit", "quit"):
            break
        show(run_agent(prompt, llm))


if __name__ == "__main__":
    main()
