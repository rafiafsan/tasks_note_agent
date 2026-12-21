"""The agent loop, plus the real and mock language models."""
import json
import re

import config
from tools import TOOL_SCHEMAS, execute_tool

SYSTEM_PROMPT = """You are a helpful Task & Notes assistant.
- Use add_task when the user wants to save a task, note or reminder.
- Use list_tasks when the user wants to see their tasks or notes.
- If the user asks for both, add the task before listing.
- Answer general questions directly, without tools.
- You can only store reminders. You cannot send notifications, so never promise one.
- Only report what the tool results show. If a tool failed, say so."""


class OpenAILLM:
    """Talks to the real API using the OpenAI library."""

    def __init__(self, settings):
        from openai import OpenAI  # imported here so mock mode works without it
        self.client = OpenAI(api_key=settings["api_key"], base_url=settings["base_url"],
                             timeout=30, max_retries=2)
        self.model = settings["model"]

    def complete(self, messages):
        """Return the assistant message as a dictionary."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=TOOL_SCHEMAS,
            temperature=config.TEMPERATURE,
        )
        # Keep every field: some models attach extra data they need sent back.
        message = response.choices[0].message.model_dump(exclude_none=True)
        message.pop("annotations", None)  # output-only field
        return message


class MockLLM:
    """A rule-based stand-in for offline testing. It only knows a few phrases."""

    ADD_PATTERN = re.compile(
        r"(?:add (?:a )?(?:new )?(?:task|note)(?: to)?|remind me to|note down)\b:?\s*"
        r"(.*?)(?=\s*(?:,|\band\b)\s*(?:then\s+)?(?:show|list)\b|[.!]*$)",
        re.IGNORECASE)
    LIST_PATTERN = re.compile(
        r"\b(?:show|list)\b.*\b(?:tasks?|notes?)\b|\bwhat are my (?:tasks|notes)\b",
        re.IGNORECASE)

    def complete(self, messages):
        results = [json.loads(m["content"]) for m in messages if m["role"] == "tool"]
        if results:
            return {"role": "assistant", "content": self._summarize(results)}

        prompt = messages[-1]["content"]
        requests = []
        add = self.ADD_PATTERN.search(prompt)
        if add:
            requests.append(("add_task", {"title": add.group(1).strip(" \"'")}))
            prompt = prompt[:add.start()] + prompt[add.end():]
        if self.LIST_PATTERN.search(prompt):
            requests.append(("list_tasks", {}))

        if not requests:
            return {"role": "assistant", "content":
                    "Mock mode can only add and list tasks. Use an API key for other questions."}

        return {"role": "assistant", "tool_calls": [
            {"id": f"mock_call_{number}", "type": "function",
             "function": {"name": name, "arguments": json.dumps(arguments)}}
            for number, (name, arguments) in enumerate(requests, start=1)]}

    def _summarize(self, results):
        lines = []
        for result in results:
            if not result["ok"]:
                lines.append(f"Error: {result['error']}")
            elif "task" in result:
                lines.append(f"Saved: {result['task']['title']}")
            elif result["tasks"]:
                lines.append("Your tasks:")
                lines += [f"  {n}. {t['title']}" for n, t in enumerate(result["tasks"], 1)]
            else:
                lines.append(result["message"])
        return "\n".join(lines)


def run_agent(user_prompt, llm, max_steps=config.MAX_STEPS):
    """Answer one user prompt.

    Returns {"answer": str, "trace": {"steps", "tool_calls", "status"}}.
    """
    trace = {"steps": 0, "tool_calls": [], "status": "success"}

    def finish(answer, status="success"):
        trace["status"] = status
        return {"answer": answer, "trace": trace}

    if not user_prompt or not user_prompt.strip():
        return finish("Please type a request, for example: show my tasks", "invalid_input")

    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt.strip()}]

    for step in range(1, max_steps + 1):
        trace["steps"] = step

        # 1. Ask the LLM what to do.
        try:
            reply = llm.complete(messages)
        except Exception as error:  # network problem, bad key, rate limit, ...
            return finish(f"Could not reach the model ({type(error).__name__}: {error})",
                          "api_error")
        messages.append(reply)

        # 2. No tool requested means this is the final answer.
        tool_calls = reply.get("tool_calls")
        if not tool_calls:
            return finish(reply.get("content") or "The model returned an empty reply.",
                          "success" if reply.get("content") else "empty_reply")

        # 3. Run EVERY requested tool and send each result back.
        for call in tool_calls:
            name = call["function"]["name"]
            arguments = call["function"]["arguments"]
            result = execute_tool(name, arguments)
            trace["tool_calls"].append(
                {"step": step, "tool": name, "arguments": arguments, "result": result})
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result)})

    return finish(f"I stopped after {max_steps} steps without a final answer. "
                  "Check the trace to see what was done.", "max_steps_reached")
