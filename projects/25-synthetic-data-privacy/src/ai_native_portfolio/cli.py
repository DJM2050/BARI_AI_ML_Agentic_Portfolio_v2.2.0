from __future__ import annotations

from .synthetic_privacy import synthesize_numeric, privacy_report

from .project_runtime import run_with_evidence

def demo():
    real = [10, 11, 12, 13, 14, 15, 16, 17, 18, 19]
    synthetic = synthesize_numeric(real, 25, 11)
    return privacy_report(real, synthetic, ['synthetic reference record'], 1.0).to_dict()

def main() -> None:
    import json
    payload = run_with_evidence('synthetic-privacy', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
