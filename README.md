# Task & Notes AI Agent

A small command-line assistant that saves and lists tasks using OpenAI tool calling.

## Setup (Python 3.9 or newer)

```bash
cd task_notes_agent
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```

## Configuration (.env)

Use an OpenAI key:

```
OPENAI_API_KEY=your-openai-key
OPENAI_MODEL=gpt-4o-mini
```

Or a Gemini key, through Google's OpenAI-compatible API (same library):

```
GEMINI_API_KEY=your-gemini-key
GEMINI_MODEL=gemini-3.8-flash
```

If both keys are set, OpenAI is used. If a model is not available to your account,
change the model name. Never commit `.env`.

## Run

```bash
python main.py "Add a task to review my project at 4 PM and show my current tasks."
python main.py                     # interactive, type 'exit' to quit
python main.py --mock              # offline
```

## Architecture

| File | Job |
|---|---|
| `main.py` | Reads input, picks the model, prints the answer and trace |
| `agent.py` | Agent loop, system prompt, real and mock models |
| `tools.py` | `add_task`, `list_tasks`, tool schemas, safe execution |
| `storage.py` | Loads and saves `data/tasks.json` |
| `config.py` | Environment variables and limits |

## The agent loop

1. Send the system prompt and your request to the model, with the tool schemas.
2. If the reply has no tool calls, it is the final answer.
3. Otherwise run every requested tool, in order.
4. Add each result to the conversation, matched by `tool_call_id`.
5. Go back to step 1. The loop runs at most 4 times.

The model only names a tool and supplies arguments. Python runs it only if the name
is in `AVAILABLE_TOOLS`, so the model cannot execute arbitrary code.

## Execution trace

- `steps`: number of model calls attempted
- `tool_calls`: step, tool, arguments and result of each call
- `status`: `success`, `invalid_input`, `empty_reply`, `api_error` or `max_steps_reached`

`success` means the loop finished normally. Check each result's `ok` field to see
whether that tool worked.

## Sample output (mock mode, trace shortened)

```
$ python main.py --mock "Add a task to review my project at 4 PM and show my current tasks."
Mode: mock (offline)

Assistant: Saved: review my project at 4 PM
Your tasks:
  1. review my project at 4 PM

Execution trace:
{
  "steps": 2,
  "tool_calls": [
    {"step": 1, "tool": "add_task", "result": {"ok": true, "message": "Task saved."}},
    {"step": 1, "tool": "list_tasks", "result": {"ok": true, "tasks": ["..."]}}
  ],
  "status": "success"
}
```

A real model words its answer differently and may call the tools over two steps.

## Testing

### Offline mock mode

No key or internet needed. Use `--mock`, or set `MOCK_MODE=true`. Mock mode is also
used when no key is found (check the `Mode:` line).

| Try | Expect |
|---|---|
| `python main.py --mock "Remind me to call Sam"` | task saved |
| `python main.py --mock "show my tasks"` | task listed |
| `python main.py --mock "add a task"` | empty title rejected |
| `python main.py --mock ""` | asks you to type a request (interactive mode: press Enter) |
| put `{broken` in `data/tasks.json`, then list | read error, file left unchanged |

Reset the data by writing `[]` to `data/tasks.json`.

The mock only matches a few English phrases.

### API mode

Add a key to `.env`, then:

1. Run the example request. `Mode:` should show your provider, both tools should
   appear in the trace and `status` should be `success`.
2. Ask `What is a Python list?`. Expect `steps: 1` and no tool calls.
3. `api_error` means: check the key, model name, quota and internet connection.

## Limitations

- "4 PM" is stored as text only. No notification is sent.
- Each request is independent; the agent does not remember earlier chat.
- One user at a time: the JSON file has no locking.
