# Kubernetes deployment boundary

`k8s/base/` deploys the BARI AI API application only. It assumes approved model, vector, graph, tracking and telemetry services are provisioned separately and addressable using the ConfigMap endpoints.

Before applying the base manifests:

1. replace the example image with an immutable approved image digest;
2. provision runtime secrets from a secret manager rather than committing a Secret manifest;
3. provision Qdrant or pgvector, Neo4j, model serving, MLflow and OTLP endpoints as required;
4. label the approved ingress namespace with `bari.ai/network-role=ingress` or adapt the NetworkPolicy to the cluster ingress model;
5. validate TLS/mTLS, egress policy, backup/restore, SLOs and load/soak behavior in the target cluster.

These manifests are production-integration patterns, not evidence that an external cluster has already passed production acceptance.
