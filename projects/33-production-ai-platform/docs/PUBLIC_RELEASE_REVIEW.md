# Public Release Review — v2.2.0

This repository is designed to be safe for public portfolio publication **only after the repository owner confirms IP/NDA rights and reviews Git history**.

## Technical publication checks

- Current-tree organization/privacy scan: required before release.
- Secret-hygiene scan: required before release.
- Enterprise examples use **BARI Technologies** plus synthetic/reference data.
- No real customer records, credentials, private keys, proprietary source code or production telemetry are intentionally included.
- Production claims are limited to code paths, adapter contracts, local QA and deployment patterns actually exercised by the repository.
- External GPU, database and Kubernetes performance/SLO claims require separate deployment evidence.

## Git-history warning

Making a repository public exposes prior commits, deleted files, tags and reachable history. A clean current tree does **not** prove historical commits are free of confidential names, credentials or proprietary artifacts. If the private repository ever contained sensitive material, rewrite/purge history before changing visibility.

## IP/NDA owner confirmation

Anonymizing a company name does not by itself grant publication rights. Before public release, the owner should confirm that the code, architecture diagrams, documents and synthetic examples are independently authored or otherwise authorized for public distribution under the repository license.
