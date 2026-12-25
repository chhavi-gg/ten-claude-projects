"""Do a big job overnight at half price:  python 7_half_price.py data/products.csv, then run it again later"""
import csv
import json
import sys
from pathlib import Path

from helper import MODEL, REAL, run, say, text_of

if REAL:
    from helper import client

TICKET = Path("batch.json")  # Remembers the job, so you can close the window and come back.


def request(number, row):
    return {"custom_id": f"row-{number}", "params": {"model": MODEL, "max_tokens": 16000, "output_config": {"effort": "low"},
            "messages": [{"role": "user", "content": f"Write one sentence of at most 25 words to sell this. Use only these facts.\nName: {row['name']}\nFacts: {row['facts']}"}]}}


def send(rows):
    batch = client.messages.batches.create(requests=[request(number, row) for number, row in enumerate(rows)])
    TICKET.write_text(json.dumps({"id": batch.id, "rows": rows}), encoding="utf-8")


def collect(ticket):
    """Returns the finished texts, or None while Claude is still working."""
    if client.messages.batches.retrieve(ticket["id"]).processing_status != "ended":
        return None
    texts = {}
    for item in client.messages.batches.results(ticket["id"]):  # They come back in any order, so go by custom_id.
        good = item.result.type == "succeeded" and item.result.message.stop_reason == "end_turn"
        texts[item.custom_id] = text_of(item.result.message.to_dict()["content"]) if good else "FAILED: send this one again"
    return [texts.get(f"row-{number}", "FAILED: no answer") for number in range(len(ticket["rows"]))]


def save(rows, texts):
    with open("descriptions.csv", "w", newline="", encoding="utf-8-sig") as file:
        csv.writer(file).writerows([["Name", "Description"], *([row["name"], text] for row, text in zip(rows, texts))])
    for row, text in zip(rows, texts):
        print(f"{row['name']}: {text}")
    print("\nSaved descriptions.csv")


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "data" / "products.csv"
    if not REAL:
        with open(path, newline="", encoding="utf-8-sig") as file:
            rows = list(csv.DictReader(file))
        return save(rows, [text_of(say(f"(example) {row['name']}: {row['facts']}.")) for row in rows])
    if not TICKET.exists():
        with open(path, newline="", encoding="utf-8-sig") as file:
            send(list(csv.DictReader(file)))
        return print("Sent. Most jobs finish within an hour. Run this again to collect them.")
    ticket = json.loads(TICKET.read_text(encoding="utf-8"))
    texts = collect(ticket)
    if texts is None:
        return print("Still working. Try again in a few minutes.")
    save(ticket["rows"], texts)
    TICKET.unlink()


if __name__ == "__main__":
    run(main)
