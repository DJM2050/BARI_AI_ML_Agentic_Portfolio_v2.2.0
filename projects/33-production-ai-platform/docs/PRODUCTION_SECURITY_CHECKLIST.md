# Production Security Checklist

- [ ] No credentials in repository, container layers or workflow logs.
- [ ] Workload identity/secret manager used for runtime secrets.
- [ ] RAG/API access is authenticated at the service and/or approved ingress; no unauthenticated internet exposure.
- [ ] Model/tool requests use least privilege and explicit scopes.
- [ ] Material financial/security actions require separate authority.
- [ ] Prompt input and retrieved context are treated as untrusted data.
- [ ] Tool inputs are schema-validated before execution.
- [ ] Agent loops have step/time/cost budgets.
- [ ] Egress destinations are allowlisted where practical.
- [ ] Network policies isolate the application and data services.
- [ ] TLS/mTLS is configured at the environment/service-mesh layer.
- [ ] Audit traces include correlation ID, model route, tool calls and policy decisions.
- [ ] Dependency/container vulnerability scanning is part of CI/CD.
- [ ] Container and third-party service images are pinned to approved immutable versions/digests before production.
- [ ] SBOM and artifact signing/provenance are enabled before production release.
- [ ] Backup and restore tests include vector and graph stores.
- [ ] Data retention, classification and residency are validated per deployment.
