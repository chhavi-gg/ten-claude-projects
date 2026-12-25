"""Turn meeting notes into a task list:  python 2_meeting_tasks.py data/meeting.txt"""
import csv
import re
import sys
from pathlib import Path

from helper import ask_data, run, shape

TEXT = {"type": "string"}
PRACTICE = {"tasks": [{"task": "Charge and bring the twelve headsets", "owner": "Ben", "when": "Friday"},
                      {"task": "Send the invite", "owner": "Chen", "when": "Tonight"},
                      {"task": "Ask the college about parking", "owner": "", "when": ""}]}


def find_tasks(notes):
    task = shape(task=TEXT, owner={**TEXT, "description": "A name from the notes. Empty if nobody took it"}, when={**TEXT, "description": "As said in the notes. Empty if no date was given"})
    tasks = ask_data(f"List every task agreed in these notes. Don't guess an owner or a date.\n\n<notes>\n{notes}\n</notes>", PRACTICE, tasks={"type": "array", "items": task})["tasks"]
    people = re.search(r"^People:(.*)", notes, re.M)
    known = {name.strip().lower() for name in people[1].split(",")} if people else None
    for row in tasks:  # A task given to someone who wasn't there is a mistake, so leave it open.
        if known and row["owner"].lower() not in known:
            row["owner"] = ""
    return tasks


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "data" / "meeting.txt"
    tasks = find_tasks(path.read_text(encoding="utf-8"))
    for row in tasks:
        print(f"{row['owner'] or 'NOBODY YET':<12}{row['when'] or 'no date':<10}{row['task']}")
    with open("tasks.csv", "w", newline="", encoding="utf-8-sig") as file:
        csv.writer(file).writerows([["Task", "Owner", "When"], *([row["task"], row["owner"], row["when"]] for row in tasks)])
    print("\nSaved tasks.csv")


if __name__ == "__main__":
    run(main)
