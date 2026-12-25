"""Checks every project without a key:  python -m unittest

Practice mode is checked first. If the anthropic package is installed, its real code is also run
against a small stand-in server on your own computer, so the requests are checked too."""
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).parent
try:
    import anthropic
except ImportError:
    anthropic = None
KEYS = ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"]
requests, replies = [], []


class StandIn(BaseHTTPRequestHandler):
    """Answers like Claude's API, with the next reply from the list."""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        requests.append(body)
        if self.path.startswith("/v1/messages/batches"):
            return self.send({"id": "batch_1", "type": "message_batch", "processing_status": "in_progress", "request_counts": {}})
        content, stop = replies.pop(0)
        message = {"id": "msg_1", "type": "message", "role": "assistant", "model": body["model"], "content": content, "stop_reason": stop, "stop_sequence": None,
                   "usage": {"input_tokens": 9, "output_tokens": 9, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 700}}
        if not body.get("stream"):
            return self.send(message)
        events = [("message_start", {"message": {**message, "content": [], "stop_reason": None}})]
        for n, block in enumerate(content):
            kind = block["type"]
            start = {"text": {"type": "text", "text": ""}, "thinking": {"type": "thinking", "thinking": "", "signature": ""}, "tool_use": {**block, "input": {}}}[kind]
            events.append(("content_block_start", {"index": n, "content_block": start}))
            changes = {"text": lambda: [{"type": "text_delta", "text": word} for word in block["text"].split("~")] + [{"type": "citations_delta", "citation": source} for source in block.get("citations", [])],
                       "thinking": lambda: [{"type": "signature_delta", "signature": block["signature"]}],
                       "tool_use": lambda: [{"type": "input_json_delta", "partial_json": json.dumps(block["input"])}]}[kind]()
            events += [("content_block_delta", {"index": n, "delta": change}) for change in changes] + [("content_block_stop", {"index": n})]
        events += [("message_delta", {"delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 9}}), ("message_stop", {})]
        self.send("".join(f"event: {name}\ndata: {json.dumps({'type': name, **data})}\n\n" for name, data in events), "text/event-stream")

    def do_GET(self):
        if self.path.endswith("/results"):
            done = {"type": "succeeded", "message": {"id": "m", "type": "message", "role": "assistant", "model": "m", "content": [text("Second")], "stop_reason": "end_turn", "usage": {"input_tokens": 1, "output_tokens": 1}}}
            rows = [{"custom_id": "row-1", "result": done}, {"custom_id": "row-0", "result": {"type": "expired"}}]
            return self.send("\n".join(map(json.dumps, rows)), "application/x-jsonl")
        self.send({"id": "batch_1", "type": "message_batch", "processing_status": "ended", "request_counts": {}, "results_url": f"http://127.0.0.1:{self.server.server_port}/v1/messages/batches/batch_1/results"})

    def send(self, data, kind="application/json"):
        data = (data if isinstance(data, str) else json.dumps(data)).encode()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def text(words, **more):
    return {"type": "text", "text": words, **more}


def load(name, real=False):
    """Imports a project fresh, in practice mode or pointed at the stand-in."""
    for old in ["helper", name]:
        sys.modules.pop(old, None)
    clean = {key: value for key, value in os.environ.items() if key not in KEYS}
    if real:
        clean |= {"ANTHROPIC_API_KEY": "test", "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{server.server_port}"}
    with patch.dict(os.environ, clean, clear=True), redirect_stderr(io.StringIO()):
        return importlib.import_module(name)


def setUpModule():
    global server
    sys.path.insert(0, str(HERE))
    server = ThreadingHTTPServer(("127.0.0.1", 0), StandIn)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def tearDownModule():
    server.shutdown()
    server.server_close()


class Practice(unittest.TestCase):
    def test_every_project_runs(self):
        env = {key: value for key, value in os.environ.items() if key not in KEYS}
        expected = {"1_plain_words": "31 January 2027", "2_meeting_tasks": "NOBODY YET", "3_mock_interview": "Add numbers", "4_ask_pdf": "[1] page 2", "5_gift_finder": "₹250",
                    "6_pay_less": "1000 reused", "7_half_price": "Saved descriptions.csv", "8_tidy_folder": "I moved 5 of 5", "9_writer_and_editor": "Ready:"}
        with tempfile.TemporaryDirectory() as folder:
            runs = {name: subprocess.Popen([sys.executable, str(HERE / f"{name}.py")], cwd=folder, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for name in expected}
            for name, words in expected.items():
                out, err = runs[name].communicate(b"y\n" * 9 if name.startswith("8") else b"")
                with self.subTest(name):
                    self.assertEqual(runs[name].returncode, 0, err.decode())
                    self.assertIn(words, out.decode("utf-8"))
            self.assertTrue((Path(folder) / "messy-folder" / "photos" / "IMG_2041.jpg").exists())

    def test_tidy_keeps_files_safe(self):
        tidy = load("8_tidy_folder")
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name) / "box"
            folder.mkdir()
            (folder / "a.pdf").write_text("one")
            tidy.agent(folder, lambda values: False)
            self.assertTrue((folder / "a.pdf").exists(), "A no must mean no")
            (folder / "bills").mkdir()
            (folder / "bills" / "a.pdf").write_text("older")
            tidy.agent(folder, lambda values: True)
            self.assertEqual((folder / "bills" / "a.pdf").read_text(), "older")
            (Path(name) / "secret.txt").write_text("private")
            for values in [{"name": "../secret.txt", "subfolder": "x"}, {"name": "a.pdf", "subfolder": ".."}, {"name": "a.pdf"}]:
                self.assertTrue(tidy.use(folder, {"name": "move_file", "input": values}, lambda values: True)[1])
            self.assertTrue(tidy.use(folder, {"name": "delete_all", "input": {}}, lambda values: True)[1])

    def test_help_page(self):
        page = load("10_help_page")
        with patch.object(page.Handler, "log_message", lambda *args: None):
            site = ThreadingHTTPServer(("127.0.0.1", 0), page.Handler)
            threading.Thread(target=site.serve_forever, daemon=True).start()
            url = f"http://127.0.0.1:{site.server_port}"

            def ask(body):
                try:
                    with urllib.request.urlopen(f"{url}/ask", data=body) as reply:
                        return reply.status, [json.loads(line) for line in reply]
                except urllib.error.HTTPError as problem:
                    with problem:
                        return problem.code, []
            with urllib.request.urlopen(url) as reply:
                self.assertIn(b"headset library", reply.read())
            status, lines = ask(b'{"question": "How much is the deposit?"}')
            self.assertEqual(status, 200)
            self.assertIn("deposit", lines[0]["text"])
            self.assertTrue(lines[-1]["proof"])
            self.assertEqual([ask(bad)[0] for bad in [b"oops", b"[]", b'{"question": "a"}', b"x" * 6000]], [400, 400, 400, 413])
            self.assertEqual([ask(b'{"question": "Is it open?"}')[0] for _ in range(10)][-1], 429)
            site.shutdown()
            site.server_close()


@unittest.skipUnless(anthropic, "needs: python -m pip install anthropic")
class RealPackage(unittest.TestCase):
    def setUp(self):
        requests.clear()
        replies.clear()

    def test_streams_word_by_word(self):
        helper, seen = load("helper", real=True), []
        replies.append(([text("Hello~ there")], "end_turn"))
        helper.ask("Hi", "", show=seen.append)
        self.assertEqual(seen, ["Hello", " there"])
        self.assertEqual((requests[0]["model"], requests[0]["fallbacks"], requests[0]["output_config"]), ("claude-opus-5-6", "default", {"effort": "low"}))

    def test_stops_are_explained(self):
        helper = load("helper", real=True)
        for reason in ["refusal", "max_tokens", "schema_enforcement_failed"]:
            replies.append(([text("Half an ans")], reason))
            with self.assertRaises(helper.Stopped) as caught:
                helper.ask("Hi", "")
            self.assertEqual(helper.friendly(caught.exception), helper.REASONS[reason])

    def test_tasks_with_unknown_owner_stay_open(self):
        project = load("2_meeting_tasks", real=True)
        replies.append(([text(json.dumps({"tasks": [{"task": "Call", "owner": "Dev", "when": ""}, {"task": "Book", "owner": "Asha", "when": ""}]}))], "end_turn"))
        self.assertEqual([row["owner"] for row in project.find_tasks("People: Asha, Ben\nNotes")], ["", "Asha"])
        self.assertEqual(requests[0]["output_config"]["format"]["type"], "json_schema")

    def test_interview_sends_everything_back(self):
        interview = load("3_mock_interview", real=True).Interview("cook")
        thought = {"type": "thinking", "thinking": "", "signature": "abc"}
        replies.extend([([thought, text("First question")], "end_turn"), ([text("Second question")], "end_turn")])
        interview.say("Begin")
        interview.say("My answer")
        self.assertEqual(requests[1]["messages"][1]["content"], [thought, text("First question")])

    def test_pdf_pages(self):
        project = load("4_ask_pdf", real=True)
        source = {"type": "page_location", "cited_text": "Rs 500.\n", "document_index": 0, "document_title": None, "start_page_number": 2, "end_page_number": 3, "file_id": None}
        replies.append(([text("It is Rs 500", citations=[source, source]), text(".")], "end_turn"))
        self.assertEqual(project.answer("How much?", HERE / "data" / "headset-guide.pdf"), ("It is Rs 500 [1].", [(2, "Rs 500.")]))
        self.assertTrue(requests[0]["messages"][0]["content"][0]["citations"]["enabled"])

    def test_tool_runner(self):
        project = load("5_gift_finder", real=True)
        replies.extend([([{"type": "tool_use", "id": "t1", "name": "find_gifts", "input": {"person": "cook", "most": 1000}}], "tool_use"), ([text("The chilli plant.")], "end_turn")])
        with redirect_stdout(io.StringIO()):
            self.assertEqual(project.run_tools("A gift", [project.find_gifts], None, project.RULES), "The chilli plant.")
        self.assertEqual(requests[0]["tools"][0]["input_schema"]["required"], ["person", "most"])
        sent = json.dumps(requests[1]["messages"][-1])
        self.assertIn("Small chilli plant", sent)
        self.assertNotIn("Spice box", sent, "It is out of stock")

    def test_cache_mark(self):
        project = load("6_pay_less", real=True)
        replies.append(([text("No.")], "end_turn"))
        self.assertEqual(project.ask_about("Book", "Can I?", "")[1]["cache_read_input_tokens"], 700)
        self.assertEqual(requests[0]["system"][0]["cache_control"], {"type": "ephemeral"})

    def test_batch_goes_by_id(self):
        project = load("7_half_price", real=True)
        with tempfile.TemporaryDirectory() as folder, patch.object(project, "TICKET", Path(folder) / "batch.json"):
            project.send([{"name": "A", "facts": "a"}, {"name": "B", "facts": "b"}])
            texts = project.collect(json.loads(project.TICKET.read_text()))
        self.assertEqual(texts, ["FAILED: send this one again", "Second"])
        self.assertEqual([item["custom_id"] for item in requests[0]["requests"]], ["row-0", "row-1"])

    def test_agent_loop(self):
        project = load("8_tidy_folder", real=True)
        move = {"type": "tool_use", "id": "t1", "name": "move_file", "input": {"name": "a.pdf", "subfolder": "bills"}}
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.pdf").touch()
            replies.extend([([move, {**move, "id": "t2", "input": {"name": "b.pdf", "subfolder": "bills"}}], "tool_use"), ([text("Done.")], "end_turn")])
            self.assertEqual(project.agent(Path(folder), lambda values: True), "Done.")
            self.assertTrue((Path(folder) / "bills" / "a.pdf").exists())
        results = requests[1]["messages"][-1]["content"]
        self.assertEqual([(row["tool_use_id"], "is_error" in row) for row in results], [("t1", False), ("t2", True)])

    def test_writer_keeps_the_best(self):
        project = load("9_writer_and_editor", real=True)
        marks = lambda *yes: text(json.dumps({**dict(zip(project.CHECKS, yes)), "fix": "Fix it."}))
        replies.extend([([block], "end_turn") for block in [text("One"), marks(True, True, False), text("Two"), marks(False, False, False), text("Three"), marks(True, False, False)]])
        self.assertEqual(project.improve("Facts"), (1, "One"))


if __name__ == "__main__":
    unittest.main()
