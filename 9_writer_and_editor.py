"""One writes, one checks, until it's good:  python 9_writer_and_editor.py "a Wednesday workshop on headsets" """
import sys

from helper import ask, ask_data, run, text_of

WORDS, ROUNDS = 45, 3
CHECKS = {"clear": "A stranger knows what it is and who it's for", "action": "It says exactly what to do next", "honest": "No claim goes beyond the facts given"}
FACTS = "A free workshop every Wednesday at 4, 90 minutes, 12 places, headsets provided, beginners welcome. Sign up at the desk by Tuesday evening."
PRACTICE = [("The best headset workshop in the world! Come along on Wednesday.", {"clear": True, "action": False, "honest": False, "fix": "Drop 'best in the world'. Say how to sign up."}),
            ("New to headsets? Join our free workshop, every Wednesday at 4. We lend you the headset. There are 12 places, so sign up at the desk by Tuesday evening.", {"clear": True, "action": True, "honest": True, "fix": ""})]


def check(draft, facts, practice):
    """A fresh pair of eyes: this request sees the draft and the facts, not how the writer got there."""
    yes = {"type": "boolean"}
    marks = ask_data(f"You are a strict editor. Mark this notice.\n{CHECKS}\n\nFacts: {facts}\n\nNotice: {draft}", practice, **{name: yes for name in CHECKS}, fix={"type": "string", "description": "What to change. Empty if nothing"})
    failed = [name for name in CHECKS if not marks[name]]
    count = len(draft.split())
    if count > WORDS:  # Counting is a job for code.
        failed.append("short")
        marks["fix"] += f" Cut it from {count} to {WORDS} words."
    return failed, marks["fix"].strip()


def improve(facts, show=lambda line: None):
    prompt, best = f"Write a notice of at most {WORDS} words from these facts. Reply with the notice only.\n\n{facts}", None
    for turn in range(ROUNDS):
        example, marks = PRACTICE[min(turn, 1)]
        draft = text_of(ask(prompt, example)).strip()
        failed, fix = check(draft, facts, marks)
        show(f"Round {turn + 1}: {draft}\n  -> {'passed everything' if not failed else 'failed: ' + ', '.join(failed) + '. ' + fix}\n")
        if best is None or len(failed) < best[0]:
            best = len(failed), draft
        if not failed:
            break
        prompt = f"Improve this notice. At most {WORDS} words. Reply with the notice only.\n\nFacts: {facts}\n\nNotice: {draft}\n\nEditor: {fix}"
    return best  # The best one, which isn't always the last one.


def main():
    failed, draft = improve(sys.argv[1] if len(sys.argv) > 1 else FACTS, print)
    print(("Ready:\n" if not failed else f"Best try, with {failed} still to fix:\n") + draft)


if __name__ == "__main__":
    run(main)
