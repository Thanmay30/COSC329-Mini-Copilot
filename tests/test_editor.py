import json
import pickle
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from editor.server import (
    EditorHandler,
    EditorState,
    call_load_predictor,
    import_load_predictor,
    load_disk_state,
    public_demo,
)
from src.examples import tokenize_prefix
from src.predictor import Prediction, suggest, suggestion_to_dict
from src.word_ngram import build_ngram_model, predict_next_token, tokenize_python

CORPUS = "for item in range:\ndef add(a, b):\nif x == y:\n"


class FixtureWordPredictor:
    """small word model wrapper. defined here so the demo server never sees it."""

    def __init__(self, model, model_id):
        self.model = model
        self.model_id = model_id
        self.seen = []

    def predict(self, source_prefix):
        self.seen.append(source_prefix)
        tokens = tokenize_prefix(source_prefix)
        text = predict_next_token(self.model, tokens) or ""
        return Prediction(
            text=text,
            model_id=self.model_id,
            context_size=len(tokens),
            model_order=self.model["n"],
            covered=bool(text),
            notes="fixture word model",
        )


class MarkerPredictor:
    def __init__(self, model_id, text):
        self.model_id = model_id
        self.text = text
        self.seen = []

    def predict(self, source_prefix):
        self.seen.append(source_prefix)
        return Prediction(text=self.text, model_id=self.model_id, model_order=1)


class SavedAstPredictor:
    def __init__(self):
        self.model_id = "ast-syntax"

    def predict(self, source_prefix):
        return Prediction(text="pass", model_id=self.model_id, syntax_ok=True)


class BoomPredictor:
    model_id = "boom"

    def predict(self, source_prefix):
        raise RuntimeError("model exploded")


class FakeSocket:
    def __init__(self, incoming):
        self._incoming = BytesIO(incoming)
        self.outgoing = BytesIO()

    def makefile(self, mode="rb", *args, **kwargs):
        if "r" in mode:
            return self._incoming
        return self.outgoing

    def sendall(self, data):
        self.outgoing.write(data)

    def send(self, data):
        self.outgoing.write(data)
        return len(data)

    def settimeout(self, value):
        return None

    def setsockopt(self, *args, **kwargs):
        return None

    def fileno(self):
        return -1

    def shutdown(self, how):
        return None

    def close(self):
        return None


def drive(state, method, path, payload=None):
    encoded = b""
    header_lines = ["%s %s HTTP/1.0" % (method, path), "Host: 127.0.0.1"]
    if payload is not None:
        encoded = json.dumps(payload).encode("utf-8")
        header_lines.append("Content-Type: application/json")
        header_lines.append("Content-Length: %d" % len(encoded))
    raw = ("\r\n".join(header_lines) + "\r\n\r\n").encode("ascii") + encoded
    sock = FakeSocket(raw)
    server = SimpleNamespace(editor_state=state, server_name="127.0.0.1", server_port=8765)
    EditorHandler(sock, ("127.0.0.1", 0), server)
    data = sock.outgoing.getvalue()
    head, sep, body = data.partition(b"\r\n\r\n")
    if not sep:
        raise AssertionError("handler wrote no HTTP response")
    lines = head.decode("iso-8859-1").split("\r\n")
    status = int(lines[0].split()[1])
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.lower()] = value.strip()
    content_type = headers.get("content-type", "")
    if "json" in content_type:
        parsed = json.loads(body.decode("utf-8")) if body else None
    elif body:
        parsed = body.decode("utf-8")
    else:
        parsed = ""
    return status, parsed, content_type


def fixture_state():
    tokens = tokenize_python(CORPUS)
    if not tokens:
        raise AssertionError("fixture corpus did not tokenize")
    model = build_ngram_model([tokens], 3)
    word = FixtureWordPredictor(model, "fixture-word")
    other = MarkerPredictor("fixture-other", "OTHER")
    state = EditorState()
    state.add_loaded("fixture-word", word, "word", 3, "fixture")
    state.add_loaded("fixture-other", other, "marker", 1, "fixture")
    return state, word, other


