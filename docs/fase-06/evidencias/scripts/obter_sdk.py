"""Aquisição de wheels oficiais por urllib; não instala nem altera a política do Windows."""
import hashlib
import json
import tempfile
import urllib.request
from pathlib import Path

from packaging.tags import sys_tags
from packaging.utils import parse_wheel_filename

packages = {"mcp":"2.3.0", "mcp-types":"2.3.0", "httpx2":"2.18.1", "httpcore2":"2.18.1",
            "truststore":"0.10.4", "jsonschema":"4.26.0", "PyJWT":"2.15.1", "python-multipart":"0.0.34",
            "sse-starlette":"4.0.0", "attrs":"26.1.0", "jsonschema-specifications":"2025.9.1",
            "referencing":"0.37.0", "rpds-py":"2026.9.1", "cryptography":"51.0.1"}
cache = Path(tempfile.gettempdir())/"elosaude-mcp-wheels"
cache.mkdir(exist_ok=True)
tags = set(sys_tags())
manifest = []
for name, version in packages.items():
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=15) as response:
        metadata = json.load(response)
    wheel = next(w for w in metadata["urls"] if w["filename"].endswith(".whl")
                 and parse_wheel_filename(w["filename"])[3] & tags)
    destination = cache/wheel["filename"]
    if not destination.exists():
        with urllib.request.urlopen(wheel["url"], timeout=30) as response:
            data = response.read(20_000_001)
        if len(data) > 20_000_000:
            raise ValueError("Wheel excessivo")
        destination.write_bytes(data)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    assert digest == wheel["digests"]["sha256"], name
    manifest.append({"name":name,"version":version,"python":metadata["info"]["requires_python"],
                     "requires":metadata["info"]["requires_dist"],"filename":wheel["filename"],
                     "sha256":digest,"source":wheel["url"]})
    print(name, version, "SHA-256 conferido", flush=True)
Path("docs/fase-06/evidencias/sdk-wheels.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
