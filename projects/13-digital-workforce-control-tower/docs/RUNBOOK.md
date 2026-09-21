# Runbook — BARI Digital Workforce & AgentOps Control Tower

## Local validation

```bash
python -m pip install -e .[test]
make qa
```

## Demonstration

```bash
python -m ai_native_portfolio
```

## Troubleshooting

- If imports fail, confirm the editable install or set `PYTHONPATH=src`.
- If an optional integration is unavailable, use the deterministic local/reference path unless this project specifically requires that integration.
- Do not treat a successful local reference run as evidence of external production SLOs.

## Release evidence

A publishable release requires passing unit tests, the standalone CLI, project validation, secret hygiene and the NDA/public-data boundary review.
