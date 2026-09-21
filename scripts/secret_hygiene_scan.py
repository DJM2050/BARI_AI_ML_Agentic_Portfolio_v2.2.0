from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {".git", ".pytest_cache", "__pycache__"}
TEXT_SUFFIXES = {".py", ".md", ".toml", ".json", ".html", ".txt", ".yml", ".yaml", ".sh", ".sql", ".example"}
PATTERNS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "github_pat": re.compile(r"\b(?:ghp|github_pat)_[A-Za-z0-9_]{20,}\b"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "generic_sk_key": re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b"),
}

hits: list[str] = []
for path in ROOT.rglob("*"):
    if not path.is_file() or any(part in SKIP_PARTS for part in path.parts):
        continue
    if path.name == ".env":
        hits.append(f"{path.relative_to(ROOT)}: committed .env file")
        continue
    if path.suffix.lower() not in TEXT_SUFFIXES and path.name != ".env.example":
        continue
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    for name, pattern in PATTERNS.items():
        for match in pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            hits.append(f"{path.relative_to(ROOT)}:{line}: {name}")

if hits:
    print("SECRET_HYGIENE=FAIL")
    print("\n".join(hits))
    raise SystemExit(1)
print("SECRET_HYGIENE=PASS")
