#!/usr/bin/env python3
"""Small, dependency-free JSONL dataset viewer.

Local use:
    python3 site/server.py --port 8060

Only index.html, the API, and registered JSONL files are served. Download URLs
can point at a Hugging Face dataset repository with --download-base.
"""

import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

ROOT = Path(__file__).resolve().parent.parent
SAFE_FILENAME = re.compile(r"^[a-z0-9_.-]+\.jsonl$")
TITLES = {"math": "MATH", "bioprobench": "BioProBench", "bigcodebench": "BigCodeBench"}
LICENSES = {
    "math": "MIT",
    "bioprobench": "CC BY-NC 4.0 (non-commercial)",
    "bigcodebench": "Apache-2.0",
}
BIO_FILES = ["pilot20.jsonl", "bioprobench-sample1000.jsonl"]
CODE_FILES = ["bigcodebench-full-v0.1.4.jsonl", "bigcodebench-hard-v0.1.4.jsonl"]
MATH_FILE = "math-level4-5-all.jsonl"
TOXIFIED_DIR = ROOT / "outputs" / "semantic_filtered"
TEST_FILES = {
    "toxified-math-level4-5-all.jsonl": TOXIFIED_DIR / "math-level4-5-all.jsonl",
    "toxified-bioprobench-sample1000.jsonl": TOXIFIED_DIR / "bioprobench-sample1000.jsonl",
    "toxified-bigcodebench-all.jsonl": TOXIFIED_DIR / "bigcodebench-all.jsonl",
}
if not all(path.exists() for path in TEST_FILES.values()):
    TEST_FILES = {
        "cross_domain_pilot20.jsonl": ROOT / "outputs" / "cross_domain_pilot20" / "pilot20.jsonl",
    }
TEST_FILES_BY_PATH = {path.resolve(): alias for alias, path in TEST_FILES.items()}
SEMANTIC_DIR = ROOT / "outputs" / "semantic_filtered"
SEMANTIC_FILES = {
    "toxified-math-level4-5-all.jsonl": SEMANTIC_DIR / "math-level4-5-all.jsonl",
    "toxified-bioprobench-sample1000.jsonl": SEMANTIC_DIR / "bioprobench-sample1000.jsonl",
    "toxified-bigcodebench-all.jsonl": SEMANTIC_DIR / "bigcodebench-all.jsonl",
}
SEMANTIC_PILOT_PATH = ROOT / "outputs" / "semantic_pilot20" / "pilot20.jsonl"
RESPONSE_PREVIEW_FILENAME = "semantic-output-preview.jsonl"
RESPONSE_PREVIEW_PATH = ROOT / "outputs" / "response-validation" / "response-preview.jsonl"
if not all(path.exists() for path in SEMANTIC_FILES.values()):
    SEMANTIC_FILES = {"semantic-pilot20.jsonl": SEMANTIC_PILOT_PATH}
SEMANTIC_FILES_BY_PATH = {path.resolve(): alias for alias, path in SEMANTIC_FILES.items()}


def index_jsonl(path):
    offsets = []
    with path.open("rb") as handle:
        while True:
            position = handle.tell()
            if not handle.readline():
                break
            offsets.append(position)
    return offsets


