"""A help page that answers from your handbook and shows its proof:  python 10_help_page.py, then open http://localhost:8000"""
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from helper import ask, friendly, run, text_of

HERE = Path(__file__).parent
PAGE, BOOK = (HERE / "web" / "index.html").read_bytes(), (HERE / "data" / "handbook.md").read_text(encoding="utf-8")
RULES = "You answer questions about the headset library, only from the handbook, in at most 60 words. If the handbook doesn't say, tell them to ask the desk. For any other topic, say you can only help with the library."
PER_MINUTE = 10  # Each question costs money, so everyone shares a limit.
recent = []


def practice(question):
    """Not AI: picks the handbook sentence that shares the most words with the question."""
    words = {word.strip("?.,").lower() for word in question.split() if len(word) > 3}
    lines = [line.strip() + "." for part in BOOK.splitlines() if part and not part.startswith("#") for line in part.rstrip(".").split(". ")]
    best = max(lines, key=lambda line: len(words & {word.strip(",.").lower() for word in line.split()}))
    if not words & {word.strip(",.").lower() for word in best.split()}:
        return "The handbook doesn't say. Please ask the desk."
    return [{"type": "text", "text": best, "citations": [{"cited_text": best}]}]


def check(raw, now):
    """Returns a status and either the question or an error."""
    try:
        question = json.loads(raw)["question"].strip()
    except (ValueError, KeyError, TypeError, AttributeError):
        return 400, "Send a question"
    if not 3 <= len(question) <= 300:
        return 400, "Write between 3 and 300 letters"
    recent[:] = [moment for moment in recent if now - moment < 60]
    if len(recent) >= PER_MINUTE:
        return 429, "Too many questions. Try again in a minute."
    recent.append(now)
    return 200, question


def answer(question, send):
    """Sends the answer word by word, then the proof."""
    book = {"type": "document", "title": "Handbook", "source": {"type": "text", "media_type": "text/plain", "data": BOOK}, "citations": {"enabled": True}, "cache_control": {"type": "ephemeral"}}
    try:
        content = ask([{"role": "user", "content": [book, {"type": "text", "text": question}]}], practice(question), system=RULES, show=lambda piece: send(text=piece))
        send(proof=list(dict.fromkeys(" ".join(source["cited_text"].split()) for block in content for source in block.get("citations") or [])))
    except OSError:
        raise  # The visitor closed the page.
    except Exception as problem:
        print(friendly(problem) or repr(problem))  # Details stay on the server.
        send(error="Something went wrong. Try again.")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.reply(200, "text/html; charset=utf-8", PAGE) if self.path == "/" else self.reply(404, "text/plain", b"Not found")

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if self.path != "/ask" or size > 5000:
            return self.reply(404 if self.path != "/ask" else 413, "text/plain", b"Not accepted")
        status, question = check(self.rfile.read(size), time.monotonic())
        if status != 200:
            return self.reply(status, "application/json", json.dumps({"error": question}).encode())
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")  # One small message on each line.
        self.end_headers()

        def send(**message):
            self.wfile.write(json.dumps(message).encode() + b"\n")
            self.wfile.flush()
        try:
            answer(question, send)
        except OSError:
            pass

    def reply(self, status, kind, data):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", 8000))
    print(f"Open http://localhost:{port} (press Ctrl+C to stop)")
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    run(main)
