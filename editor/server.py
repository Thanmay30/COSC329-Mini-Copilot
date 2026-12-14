"""
Local offline editor for Mini-Copilot.

Start from the repository root:

    .venv/bin/python editor/server.py

The page listens on http://127.0.0.1:8765.
Models come from models/manifest.json. This process does not train.
"""

import inspect
import json
import pickle
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.local_names import editor_choices
from src.predictor import suggest, suggestion_to_dict

STATIC_DIR = Path(__file__).resolve().parent / "static"
DEMO_PATH = Path(__file__).resolve().parent / "demo_reset.json"
HOST = "127.0.0.1"
PORT = 8765
MAX_BODY = 2_000_000
AST_ID = "ast-syntax"
AST_FILENAME = "ast_model.pkl"

_PATH_NAMES = {
    "path",
    "file",
    "filename",
    "filepath",
    "model_path",
    "pkl_path",
    "pickle_path",
}
_DICT_NAMES = {
    "entry",
    "spec",
    "info",
    "record",
    "config",
    "manifest_entry",
    "model_info",
}
_ID_NAMES = {"model_id", "id", "name", "key"}

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}


class EditorState:
    """Loaded predictors plus the errors the API should show for the rest."""

    def __init__(self):
        self.entries = []
        self.predictors = {}
        self.errors = []

    def add_loaded(self, model_id, predictor, family, n, path, best=None):
        if model_id in self.predictors:
            self.errors.append({
                "id": model_id,
                "error": "duplicate model id: " + model_id,
            })
            return
        if not callable(getattr(predictor, "predict", None)):
            self.add_error(
                model_id,
                family,
                n,
                path,
                "loaded object has no predict()",
                best=best,
            )
            return
        if getattr(predictor, "model_id", None) in (None, ""):
            try:
                predictor.model_id = model_id
            except Exception:
                pass
        self.predictors[model_id] = predictor
        self.entries.append(public_entry(model_id, family, n, path, True, None, best))

    def add_error(self, model_id, family, n, path, error, best=None):
        self.errors.append({"id": model_id, "error": error})
        if not model_id:
            return
        if any(entry["id"] == model_id for entry in self.entries):
            return
        self.entries.append(public_entry(model_id, family, n, path, False, error, best))

    def error_for(self, model_id):
        for item in self.errors:
            if item["id"] == model_id:
                return item["error"]
        return None

    def to_api(self):
        return {"models": self.entries, "errors": self.errors}


def public_entry(model_id, family, n, path, loaded, error, best):
    entry = {
        "id": model_id,
        "model_id": model_id,
        "family": family,
        "n": n,
        "path": path,
        "loaded": loaded,
        "error": error,
    }
    if isinstance(best, bool):
        entry["best"] = best
    return entry


def entry_id(entry):
    """Manifest rows from model_store use model_id. Accept id as well."""
    if isinstance(entry.get("id"), str) and entry["id"]:
        return entry["id"]
    if isinstance(entry.get("model_id"), str) and entry["model_id"]:
        return entry["model_id"]
    return None


def under_root(root, path):
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def candidate_paths(root, raw_path):
    raw = Path(raw_path)
    if raw.is_absolute():
        yield raw
        return
    # A path with .. is only joined to the root, then rejected if it leaves.
    if ".." in raw.parts:
        yield root / raw
        return
    yield root / raw
    if raw.parts[:1] != ("models",):
        yield root / "models" / raw


def locate_model_file(root, raw_path):
    if not isinstance(raw_path, str) or not raw_path.strip() or "\x00" in raw_path:
        raise ValueError("model path is empty")
    escaped = False
    missing_inside = False
    seen = set()
    for candidate in candidate_paths(root, raw_path):
        resolved = candidate.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        if not under_root(root, resolved):
            escaped = True
            continue
        if resolved.is_file():
            return resolved
        missing_inside = True
    if not missing_inside and escaped:
        raise ValueError("model path escapes the project directory: " + raw_path)
    raise FileNotFoundError("model file is missing: " + raw_path)


def import_load_predictor():
    try:
        from src.model_store import load_predictor
    except Exception as exc:
        return None, exc
    if not callable(load_predictor):
        return None, TypeError("src.model_store.load_predictor is not callable")
    return load_predictor, None


