"""Ask a PDF and see which page the answer is on:  python 4_ask_pdf.py "What is the deposit?" data/headset-guide.pdf"""
import base64
import sys
from pathlib import Path

from helper import ask, run

PRACTICE = [{"type": "text", "text": "The deposit is Rs 500, and you get it back when you return the headset.",
             "citations": [{"type": "page_location", "cited_text": "The deposit is Rs 500. You get it back when the headset is returned.", "document_index": 0, "start_page_number": 2, "end_page_number": 3}]}]


def answer(question, path):
    data = base64.b64encode(Path(path).read_bytes()).decode()
    pdf = {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": data}, "citations": {"enabled": True}}
    content = ask([{"role": "user", "content": [pdf, {"type": "text", "text": f"{question}\nAnswer only from the document. If it isn't there, say so."}]}], PRACTICE)
    text, proof = "", {}
    for block in content:
        if block["type"] == "text":
            marks = []
            for source in block.get("citations") or []:  # The quotes are cut from your PDF, not written by the model.
                key = (source["start_page_number"], " ".join(source["cited_text"].split()))
                marks.append(proof.setdefault(key, len(proof) + 1))
            text += block["text"] + "".join(f" [{n}]" for n in sorted(set(marks)))
    return text, list(proof)


def main():
    question = sys.argv[1] if len(sys.argv) > 1 else "How much is the deposit, and do I get it back?"
    path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent / "data" / "headset-guide.pdf"
    text, proof = answer(question, path)
    print(f"{question}\n\n{text}\n")
    for number, (page, quote) in enumerate(proof, 1):
        print(f'[{number}] page {page}: "{quote}"')
    if not proof:
        print("No page was given as proof, so check this yourself.")


if __name__ == "__main__":
    run(main)
