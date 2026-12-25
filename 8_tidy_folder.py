"""An agent that tidies a folder, and asks before each move:  python 8_tidy_folder.py my-folder"""
import json
import sys
from pathlib import Path

from helper import ask, call, run, shape, text_of

RULES = "You tidy a folder. Look at the files first, then move each one into a clearly named subfolder, such as photos or bills. Leave a file where it is if you aren't sure. End with one sentence about what you did."
TEXT, LIMIT = {"type": "string"}, 12
MESS = ["electricity-bill-nov.pdf", "IMG_2041.jpg", "IMG_2042.jpg", "rent-receipt.pdf", "todo.txt"]


def inside(folder, name):
    """Turns a name into a path, and refuses anything outside the folder, such as ../secrets."""
    path = (folder / name).resolve()
    if folder.resolve() not in path.parents:
        raise ValueError("That is outside the folder")
    return path


def list_files(folder):
    return [path.name for path in sorted(folder.iterdir()) if path.is_file()]


def move_file(folder, name, subfolder):
    start, end = inside(folder, name), inside(folder, f"{subfolder}/{Path(name).name}")
    if not start.is_file():
        raise ValueError("There is no such file")
    if end.exists():
        raise ValueError("A file with that name is already there")  # Never write over a file.
    end.parent.mkdir(parents=True, exist_ok=True)
    start.rename(end)
    return f"Moved to {subfolder}/"


TOOLS = {"list_files": list_files, "move_file": move_file}
ASK_FIRST = {"move_file"}
SPECS = [{"name": "list_files", "description": "Names of the files in the folder.", "strict": True, "eager_input_streaming": True, "input_schema": shape()},
         {"name": "move_file", "description": "Moves one file into a subfolder.", "strict": True, "eager_input_streaming": True, "input_schema": shape(name=TEXT, subfolder=TEXT)}]


def practice(history):
    """Plays the agent, using the real results."""
    results = [block for turn in history if turn["role"] == "user" and isinstance(turn["content"], list) for block in turn["content"]]
    if not results:
        return call("list_files")
    if len(results) == 1:
        kinds = {".pdf": "bills", ".jpg": "photos", ".txt": "notes"}
        moves = [call("move_file", name=name, subfolder=kinds[Path(name).suffix])[0] for name in json.loads(results[0]["content"]) if Path(name).suffix in kinds]
        return [{**move, "id": f"practice-{n}"} for n, move in enumerate(moves)] or "There's nothing to tidy."
    moved = sum("is_error" not in result for result in results[1:])
    return f"I moved {moved} of {len(results) - 1} files."


def use(folder, block, allow):
    """Returns a result and whether it went wrong. Claude reads both and can try something else."""
    name, values = block["name"], block["input"]
    if name not in TOOLS:
        return "There is no such tool", True
    if name in ASK_FIRST and not allow(values):
        return "The person said no. Leave this file.", True
    try:
        return TOOLS[name](folder, **values), False
    except (ValueError, OSError, TypeError) as problem:
        return str(problem), True


def agent(folder, allow, show=lambda line: None):
    history = [{"role": "user", "content": "Please tidy this folder."}]
    for _ in range(LIMIT):
        content = ask(history, practice(history), tools=SPECS, system=RULES, effort="medium")
        history.append({"role": "assistant", "content": content})
        requests = [block for block in content if block["type"] == "tool_use"]
        if not requests:
            return text_of(content)
        results = []
        for block in requests:
            result, wrong = use(folder, block, allow)
            show(f"  {block['name']}({', '.join(map(str, block['input'].values()))}) -> {result}")
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": result if isinstance(result, str) else json.dumps(result), **({"is_error": True} if wrong else {})})
        history.append({"role": "user", "content": results})  # All results together, in one message.
    return "I stopped because it was taking too many steps."


def permission(values):
    try:
        return input(f"  Move {values.get('name')} to {values.get('subfolder')}/? (y/n) ").strip().lower() == "y"
    except EOFError:
        return False


def main():
    if len(sys.argv) > 1:
        folder = Path(sys.argv[1])
        if not folder.is_dir():
            sys.exit(f"Can't find the folder {folder}")
    else:
        folder = Path("messy-folder")
        folder.mkdir(exist_ok=True)
        for name in MESS:
            (folder / name).touch()
        print("Made messy-folder with five empty files to practise on.\n")
    print("\n" + agent(folder, permission, print))


if __name__ == "__main__":
    run(main)