def _record(entry, resolved):
    model_id = entry_id(entry)
    return {
        "id": model_id,
        "model_id": model_id,
        "family": entry.get("family"),
        "n": entry.get("n"),
        "path": str(resolved),
    }


def _value_for(name, record, path_str, model_id):
    if name in _PATH_NAMES or name.endswith("_path"):
        return path_str
    if name in _ID_NAMES:
        return model_id
    if name in record:
        return record[name]
    return inspect.Signature.empty


def call_load_predictor(fn, entry, resolved):
    """
    Call the saved-model loader with the model id and file path it accepts.
    The current function takes a model id such as word-ngram-n10.
    """
    sig = inspect.signature(fn)
    params = [
        param
        for param in sig.parameters.values()
        if param.kind
        in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        )
    ]
    record = _record(entry, resolved)
    path_str = record["path"]
    model_id = record["model_id"]
    has_var_keyword = any(
        param.kind == inspect.Parameter.VAR_KEYWORD for param in sig.parameters.values()
    )

    if len(params) == 1 and not has_var_keyword:
        name = params[0].name
        if name in _DICT_NAMES:
            return fn(record)
        if name in _PATH_NAMES or name.endswith("_path"):
            return fn(path_str)
        if name in _ID_NAMES:
            return fn(model_id)
        try:
            return fn(model_id)
        except TypeError:
            return fn(path_str)

    kwargs = {}
    missing = []
    for param in params:
        value = _value_for(param.name, record, path_str, model_id)
        if value is inspect.Signature.empty:
            if param.default is inspect.Signature.empty:
                missing.append(param.name)
            continue
        kwargs[param.name] = value
    if not missing:
        return fn(**kwargs)

    errors = []
    for attempt in (lambda: fn(model_id), lambda: fn(path_str), lambda: fn(record)):
        try:
            return attempt()
        except TypeError as exc:
            errors.append(str(exc))
    raise TypeError("could not call load_predictor: " + "; ".join(errors))


def is_ast_entry(model_id, family, raw_path):
    if model_id == AST_ID:
        return True
    if isinstance(family, str) and family.lower() == "ast":
        return True
    return Path(str(raw_path)).name == AST_FILENAME


def load_pickle_predictor(path):
    with path.open("rb") as handle:
        return pickle.load(handle)


def manifest_entries(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("models"), list):
        return data["models"]
    raise ValueError(
        "models/manifest.json must be a list of entries or an object with a models list"
    )


def load_manifest_entry(root, state, entry, loader, import_error):
    if not isinstance(entry, dict):
        state.add_error(None, None, None, None, "manifest entry must be an object")
        return
    model_id = entry_id(entry)
    family = entry.get("family")
    n = entry.get("n")
    raw_path = entry.get("path")
    best = entry.get("best") if isinstance(entry.get("best"), bool) else None
    if not model_id:
        state.add_error(None, family, n, raw_path if isinstance(raw_path, str) else None, "manifest entry is missing id")
        return
    if not isinstance(raw_path, str) or not raw_path:
        state.add_error(model_id, family, n, None, "manifest entry " + model_id + " is missing a path", best=best)
        return
    try:
        resolved = locate_model_file(root, raw_path)
    except (ValueError, FileNotFoundError) as exc:
        state.add_error(model_id, family, n, raw_path, str(exc), best=best)
        return
    try:
        if is_ast_entry(model_id, family, raw_path):
            predictor = load_pickle_predictor(resolved)
        elif loader is None:
            detail = "src.model_store.load_predictor is not available"
            if import_error is not None:
                detail += " (" + type(import_error).__name__ + ": " + str(import_error) + ")"
            raise RuntimeError(detail + "; " + raw_path + " was not loaded")
        else:
            predictor = call_load_predictor(loader, entry, resolved)
    except Exception as exc:
        state.add_error(
            model_id,
            family,
            n,
            raw_path,
            "failed to load " + raw_path + ": " + type(exc).__name__ + ": " + str(exc),
            best=best,
        )
        return
    state.add_loaded(model_id, predictor, family, n, raw_path, best=best)


