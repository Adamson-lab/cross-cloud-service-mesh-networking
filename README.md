# Cross-Cloud Service Mesh Networking

Request-as-code cross-cloud service mesh validation, SPIFFE identity and mTLS enforcement, per-service traffic weight verification, Rego policy rules, Terraform module skeletons, and deterministic `.tfvars.json` and Envoy bootstrap compilation across AWS EKS, Azure AKS, and GCP GKE.

Built and tested on Python 3.11+ (3.12 in container).

## 1. Executive summary

Operating a service mesh across AWS EKS, Azure AKS, and GCP GKE breaks down when workload SPIFFE identities drift, traffic weights across clusters fail to sum to 100%, or timeout/retry settings are inconsistent. This repository defines cross-cloud service bindings in `mesh-services/*.yaml`, validates schema, SPIFFE trust domains (`spiffe://mesh.internal.global/...`), mTLS modes, timeouts (`100..60000` ms), retries (`0..10`), and per-service weight totals (`== 100`) via `meshctl`, and compiles deterministic `.tfvars.json` and `.envoy.json` artifacts into `generated/`.

It separates mesh policy validation and artifact compilation from live Kubernetes or cloud API mutations so engineers can review changes in Git and run local validation without live clusters or cloud credentials.

## 2. Business context

| Item | Statement |
| --- | --- |
| Problem | Mismatched cross-cluster traffic weights, unverified SPIFFE identities, and inconsistent timeout/retry configurations across clouds |
| Stakeholders | Platform and service mesh engineers, cloud security architects, SRE and release reviewers |
| Drivers | Predictable cross-cloud traffic splits, strict SPIFFE identity checks, auditable mesh artifact compilation |
| Constraints | Local validation and unit tests run without live Kubernetes clusters or cloud credentials; `terraform`/`tofu`, `istioctl`, and `opa` are optional |
| Validation scope | Manifest validation, weight-sum checks, negative tests, Terraform/Envoy compilation, doctor checks, and unit tests run directly in this repo |

## 3. Architecture at a glance

### Cross-Cloud Service Mesh Topology

```mermaid
flowchart TB
    subgraph Clusters["Multi-Cloud Kubernetes Clusters"]
        AWS["aws-eks (us-east-1)"]
        Azure["azure-aks (westeurope)"]
        GCP["gcp-gke (us-central1)"]
    end

    subgraph MeshControl["Mesh Manifest Validation and Compiler"]
        Manifests["mesh-services/*.yaml"]
        CLI["meshctl.cli"]
        Ledger["MeshAuditLedger"]
        Manifests --> CLI
        CLI --> Ledger
    end

    subgraph CompiledPlanes["Terraform and Envoy Artifacts"]
        TfVars["generated/<cluster>/*.tfvars.json"]
        Envoy["generated/envoy-bootstrap/*.envoy.json"]
        Mods["infra/modules/* & infra/stacks/cross-cloud-mesh"]
        CLI --> TfVars
        CLI --> Envoy
        TfVars --> Mods
    end

    AWS ---|"mTLS :15443"| Azure
    Azure ---|"mTLS :15443"| GCP
    GCP ---|"mTLS :15443"| AWS
```

