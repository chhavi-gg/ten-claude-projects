"""Turn a difficult letter into plain words:  python 1_plain_words.py data/letter.txt"""
import sys
from pathlib import Path

from helper import ask, run

RULES = """Rewrite the letter in plain words for a busy person. Use this order:
What it says, in two sentences.
What you must do, and by when.
What happens if you do nothing.
Keep every date and amount exactly as written. If something is unclear, say so instead of guessing."""
PRACTICE = """What it says: your rent goes up by 8%, from Rs 20,000 to Rs 21,600 a month, from 1 March 2027.
What you must do: if you don't want to stay at the new rent, tell the owner in writing by 31 January 2027.
If you do nothing: you stay for another eleven months at the new rent."""


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "data" / "letter.txt"
    letter = path.read_text(encoding="utf-8")
    # The tags show where the letter starts and ends. show prints each piece as it arrives.
    ask(f"<letter>\n{letter}\n</letter>", PRACTICE, system=RULES, show=lambda piece: print(piece, end="", flush=True))
    print("\n\nThis helps you read it. It isn't legal advice.")


if __name__ == "__main__":
    run(main)
