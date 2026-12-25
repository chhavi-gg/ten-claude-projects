"""One place that talks to Claude. Without a key, it uses the practice replies in each project."""
import json
import os
import sys

MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-6")
REAL = any(os.environ.get(name) for name in ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"])
REASONS = {"max_tokens": "The answer was too long and got cut off.", "refusal": "Claude said no to this one.",
           "schema_enforcement_failed": "The data came back in the wrong shape. Run it again."}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # So ₹ and emoji also work when you save the output to a file on Windows.

if REAL:
    try:
        import anthropic
        from anthropic import beta_tool
    except ImportError:
        sys.exit("First run: python -m pip install anthropic")
    client = anthropic.Anthropic()  # Finds your key by itself, and tries again if the network blips.
else:
    print("Practice mode: these replies are examples. Set ANTHROPIC_API_KEY to talk to Claude.\n", file=sys.stderr)

    def beta_tool(function):
        return function


class Stopped(Exception):
    """Claude didn't finish a usable answer."""


def say(text):
    """A practice reply, in the same shape as a real one."""
    return [{"type": "text", "text": text}]


def call(name, /, **values):
    """A practice request to use a tool, in the same shape as a real one."""
    return [{"type": "tool_use", "id": f"practice-{name}", "name": name, "input": values}]


def settings(effort):
    # If the first model declines a request, fallbacks lets another one try. You pay for the one that answers.
    return {"model": MODEL, "max_tokens": 16000, "output_config": {"effort": effort}, "betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}


def finished(reason):
    if reason not in ("end_turn", "tool_use"):
        raise Stopped(REASONS.get(reason, f"Claude stopped early ({reason})."))


def ask_full(messages, practice, effort="low", show=None, shape=None, **more):
    """Send one request. Returns what Claude said and did, and the tokens you pay for."""
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    if not REAL:
        content = practice if isinstance(practice, list) else say(practice)
        if show:
            show(text_of(content))
        return content, {}
    request = {**settings(effort), "messages": messages, **more}
    if shape:
        request["output_config"] = {"effort": effort, "format": {"type": "json_schema", "schema": shape}}
    with client.beta.messages.stream(**request) as stream:
        for piece in stream.text_stream:
            if show:
                show(piece)
        reply = stream.get_final_message()
    finished(reply.stop_reason)
    # Keep every block, thinking included. Claude needs them back unchanged on the next turn.
    return [{k: v for k, v in block.items() if k != "parsed_output"} for block in reply.to_dict()["content"]], reply.usage.to_dict()


def ask(messages, practice, **more):
    return ask_full(messages, practice, **more)[0]


def text_of(content):
    return "".join(block["text"] for block in content if block["type"] == "text")


def ask_data(messages, practice, **fields):
    """Ask for data in a fixed shape instead of free text."""
    return json.loads(text_of(ask(messages, json.dumps(practice), shape=shape(**fields))))


def shape(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def run_tools(question, tools, practice, system):
    """The SDK's tool runner: Claude asks for a tool, your function runs, and this repeats until Claude is done."""
    if not REAL:
        return practice(*tools)
    runner = client.beta.messages.tool_runner(**settings("low"), system=system, tools=tools, messages=[{"role": "user", "content": question}], max_iterations=8)
    last = runner.until_done()
    finished(last.stop_reason)
    return text_of(last.to_dict()["content"])


def friendly(problem):
    """Turns a problem into one clear line, or None if it isn't one we know."""
    if isinstance(problem, Stopped):
        return str(problem)
    if REAL and isinstance(problem, anthropic.RateLimitError):
        return "You've hit a limit. Wait a minute and try again."
    if REAL and isinstance(problem, anthropic.APIStatusError):
        return f"Claude's API said no ({problem.status_code}): {problem.message}"
    if REAL and isinstance(problem, anthropic.APIConnectionError):
        return "Couldn't reach Claude. Check your internet."


def run(main):
    try:
        main()
    except KeyboardInterrupt:
        print()
    except Exception as problem:
        line = friendly(problem)
        if not line:
            raise
        sys.exit(line)
