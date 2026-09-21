from __future__ import annotations

from .context_memory import ContextDoc, RepositoryMemory

from .project_runtime import run_with_evidence

def demo():
    memory = RepositoryMemory()
    memory.add(ContextDoc('adr-1', 'Retries are bounded to two attempts to avoid retry storms', 'adr'))
    return {'matches': [(d.doc_id, s) for d, s in memory.search('retry attempts')]}

def main() -> None:
    import json
    payload = run_with_evidence('context-memory', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