### Validation and Compilation Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Eng as Engineer or CI
    participant CLI as meshctl.cli
    participant Ledger as MeshAuditLedger
    participant Gen as generated/

    Eng->>CLI: validate mesh-services/*.yaml
    alt Invalid SPIFFE ID, mTLS mode, bounds, or weight sum != 100
        CLI-->>Eng: exit 1 with validation errors
    else Valid cross-cloud mesh service bindings
        CLI->>Gen: write sorted tfvars.json and envoy.json
        CLI->>Ledger: append(compiled_mesh_service)
        Ledger-->>CLI: verified entry_hash
        CLI-->>Eng: exit 0 with compilation summary
    end
```

### Mesh Binding Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Defined
    Defined --> Validated: validate_mesh_service() & weight sum == 100
    Defined --> Rejected: schema, SPIFFE, or weight sum check fails
    Validated --> Compiled: compile_mesh() writes tfvars & envoy JSON
    Compiled --> Audited: MeshAuditLedger.verify() ok
    Rejected --> [*]
    Audited --> [*]
```

### Mesh Artifact Compilation Pipeline

```mermaid
flowchart LR
    Yaml["mesh-services/*.yaml"] --> Parser["parse_mesh_yaml"]
    Parser --> Validator["validate_mesh_service"]
    Validator --> WeightCheck["validate_service_weight_totals"]
    WeightCheck --> Compiler["compile_mesh"]
    Compiler --> Tf["generated/<cluster>/*.tfvars.json"]
    Compiler --> Envoy["generated/envoy-bootstrap/*.envoy.json"]
    Compiler --> Ledger["MeshAuditLedger"]
```

### Governance and IaC Boundaries

```mermaid
flowchart TB
    subgraph GovernancePlane["Config, Schema, and Policy"]
        Cfg["config/mesh_defaults.json"]
        Schema["schema/mesh_service.schema.json"]
        Doc["scripts/doctor.py"]
        Rego["policies/service_mesh.rego"]
    end

    subgraph TerraformPlane["Terraform Modules and Stack"]
        CpMod["infra/modules/mesh-control-plane"]
        EwMod["infra/modules/east-west-gateway"]
        SpiffeMod["infra/modules/spiffe-trust-bundle"]
        Stack["infra/stacks/cross-cloud-mesh"]
        CpMod --> Stack
        EwMod --> Stack
        SpiffeMod --> Stack
    end

    Doc --> Cfg
    Doc --> Schema
    Rego -.->|"Policy rule reference"| CpMod
```

All 25 Mermaid diagram sources (5 core diagrams plus 20 additional diagrams) are stored under `diagrams/` (`diagrams/core/`, `diagrams/control-plane/`, `diagrams/data-plane/`, and `diagrams/security-and-failover/`).

## 4. Key design decisions

| Decision | Choice | Rejected alternative |
| --- | --- | --- |
| Service binding source | YAML manifests under `mesh-services/*.yaml` | Hand-edited per-cluster config maps |
| Identity verification | Enforce `spiffe://mesh.internal.global/` prefix in `validate_mesh_service` | Unchecked workload identity strings |
| Traffic split invariant | Require every `(namespace, service_id)` group to sum to `100` | Unvalidated weights that silently drop or skew traffic |
| Dual compiled outputs | Generate both cluster `.tfvars.json` and Envoy `.envoy.json` files | Single-tool output requiring manual translation |

## 5. Scope

- In scope: YAML mesh manifest parsing, schema/SPIFFE/mTLS/weight/timeout/retry validation, per-service weight sum (`== 100`) enforcement, negative tests, deterministic Terraform and Envoy JSON compilation, SHA-256 audit ledger verification, Istio/Envoy reference templates, Rego policy file, Terraform module/stack skeletons, 25 Mermaid diagram files under `diagrams/`, and 48 Markdown files under `docs/`.
- Out of scope: live Kubernetes cluster provisioning, live Istio control-plane installation, live X.509 CA signing, or automated production Terraform apply.
- Assumptions: `mesh-services/*.yaml` manifests use flat `key: value` lines and group weights by `(namespace, service_id)`.

## 6. Technology stack and why

| Component | Choice | Why |
| --- | --- | --- |
| Validator and compiler | Python 3.11+ (`meshctl`) | Uses Python standard library (`json`, `hashlib`, `unittest`) with zero required third-party packages |
| Policy rules | Open Policy Agent Rego (`policies/service_mesh.rego`) | Expresses `STRICT` mTLS and SPIFFE trust domain rules alongside code |
| IaC and mesh templates | Terraform HCL (`infra/*`), Istio YAML (`istio-manifests/*`), Envoy JSON (`envoy-templates/*`) | Organizes control-plane, east-west gateway, and upstream proxy structures cleanly |
| Diagrams and docs | 25 Mermaid `.mmd` files and 48 Markdown files under `docs/` | Documents control plane, data plane, mTLS/SPIFFE, locality, resilience, operations, and testing in depth |

## 7. Quick start (no Kubernetes clusters or cloud credentials needed)

```bash
git clone https://github.com/Adamson-lab/cross-cloud-service-mesh-networking && cd cross-cloud-service-mesh-networking
PYTHONPATH=src python3 -m meshctl.cli validate
PYTHONPATH=src python3 -m meshctl.cli compile
python3 scripts/doctor.py
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Optional tooling: `terraform`/`tofu`, `istioctl`, and `opa` are not required to run the commands above.

## 8. Repository map

| Path | Content |
| --- | --- |
| `mesh-services/` | Cross-cloud service mesh binding manifests (`*.yaml`) |
| `clusters/` | Cluster metadata definitions (`aws-eks`, `azure-aks`, `gcp-gke`) |
| `schema/`, `config/` | Mesh service JSON Schema and defaults (`mesh_defaults.json`) |
| `src/meshctl/` | YAML parser, service/weight validator, and Terraform/Envoy compiler |
| `ledger/` | SHA-256 hash-chained audit log (`MeshAuditLedger`) |
| `generated/` | Compiled `.tfvars.json` (`aws-eks/`, `azure-aks/`, `gcp-gke/`) and `.envoy.json` (`envoy-bootstrap/`) |
| `istio-manifests/`, `envoy-templates/` | Reference Istio `PeerAuthentication`/`Gateway` YAML and Envoy cluster template |
| `infra/modules/`, `infra/stacks/` | Terraform modules (`mesh-control-plane`, `east-west-gateway`, `spiffe-trust-bundle`) and stack |
| `policies/` | Rego policy rules (`policies/service_mesh.rego`) |
| `scripts/` | Doctor check (`scripts/doctor.py`) and evidence collector (`scripts/collect_evidence.py`) |
| `diagrams/`, `docs/` | 25 Mermaid `.mmd` diagrams across 4 subdirs and 48 docs across 8 subdirs |
| `tests/`, `benchmarks/` | Unit, negative validation, weight-sum, tamper-detection, and benchmark tests |

## 9. Non-functional targets

| Quality | Target | Evidence |
| --- | --- | --- |
| SPIFFE and weight safety | Reject invalid SPIFFE prefixes, bad mTLS modes, out-of-range bounds, or weight sums `!= 100` | `test_validate_and_reject_invalid_services` |
| Determinism | Repeated compiles produce consistent `.tfvars.json` and `.envoy.json` files | `test_compile_and_mesh_ledger` |
| Tamper detection | Mutating a chained entry fails `verify()` | `test_yaml_parser_and_ledger_tamper_detection` |
| Zero cluster dependency at test time | Full test suite runs locally without live clusters or cloud credentials | `python3 -m unittest discover -s tests -p "test_*.py" -v` |

## 10. Cost, security, operations, testing

- Architecture docs: `docs/01-architecture/`
- Architecture decision records: `docs/02-adr/`
- Operations runbooks: `docs/03-operations/`
- Security and threat model docs: `docs/04-security/`
- mTLS and SPIFFE identity docs: `docs/05-mtls-and-spiffe-identity/`
- East-west gateways and locality docs: `docs/06-east-west-gateways-and-locality/`
- Traffic splitting and resilience docs: `docs/07-traffic-splitting-and-resilience/`
- Observability and testing docs: `docs/08-observability-and-testing/`

## 11. Validation status (read this)

| Check | Status | Notes |
| --- | --- | --- |
| Mesh service validation, weight-sum checks, and negative cases | Tested | Verified via `PYTHONPATH=src python3 -m meshctl.cli validate` and `tests/test_meshctl.py` |
| Deterministic Terraform and Envoy JSON compilation | Tested | Verified via `PYTHONPATH=src python3 -m meshctl.cli compile` |
| Hash ledger tamper detection | Tested | Verified via `tests/test_meshctl.py` |
| Live `terraform validate` / `tofu validate` with providers | Not run here | Requires `terraform` or `tofu` binary and provider plugins |
| Live `istioctl analyze` or `opa eval` | Not run here | Requires `istioctl` or `opa` binary in PATH |
| Live multi-cluster Kubernetes or cloud mesh deployment | Not done | Out of scope for local validation harness |

## 12. Trade-offs and known limitations

- `parse_mesh_yaml` parses flat `key: value` lines and does not parse nested YAML lists or multi-line blocks.
- `MeshAuditLedger` validates entries in memory during compilation and does not persist chain state to an external store.
- `infra/modules/*`, `istio-manifests/*`, and `envoy-templates/*` provide module and manifest skeletons without calling live Kubernetes or cloud APIs.
- `policies/service_mesh.rego` defines Rego rules alongside the Python validator rather than invoking an external OPA binary in unit tests.

## 13. Roadmap

- Add optional `terraform` / `tofu`, `istioctl`, and `opa` checks when those binaries are installed.
- Add duplicate `(namespace, service_id, cluster)` detection across `mesh-services/*.yaml`.

## 14. Contributing and contact

- See `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and `SECURITY.md`.
- Contact: `favouradamson803@gmail.com`.

## 15. License

MIT.
