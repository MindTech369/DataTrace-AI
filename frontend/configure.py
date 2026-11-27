"""Generate public frontend configuration from environment variables."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

base = os.getenv("DATATRACE_API_BASE_URL", "").rstrip("/")
parsed = urlsplit(base)
if base and (parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment):
    raise ValueError("DATATRACE_API_BASE_URL must be an HTTP(S) URL without credentials, query or fragment")
timeout = int(os.getenv("DATATRACE_REQUEST_TIMEOUT_MS", "300000"))
if timeout <= 0:
    raise ValueError("DATATRACE_REQUEST_TIMEOUT_MS must be positive")
target = Path(__file__).with_name("config.json")
target.write_text(json.dumps({"api_base_url":base,"timeout_ms":timeout},indent=2) + "\n",encoding="utf-8")
print("Wrote public frontend config.json.")