class EditorHandlerTests(unittest.TestCase):
    def setUp(self):
        self.state, self.word, self.other = fixture_state()

    def test_corpus_is_three_lines(self):
        self.assertEqual(len(CORPUS.splitlines()), 3)

    def test_models_lists_injected_predictors(self):
        status, body, content_type = drive(self.state, "GET", "/api/models")
        self.assertEqual(status, 200)
        self.assertIn("application/json", content_type)
        self.assertEqual([item["id"] for item in body["models"]], ["fixture-word", "fixture-other"])
        self.assertTrue(all(item["loaded"] for item in body["models"]))

    def test_predict_returns_suggestion_fields(self):
        prefix = "for item in "
        status, body, _ = drive(self.state, "POST", "/api/predict", {
            "source": prefix,
            "cursor": len(prefix),
            "model": "fixture-word",
        })
        self.assertEqual(status, 200)
        self.assertIn("insert_text", body)
        self.assertIn("full_token", body)
        self.assertIsInstance(body["alternatives"], list)
        self.assertGreaterEqual(len(body["alternatives"]), 1)
        self.assertEqual(body["alternatives"][0]["insert_text"], body["insert_text"])
        self.assertEqual(body["model_id"], "fixture-word")
        self.assertEqual(body["context_preview"], prefix[-80:])
        self.assertIsInstance(body["insert_text"], str)
        self.assertIsInstance(body["full_token"], str)
        self.assertIsInstance(body["latency_ms"], (int, float))
        self.assertEqual(self.word.seen, [prefix])
        self.assertEqual(self.other.seen, [])

    def test_model_switch_changes_which_predictor_is_called(self):
        prefix = "for item in "
        payload = {"source": prefix, "cursor": len(prefix), "model": "fixture-word"}
        status, first, _ = drive(self.state, "POST", "/api/predict", payload)
        self.assertEqual(status, 200)
        self.assertEqual(self.word.seen, [prefix])
        self.assertEqual(self.other.seen, [])

        payload["model"] = "fixture-other"
        status, second, _ = drive(self.state, "POST", "/api/predict", payload)
        self.assertEqual(status, 200)
        self.assertEqual(self.word.seen, [prefix])
        self.assertEqual(self.other.seen, [prefix])
        self.assertEqual(second["model_id"], "fixture-other")
        self.assertEqual(second["full_token"], "OTHER")
        self.assertNotEqual(first["full_token"], second["full_token"])

    def test_partial_token_matches_suggest(self):
        prefix = "for item in ra"
        direct = suggestion_to_dict(suggest(self.word, prefix))
        seen = len(self.word.seen)
        status, body, _ = drive(self.state, "POST", "/api/predict", {
            "source": prefix,
            "cursor": len(prefix),
            "model": "fixture-word",
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["partial"], "ra")
        self.assertEqual(body["partial"], direct["partial"])
        self.assertEqual(body["insert_text"], direct["insert_text"])
        self.assertEqual(body["full_token"], direct["full_token"])
        self.assertEqual(body["matches_partial"], direct["matches_partial"])
        self.assertEqual(len(self.word.seen), seen + 1)
        self.assertEqual(self.other.seen, [])

    def test_empty_source_does_not_500(self):
        status, body, _ = drive(self.state, "POST", "/api/predict", {
            "source": "",
            "cursor": 0,
            "model": "fixture-word",
        })
        self.assertNotEqual(status, 500)
        self.assertEqual(status, 200)
        self.assertIn("insert_text", body)
        self.assertIn("full_token", body)
        self.assertIn("model_id", body)
        self.assertEqual(body["context_preview"], "")

    def test_omitted_source_does_not_500(self):
        status, body, _ = drive(self.state, "POST", "/api/predict", {"model": "fixture-word"})
        self.assertNotEqual(status, 500)
        self.assertEqual(status, 200)
        self.assertIn("full_token", body)

    def test_compare_returns_one_suggestion_per_loaded_model(self):
        status, body, _ = drive(self.state, "POST", "/api/compare", {"source": "def ", "cursor": 4})
        self.assertEqual(status, 200)
        self.assertEqual([item["id"] for item in body["suggestions"]], ["fixture-word", "fixture-other"])
        self.assertIn("full_token", body["suggestions"][0])
        self.assertEqual(body["suggestions"][1]["full_token"], "OTHER")
        self.assertEqual(len(self.word.seen), 1)
        self.assertEqual(len(self.other.seen), 1)
        self.assertEqual(body["context_preview"], "def ")

    def test_unknown_model_has_no_suggestion(self):
        status, body, _ = drive(self.state, "POST", "/api/predict", {
            "source": "def ",
            "cursor": 4,
            "model": "missing-model",
        })
        self.assertEqual(status, 404)
        self.assertIn("error", body)
        self.assertNotIn("insert_text", body)
        self.assertNotIn("full_token", body)

    def test_predict_exception_has_no_fake_suggestion(self):
        self.state.add_loaded("boom", BoomPredictor(), "word", 1, "fixture")
        status, body, _ = drive(self.state, "POST", "/api/predict", {
            "source": "def ",
            "cursor": 4,
            "model": "boom",
        })
        self.assertEqual(status, 500)
        self.assertIn("exploded", body["error"])
        self.assertNotIn("insert_text", body)
        self.assertNotIn("full_token", body)

    def test_context_preview_is_last_80_characters(self):
        prefix = ("a" * 100) + "tail"
        status, body, _ = drive(self.state, "POST", "/api/predict", {
            "source": prefix,
            "cursor": len(prefix),
            "model": "fixture-other",
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["context_preview"], prefix[-80:])
        self.assertEqual(len(body["context_preview"]), 80)

    def test_index_and_demo_are_served(self):
        status, body, content_type = drive(self.state, "GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Mini-Copilot", body)
        self.assertIn("/app.js", body)
        self.assertIn("/style.css", body)
        status, demo, _ = drive(self.state, "GET", "/api/demo")
        self.assertEqual(status, 200)
        self.assertEqual(set(demo), {"source"})
        self.assertIn("def ", demo["source"])
        self.assertNotIn("insert_text", demo)

    def test_static_path_does_not_escape(self):
        status, _, _ = drive(self.state, "GET", "/../src/predictor.py")
        self.assertEqual(status, 404)

    def test_demo_helper_drops_suggestion_fields(self):
        payload = public_demo({
            "source": "x = 1\n",
            "insert_text": "nope",
            "full_token": "nope",
        })
        self.assertEqual(payload, {"source": "x = 1\n"})


class DiskLoadTests(unittest.TestCase):
    def test_missing_manifest_is_an_error_and_does_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "models").mkdir()
            state = load_disk_state(root)
        self.assertEqual(state.predictors, {})
        self.assertTrue(any("manifest.json does not exist" in item["error"] for item in state.errors))
        self.assertFalse(any(item["id"] == "ast-syntax" for item in state.errors))

    def test_missing_model_file_is_reported_and_not_loaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "models").mkdir()
            manifest = {
                "models": [{
                    "model_id": "word-ngram-n3",
                    "family": "word",
                    "n": 3,
                    "path": "missing.pkl",
                }]
            }
            (root / "models" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            real = import_load_predictor

            def explode():
                def load_predictor(model_id):
                    raise AssertionError("load_predictor ran for a missing file: " + model_id)
                return load_predictor, None

            import editor.server as server
            server.import_load_predictor = explode
            try:
                state = server.load_disk_state(root)
            finally:
                server.import_load_predictor = real
        self.assertNotIn("word-ngram-n3", state.predictors)
        self.assertTrue(any("missing" in item["error"] for item in state.errors))

    def test_manifest_model_id_is_passed_to_load_predictor(self):
        calls = []

        def load_predictor(model_id):
            calls.append(model_id)
            return MarkerPredictor(model_id, "TOKEN")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "models").mkdir()
            (root / "models" / "word_ngrams.pkl").write_bytes(b"placeholder")
            manifest = {
                "models": [{
                    "model_id": "word-ngram-n3",
                    "family": "word",
                    "n": 3,
                    "path": "word_ngrams.pkl",
                }]
            }
            (root / "models" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            import editor.server as server
            real = server.import_load_predictor
            server.import_load_predictor = lambda: (load_predictor, None)
            try:
                state = server.load_disk_state(root)
            finally:
                server.import_load_predictor = real
        self.assertEqual(calls, ["word-ngram-n3"])
        self.assertIn("word-ngram-n3", state.predictors)
        status, body, _ = drive(state, "POST", "/api/predict", {
            "source": "def ",
            "cursor": 4,
            "model": "word-ngram-n3",
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["full_token"], "TOKEN")
        self.assertEqual(body["model_id"], "word-ngram-n3")

    def test_unavailable_model_store_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "models").mkdir()
            (root / "models" / "word_ngrams.pkl").write_bytes(b"placeholder")
            (root / "models" / "manifest.json").write_text(json.dumps({
                "models": [{
                    "id": "word-ngram-n5",
                    "family": "word",
                    "n": 5,
                    "path": "word_ngrams.pkl",
                }]
            }), encoding="utf-8")
            import editor.server as server
            real = server.import_load_predictor
            server.import_load_predictor = lambda: (None, ModuleNotFoundError("src.model_store"))
            try:
                state = server.load_disk_state(root)
            finally:
                server.import_load_predictor = real
        self.assertNotIn("word-ngram-n5", state.predictors)
        self.assertTrue(any("model_store" in item["error"] for item in state.errors))

    def test_ast_pickle_loads_when_manifest_omits_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            models = root / "models"
            models.mkdir()
            with (models / "ast_model.pkl").open("wb") as handle:
                pickle.dump(SavedAstPredictor(), handle)
            state = load_disk_state(root)
        self.assertIn("ast-syntax", state.predictors)
        self.assertTrue(callable(state.predictors["ast-syntax"].predict))
        status, body, _ = drive(state, "POST", "/api/predict", {
            "source": "",
            "cursor": 0,
            "model": "ast-syntax",
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["full_token"], "pass")
        self.assertEqual(body["syntax_ok"], True)

    def test_corrupt_ast_pickle_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            models = root / "models"
            models.mkdir()
            (models / "ast_model.pkl").write_bytes(b"not a pickle")
            state = load_disk_state(root)
        self.assertNotIn("ast-syntax", state.predictors)
        self.assertTrue(any(
            item["id"] == "ast-syntax" and "ast_model.pkl" in item["error"]
            for item in state.errors
        ))

    def test_path_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "models").mkdir()
            (root / "models" / "manifest.json").write_text(json.dumps({
                "models": [{
                    "id": "word-ngram-n1",
                    "family": "word",
                    "n": 1,
                    "path": "/etc/passwd",
                }]
            }), encoding="utf-8")
            state = load_disk_state(root)
        self.assertNotIn("word-ngram-n1", state.predictors)
        self.assertTrue(any("escapes" in item["error"] for item in state.errors))

    def test_load_predictor_signatures(self):
        seen = {}

        def by_id(model_id):
            seen["id"] = model_id
            return MarkerPredictor(model_id, "A")

        def by_path(path):
            seen["path"] = path
            return MarkerPredictor("word-ngram-n1", "B")

        def by_entry(entry):
            seen["entry"] = entry
            return MarkerPredictor(entry["model_id"], "C")

        def by_both(model_id, path):
            seen["both"] = (model_id, path)
            return MarkerPredictor(model_id, "D")

        entry = {"model_id": "word-ngram-n4", "family": "word", "n": 4, "path": "word_ngrams.pkl"}
        resolved = Path("/tmp/word_ngrams.pkl")
        self.assertEqual(call_load_predictor(by_id, entry, resolved).text, "A")
        self.assertEqual(seen["id"], "word-ngram-n4")
        self.assertEqual(call_load_predictor(by_path, entry, resolved).text, "B")
        self.assertEqual(seen["path"], str(resolved))
        self.assertEqual(call_load_predictor(by_entry, entry, resolved).text, "C")
        self.assertEqual(seen["entry"]["model_id"], "word-ngram-n4")
        self.assertEqual(call_load_predictor(by_both, entry, resolved).text, "D")
        self.assertEqual(seen["both"][0], "word-ngram-n4")

    def test_real_load_predictor_takes_model_id(self):
        loader, error = import_load_predictor()
        if loader is None:
            self.skipTest("model_store is not importable: " + str(error))
        import inspect
        self.assertIn("model_id", inspect.signature(loader).parameters)


class ClientGuardTests(unittest.TestCase):
    def test_stale_response_guard_and_local_assets(self):
        script = (ROOT / "editor" / "static" / "app.js").read_text(encoding="utf-8")
        html = (ROOT / "editor" / "static" / "index.html").read_text(encoding="utf-8")
        css = (ROOT / "editor" / "static" / "style.css").read_text(encoding="utf-8")
        server = (ROOT / "editor" / "server.py").read_text(encoding="utf-8")
        self.assertIn('notes.indexOf("add-one")', script)
        self.assertIn('return "add-one token probability"', script)
        self.assertIn('return "token probability"', script)
        self.assertIn("function isCurrentResponse(responseSerial)", script)
        self.assertIn("return responseSerial === requestSerial;", script)
        self.assertIn("if (!isCurrentResponse(serial))", script)
        self.assertIn("const PREDICT_DELAY_MS = 150;", script)
        self.assertIn("data.insert_text", script)
        self.assertNotIn("build_ngram_model", server)
        self.assertNotIn("build_letter_model", server)
        for text in (script, html, css):
            self.assertNotIn("https://", text)
            self.assertNotIn("http://", text)
        self.assertIn("Mini-Copilot", html)
        self.assertIn("reset-demo", html)


if __name__ == "__main__":
    unittest.main()
