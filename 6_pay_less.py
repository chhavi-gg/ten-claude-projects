"""Ask many questions about one long text, and pay less:  python 6_pay_less.py"""
import sys
from pathlib import Path

from helper import REAL, ask_full, run, text_of

QUESTIONS = ["Can a visitor take a headset home?", "How do I clean the lenses?", "What happens if I'm 12 days late?"]
PRACTICE = ["No. Visitors can only use one inside the library.", "Only with the dry cloth in the box. Never use alcohol wipes on the lenses.", "The deposit is kept, and you can't borrow again that term."]
EXAMPLE = [{"input_tokens": 20, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 0}] + [{"input_tokens": 20, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 1000}] * 2


def ask_about(text, question, practice):
    # The long part goes first and never changes. The mark says: remember everything up to here for about 5 minutes.
    system = [{"type": "text", "text": f"Answer in one or two sentences, only from this handbook.\n\n{text}", "cache_control": {"type": "ephemeral"}}]
    content, usage = ask_full(question, practice, system=system)
    return text_of(content), usage


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "data" / "handbook.md"
    text = path.read_text(encoding="utf-8")
    for question, practice, example in zip(QUESTIONS, PRACTICE, EXAMPLE):
        reply, usage = ask_about(text, question, practice)
        usage = usage or example
        print(f"{question}\n{reply}\n  tokens: {usage['input_tokens']} new, {usage['cache_creation_input_tokens']} saved for later, {usage['cache_read_input_tokens']} reused\n")
    print("Reused tokens cost a small part of the normal price. Saving them the first time costs a little extra." + ("" if REAL else "\n(The token counts are examples.)"))


if __name__ == "__main__":
    run(main)
