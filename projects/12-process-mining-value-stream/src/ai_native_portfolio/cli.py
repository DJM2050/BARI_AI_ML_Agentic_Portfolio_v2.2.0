from __future__ import annotations

from .process_mining import EventRecord, analyze
from dataclasses import asdict
from datetime import datetime, timedelta

from .project_runtime import run_with_evidence

def demo():
    t = datetime(2026, 1, 1, 8)
    events = [EventRecord('1', 'Received', t, t + timedelta(hours=1)), EventRecord('1', 'Reviewed', t + timedelta(hours=3), t + timedelta(hours=4)), EventRecord('2', 'Received', t, t + timedelta(hours=1)), EventRecord('2', 'Reviewed', t + timedelta(hours=2), t + timedelta(hours=3))]
    return asdict(analyze(events, 3.5))

def main() -> None:
    import json
    payload = run_with_evidence('process-mining', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
