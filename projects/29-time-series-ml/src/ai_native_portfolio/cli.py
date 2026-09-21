from __future__ import annotations

from .time_series_ml import forecast, backtest

from .project_runtime import run_with_evidence

def demo():
    series = [10, 12, 14, 16, 18, 20, 22, 24]
    return {'forecast': forecast(series, 3), 'backtest': backtest(series, 5)}

def main() -> None:
    import json
    payload = run_with_evidence('time-series-ml', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
