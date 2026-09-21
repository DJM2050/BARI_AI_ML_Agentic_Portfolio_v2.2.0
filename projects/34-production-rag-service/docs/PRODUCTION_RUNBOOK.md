# BARI AI Platform — Production Runbook

## 1. Pre-deployment

- Run `make qa` and archive `reports/QA_REPORT.md`.
- Pin the application image to an immutable digest.
- Pin approved model/embedding revisions.
- Provision secrets through an approved secret manager.
- Validate database encryption, backup and restore procedures.
- Verify network egress policy for model/provider endpoints.

## 2. Local/private-cloud integration test

```bash
cp .env.example .env
# Replace placeholder credentials in .env locally; never commit it.
docker compose -f docker-compose.integration.yml up --build
```

For the optional GPU inference service:

```bash
docker compose -f docker-compose.integration.yml --profile gpu up --build
```

Validate:

```bash
curl -fsS http://localhost:8080/healthz
curl -fsS http://localhost:8080/readyz
```

## 3. Kubernetes deployment

Do not deploy `secret.example.yaml`. Create the secret through your secret manager/GitOps secret mechanism, then:

```bash
kubectl apply -k k8s/overlays/production
kubectl -n bari-ai rollout status deployment/bari-ai-platform
kubectl -n bari-ai get pods,svc,hpa,pdb,networkpolicy
```

## 4. SLO starter set

These are starter targets to calibrate, not measured production claims:

- API availability: >= 99.9%
- p95 platform overhead excluding model generation: <= 250 ms
- RAG empty-retrieval rate: monitored by use case; investigate significant drift
- model gateway failure rate: < 1% over rolling 15 minutes
- policy-denial anomalies: alert on significant deviation from baseline
- citation/grounded-eval regression: block release if below approved threshold

## 5. Failure playbooks

### Model backend unavailable

1. ModelGateway attempts configured fallback.
2. If all backends fail, return controlled service error.
3. Preserve trace/error evidence.
4. Do not silently downgrade privacy/authority requirements.

### Vector store unavailable

1. Fail grounded query rather than answering without evidence.
2. Check backend health and connection pool saturation.
3. Restore from replica/backup according to platform procedure.

### Retrieval quality regression

1. Freeze affected index/model promotion.
2. Run golden-set retrieval evals.
3. Compare embedding revision, chunking, filters and source freshness.
4. Rebuild index only after root cause is established.

### Prompt-injection/tool-abuse regression

1. Constrain/disable affected tool path.
2. Preserve attack trace.
3. Run red-team suite against candidate fix.
4. Restore authority only after regression gate passes.

## 6. Rollback

- Application: roll back to last signed/passing image digest.
- Model: route to prior approved model revision.
- Embeddings/index: retain versioned index until new retrieval gate passes.
- Agent authority: lower autonomy or disable material side effects independently of model rollback.

## 7. Evidence to retain

- Git commit/image digest
- model/embedding revisions
- evaluation suite + scores
- SBOM/vulnerability scan
- deployment diff
- change approval
- load test evidence
- backup/restore result
- red-team result
- rollback/kill-switch drill
