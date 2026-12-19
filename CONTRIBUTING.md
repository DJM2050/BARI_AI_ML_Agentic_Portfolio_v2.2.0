# Contributing

Use focused branches and small commits. Preserve public APIs unless the change is explicitly approved.

Before opening a pull request, run the repository quality gate:

```bash
make qa
```

For an individual standalone project:

```bash
cd projects/NN-project-name
python -m pip install -e '.[test]'
python -m pytest -q
```

Every behavior change should include tests. Changes to setup, APIs, configuration, model/data behavior, evaluation criteria, or deployment assumptions must update the relevant documentation. Never commit secrets, private data, generated caches, local model weights, or credentials.