def load_manifest(root, state, loader, import_error):
    manifest_path = root / "models" / "manifest.json"
    if not manifest_path.is_file():
        state.add_error(None, None, None, "models/manifest.json", "models/manifest.json does not exist")
        return
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        state.add_error(
            None,
            None,
            None,
            "models/manifest.json",
            "models/manifest.json is not valid JSON: " + str(exc),
        )
        return
    try:
        entries = manifest_entries(data)
    except ValueError as exc:
        state.add_error(None, None, None, "models/manifest.json", str(exc))
        return
    for entry in entries:
        load_manifest_entry(root, state, entry, loader, import_error)


def load_extra_ast(root, state):
    """models/ast_model.pkl is loaded as ast-syntax even when the manifest omits it."""
    if AST_ID in state.predictors:
        return
    if any(item["id"] == AST_ID for item in state.errors):
        return
    path = root / "models" / AST_FILENAME
    if not path.is_file():
        return
    raw = "models/" + AST_FILENAME
    try:
        predictor = load_pickle_predictor(path)
    except Exception as exc:
        state.add_error(
            AST_ID,
            "ast",
            None,
            raw,
            "failed to load " + raw + ": " + type(exc).__name__ + ": " + str(exc),
        )
        return
    state.add_loaded(AST_ID, predictor, "ast", None, raw)


def load_disk_state(root):
    root = Path(root)
    state = EditorState()
    loader, import_error = import_load_predictor()
    load_manifest(root, state, loader, import_error)
    load_extra_ast(root, state)
    return state


def read_source_cursor(body):
    if not isinstance(body, dict):
        raise ValueError("JSON body must be an object")
    source = body.get("source", "")
    if source is None:
        source = ""
    if not isinstance(source, str):
        raise ValueError("source must be a string")
    if "cursor" in body and body["cursor"] is not None:
        cursor = body["cursor"]
        if isinstance(cursor, bool) or not isinstance(cursor, (int, float)):
            raise ValueError("cursor must be an integer")
        if isinstance(cursor, float) and not cursor.is_integer():
            raise ValueError("cursor must be an integer")
        cursor = int(cursor)
    else:
        cursor = len(source)
    if cursor < 0:
        cursor = 0
    if cursor > len(source):
        cursor = len(source)
    return source, cursor


def build_suggestion(predictor, source, cursor):
    """The only prediction path. Partial tokens are stripped by suggest()."""
    prefix = source[:cursor]
    suggestion = suggest(predictor, prefix)
    payload = suggestion_to_dict(suggestion)
    payload["context_preview"] = prefix[-80:]
    payload["alternatives"] = editor_choices(prefix, suggestion)
    return payload


def public_demo(data):
    if not isinstance(data, dict) or not isinstance(data.get("source"), str):
        raise ValueError("editor/demo_reset.json must be an object with a string source")
    # Suggestion fields in the file are ignored. The model has to produce them.
    return {"source": data["source"]}