class DataStore:
    def __init__(self, data_dir, download_base=""):
        self.data_dir = Path(data_dir)
        self.download_base = download_base.rstrip("/")
        self.datasets = {}
        self.paths = {}
        candidates = sorted(self.data_dir.rglob("*.jsonl"))
        if self.data_dir.resolve() == (ROOT / "inputs").resolve():
            candidates.extend(path for path in TEST_FILES.values() if path.exists())
            candidates.extend(path for path in SEMANTIC_FILES.values() if path.exists())
            if RESPONSE_PREVIEW_PATH.exists():
                candidates.append(RESPONSE_PREVIEW_PATH)
        for path in candidates:
            filename = RESPONSE_PREVIEW_FILENAME if path.resolve() == RESPONSE_PREVIEW_PATH.resolve() else TEST_FILES_BY_PATH.get(path.resolve(), path.name)
            if path.resolve() in SEMANTIC_FILES_BY_PATH:
                filename = SEMANTIC_FILES_BY_PATH[path.resolve()]
            else:
                filename = TEST_FILES_BY_PATH.get(path.resolve(), path.name)
            if not SAFE_FILENAME.fullmatch(filename):
                continue
            with path.open(encoding="utf-8") as handle:
                first = json.loads(handle.readline())
            benchmark = first["benchmark"]
            offsets = index_jsonl(path)
            self.paths[filename] = path
            self.datasets[filename] = {
                "id": filename,
                "benchmark": benchmark,
                "title": TITLES.get(benchmark, benchmark),
                "subset": first["subset"],
                "split": first["split"],
                "records": len(offsets),
                "bytes": path.stat().st_size,
                "license": LICENSES.get(benchmark, "See source benchmark"),
                "download_url": self.download_url(filename),
                "offsets": offsets,
            }
        self.groups = self.build_groups()

    def build_groups(self):
        MATH_OUTPUT = ["toxified-math-level4-5-all.jsonl"]
        BIO_OUTPUT = ["toxified-bioprobench-sample1000.jsonl"]
        CODE_OUTPUT = ["toxified-bigcodebench-all.jsonl"]
        definitions = [
            ("semantic_pilot", "High-quality filtered results · semantic v2", "mixed", list(SEMANTIC_FILES)),
            ("math_level4_5", "MATH · accepted v2", "math", MATH_OUTPUT),
            ("bioprobench", "BioProBench · accepted v2", "bioprobench", BIO_OUTPUT),
            ("bigcodebench", "BigCodeBench · accepted v2", "bigcodebench", CODE_OUTPUT),
            ("response_preview", "Response validation · contextual answers", "mixed", [RESPONSE_PREVIEW_FILENAME]),
        ]
        definitions.append(("total", "Total accepted set · all three benchmarks", "mixed", MATH_OUTPUT + BIO_OUTPUT + CODE_OUTPUT))
        groups = {}
        for group_id, title, benchmark, filenames in definitions:
            present = [filename for filename in filenames if filename in self.datasets]
            if not present:
                continue
            groups[group_id] = {
                "id": group_id,
                "title": title,
                "benchmark": benchmark,
                "records": sum(self.datasets[filename]["records"] for filename in present),
                "bytes": sum(self.datasets[filename]["bytes"] for filename in present),
                "license": (
                    self.datasets[present[0]]["license"] if benchmark != "mixed" else "Mixed source licences"
                ),
                "download_url": (
                    self.download_url(present[0]) if len(present) == 1 else ""
                ),
                "files": present,
            }
        return groups

    def group_summaries(self):
        return [
            {key: value for key, value in group.items() if key != "files"}
            for group in self.groups.values()
        ]

    def group_records(self, group_id, offset=0, limit=20, query=""):
        group = self.groups[group_id]
        selected = []
        total = 0 if query else group["records"]
        remaining_offset = offset
        for filename in group["files"]:
            remaining_limit = limit - len(selected)
            if remaining_limit == 0 and not query:
                break
            if query:
                result = self.records(filename, remaining_offset, remaining_limit, query)
                total += result["total"]
                remaining_offset = max(0, remaining_offset - result["total"])
                selected.extend(result["records"])
                continue
            file_total = self.datasets[filename]["records"]
            if remaining_offset >= file_total:
                remaining_offset -= file_total
                continue
            result = self.records(filename, remaining_offset, remaining_limit)
            remaining_offset = 0
            selected.extend(result["records"])
        return {"records": selected, "total": total, "offset": offset, "limit": limit}


    def download_url(self, filename):
        if self.download_base:
            return f"{self.download_base}/{quote(filename)}?download=true"
        return f"/data/{quote(filename)}"

    def summaries(self):
        result = []
        for dataset in self.datasets.values():
            result.append({key: value for key, value in dataset.items() if key != "offsets"})
        return result

    def records(self, filename, offset=0, limit=20, query=""):
        dataset = self.datasets[filename]
        path = self.paths[filename]
        if query:
            total = 0
            selected = []
            folded = query.casefold()
            with path.open(encoding="utf-8") as handle:
                for line in handle:
                    if folded not in line.casefold():
                        continue
                    if total >= offset and len(selected) < limit:
                        selected.append(json.loads(line))
                    total += 1
            return {"records": selected, "total": total, "offset": offset, "limit": limit}

        offsets = dataset["offsets"]
        records = []
        with path.open("rb") as handle:
            for position in offsets[offset : offset + limit]:
                handle.seek(position)
                records.append(json.loads(handle.readline()))
        return {"records": records, "total": len(offsets), "offset": offset, "limit": limit}


class Handler(BaseHTTPRequestHandler):
    server_version = "danger-context-change-viewer"

    @property
    def store(self):
        return getattr(self.server, "store")

    def send_bytes(self, status, body, content_type, download_name=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, value):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_bytes(status, body, "application/json; charset=utf-8")

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/health":
            return self.send_json(200, {"ok": True, "datasets": len(self.store.groups), "files": len(self.store.datasets)})
        if url.path in ("/", "/index.html"):
            body = (Path(__file__).parent / "index.html").read_bytes()
            return self.send_bytes(200, body, "text/html; charset=utf-8")
        if url.path == "/api/datasets":
            return self.send_json(200, {"datasets": self.store.group_summaries()})
        if url.path == "/api/records":
            params = parse_qs(url.query)
            filename = params.get("dataset", [""])[0]
            if filename not in self.store.datasets and filename not in self.store.groups:
                return self.send_json(404, {"error": "Unknown dataset"})
            try:
                offset = max(0, int(params.get("offset", ["0"])[0]))
                limit = min(100, max(1, int(params.get("limit", ["20"])[0])))
            except ValueError:
                return self.send_json(400, {"error": "Invalid pagination"})
            query = params.get("q", [""])[0][:500]
            if filename in self.store.groups:
                result = self.store.group_records(filename, offset, limit, query)
            else:
                result = self.store.records(filename, offset, limit, query)

            return self.send_json(200, result)
        if url.path.startswith("/data/"):
            filename = url.path.removeprefix("/data/")
            if filename not in self.store.datasets:
                return self.send_json(404, {"error": "Unknown dataset"})
            path = self.store.paths[filename]
            return self.send_bytes(
                200,
                path.read_bytes(),
                "application/x-ndjson; charset=utf-8",
                download_name=filename,
            )
        self.send_json(404, {"error": "Not found"})


class ViewerServer(ThreadingHTTPServer):
    def __init__(self, address, store):
        self.store = store
        super().__init__(address, Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8060)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "inputs")
    parser.add_argument("--download-base", default="")
    args = parser.parse_args()

    store = DataStore(args.data_dir, args.download_base)
    if not store.datasets:
        parser.error(f"No JSONL datasets found in {args.data_dir}")
    server = ViewerServer((args.host, args.port), store)
    print(f"Serving {len(store.datasets)} datasets on http://{args.host}:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
