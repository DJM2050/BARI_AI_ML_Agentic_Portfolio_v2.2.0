from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Hashes of NDA-sensitive organization identifiers. The identifiers themselves are
# intentionally not stored in this public repository.
BLOCKED_SHA256 = {
    "1d044dfb9055e97bda3bdd4f79ae477d908215e71f2a8850836680691e26a520",
}
TEXT_EXTENSIONS = {".py", ".md", ".toml", ".json", ".html", ".txt", ".yml", ".yaml", ".sh"}
TOKEN = re.compile(r"[A-Za-z0-9_-]+")

hits: list[str] = []
for path in ROOT.rglob("*"):
    if not path.is_file() or ".git" in path.parts or ".pytest_cache" in path.parts:
        continue
    if path.suffix.lower() not in TEXT_EXTENSIONS:
        continue
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    for lineno, line in enumerate(text.splitlines(), 1):
        for token in TOKEN.findall(line):
            digest = hashlib.sha256(token.lower().encode()).hexdigest()
            if digest in BLOCKED_SHA256:
                hits.append(f"{path.relative_to(ROOT)}:{lineno}")

if hits:
    print("PUBLIC_SAFE_REVIEW=FAIL")
    for hit in hits:
        print(hit)
    raise SystemExit(1)

print("PUBLIC_SAFE_REVIEW=PASS")