def load_demo():
    if not DEMO_PATH.is_file():
        raise FileNotFoundError("editor/demo_reset.json does not exist")
    try:
        data = json.loads(DEMO_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("editor/demo_reset.json is not valid JSON: " + str(exc)) from exc
    return public_demo(data)


def static_file(route):
    if route in ("", "/"):
        candidate = STATIC_DIR / "index.html"
    else:
        if "\x00" in route or "\\" in route:
            return None
        rel = route.lstrip("/")
        if not rel or rel.startswith("/"):
            return None
        candidate = STATIC_DIR / rel
    try:
        resolved = candidate.resolve()
    except OSError:
        return None
    static_root = STATIC_DIR.resolve()
    if resolved != static_root and static_root not in resolved.parents:
        return None
    if resolved.is_file():
        return resolved
    return None


class EditorHandler(BaseHTTPRequestHandler):
    server_version = "MiniCopilotEditor/1.0"

    def editor_state(self):
        state = getattr(self.server, "editor_state", None)
        if state is None:
            raise RuntimeError("editor state is not configured")
        return state

    def send_bytes(self, data, status, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, payload, status):
        try:
            data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (TypeError, ValueError) as exc:
            status = 500
            data = json.dumps({
                "error": "response was not valid JSON: " + str(exc),
            }).encode("utf-8")
        self.send_bytes(data, status, "application/json; charset=utf-8")

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None, "Content-Length must be an integer"
        if length < 0 or length > MAX_BODY:
            return None, "request body is too large"
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}, None
        try:
            body = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            return None, "request body is not valid JSON"
        if not isinstance(body, dict):
            return None, "JSON body must be an object"
        return body, None

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if route == "/api/models":
            try:
                self.send_json(self.editor_state().to_api(), 200)
            except Exception as exc:
                self.send_json({"error": type(exc).__name__ + ": " + str(exc)}, 500)
            return
        if route == "/api/demo":
            try:
                self.send_json(load_demo(), 200)
            except FileNotFoundError as exc:
                self.send_json({"error": str(exc)}, 404)
            except ValueError as exc:
                self.send_json({"error": str(exc)}, 400)
            return
        if route.startswith("/api/"):
            self.send_json({"error": "not found"}, 404)
            return
        path = static_file(route)
        if path is None:
            self.send_bytes(b"not found", 404, "text/plain; charset=utf-8")
            return
        content_type = CONTENT_TYPES.get(path.suffix, "application/octet-stream")
        self.send_bytes(path.read_bytes(), 200, content_type)

    def do_POST(self):
        route = urlparse(self.path).path
        if route == "/api/predict":
            self.handle_predict()
            return
        if route == "/api/compare":
            self.handle_compare()
            return
        self.send_json({"error": "not found"}, 404)

    def handle_predict(self):
        body, error = self.read_json()
        if error:
            self.send_json({"error": error}, 400)
            return
        try:
            source, cursor = read_source_cursor(body)
        except ValueError as exc:
            self.send_json({"error": str(exc)}, 400)
            return
        model_id = body.get("model", "")
        if not isinstance(model_id, str) or not model_id:
            self.send_json({"error": "model is required"}, 400)
            return
        try:
            state = self.editor_state()
        except Exception as exc:
            self.send_json({"error": type(exc).__name__ + ": " + str(exc)}, 500)
            return
        predictor = state.predictors.get(model_id)
        if predictor is None:
            message = state.error_for(model_id) or ("no loaded model with id " + model_id)
            self.send_json({"error": message, "model_id": model_id}, 404)
            return
        try:
            payload = build_suggestion(predictor, source, cursor)
        except Exception as exc:
            self.send_json({
                "error": type(exc).__name__ + ": " + str(exc),
                "model_id": model_id,
            }, 500)
            return
        self.send_json(payload, 200)

    def handle_compare(self):
        body, error = self.read_json()
        if error:
            self.send_json({"error": error}, 400)
            return
        try:
            source, cursor = read_source_cursor(body)
            state = self.editor_state()
        except ValueError as exc:
            self.send_json({"error": str(exc)}, 400)
            return
        except Exception as exc:
            self.send_json({"error": type(exc).__name__ + ": " + str(exc)}, 500)
            return
        prefix = source[:cursor]
        suggestions = []
        for entry in state.entries:
            if not entry["loaded"]:
                continue
            model_id = entry["id"]
            predictor = state.predictors.get(model_id)
            if predictor is None:
                continue
            try:
                item = suggestion_to_dict(suggest(predictor, prefix))
            except Exception as exc:
                suggestions.append({
                    "id": model_id,
                    "model_id": getattr(predictor, "model_id", model_id),
                    "error": type(exc).__name__ + ": " + str(exc),
                })
                continue
            item["id"] = model_id
            item["error"] = None
            suggestions.append(item)
        self.send_json({
            "context_preview": prefix[-80:],
            "suggestions": suggestions,
        }, 200)


class EditorHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    state = load_disk_state(ROOT)
    try:
        httpd = EditorHTTPServer((HOST, PORT), EditorHandler)
    except OSError as exc:
        print("could not bind %s:%s: %s" % (HOST, PORT, exc), file=sys.stderr)
        return 1
    httpd.editor_state = state
    loaded = [entry["id"] for entry in state.entries if entry["loaded"]]
    print("Mini-Copilot editor http://%s:%s" % (HOST, PORT), flush=True)
    print("loaded models: %s" % (", ".join(loaded) if loaded else "(none)"), flush=True)
    for item in state.errors:
        label = item["id"] or "manifest"
        print("model error: %s: %s" % (label, item["error"]), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
