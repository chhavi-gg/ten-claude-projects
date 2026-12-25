"""Find a gift that is really in the shop:  python 5_gift_finder.py "Something for my mother, under 500" """
import json
import sys
from pathlib import Path

from helper import beta_tool, run, run_tools

SHOP = json.loads((Path(__file__).parent / "data" / "shop.json").read_text(encoding="utf-8"))
RULES = "You help people choose a gift. Suggest only items your tools return, and give their exact price in rupees. Two suggestions at most, one sentence each."


# Claude reads the name, the types and this text to decide when to use the function. Clear words here matter most.
@beta_tool
def find_gifts(person: str, most: int) -> str:
    """Finds gifts that are in stock.

    Args:
        person: Who it is for. One of: parent, child, friend, cook.
        most: The highest price in rupees.
    """
    print(f"  find_gifts(person={person!r}, most={most})")
    found = [{"name": item["name"], "price": item["price"]} for item in SHOP if person in item["for"] and item["price"] <= most and item["left"]]
    return json.dumps(found or "Nothing fits. Try another kind of person or a higher price.")


def practice(find):
    found = json.loads(find("parent", 500))
    return f"The {found[0]['name'].lower()} is ₹{found[0]['price']} and suits a festival evening. The {found[1]['name'].lower()} is ₹{found[1]['price']} and keeps growing after the day is over."


def main():
    question = sys.argv[1] if len(sys.argv) > 1 else "Something for my mother, under 500 rupees"
    print(question)
    print("\n" + run_tools(question, [find_gifts], practice, RULES))


if __name__ == "__main__":
    run(main)
