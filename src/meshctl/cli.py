import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
from typing import Any

from ledger.mesh_chain import MeshAuditLedger

ALLOWED_CLUSTERS = {"aws-eks", "azure-aks", "gcp-gke"}
ALLOWED_MTLS_MODES = {"STRICT", "PERMISSIVE"}
TRUST_DOMAIN_PREFIX = "spiffe://mesh.internal.global/"
REQUIRED_KEYS = {
    "service_id",
    "namespace",
    "cluster",
    "spiffe_id",
    "mtls_mode",
    "traffic_weight",
    "timeout_ms",
    "retry_attempts",
    "locality_region",
    "owner_team",
}


def parse_mesh_yaml(text: str) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if val.lower() == "true":
            parsed[key] = True
        elif val.lower() == "false":
            parsed[key] = False
        else:
            try:
                parsed[key] = int(val)
            except ValueError:
                parsed[key] = val
    return parsed


def validate_mesh_service(svc: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    missing = sorted(REQUIRED_KEYS - set(svc.keys()))
    if missing:
        errors.append(f"missing required keys: {', '.join(missing)}")
        return False, errors

    extra = sorted(set(svc.keys()) - REQUIRED_KEYS)
    if extra:
        errors.append(f"unexpected keys: {', '.join(extra)}")

    if len(str(svc["service_id"])) < 3:
        errors.append("service_id must be at least 3 characters")

    if len(str(svc["namespace"])) < 2:
        errors.append("namespace must be at least 2 characters")

    cluster = str(svc["cluster"])
    if cluster not in ALLOWED_CLUSTERS:
        errors.append(f"unsupported cluster: {cluster}")

    spiffe_id = str(svc["spiffe_id"])
    if not spiffe_id.startswith(TRUST_DOMAIN_PREFIX):
        errors.append(f"spiffe_id must start with {TRUST_DOMAIN_PREFIX}")

    mtls_mode = str(svc["mtls_mode"])
    if mtls_mode not in ALLOWED_MTLS_MODES:
        errors.append(f"unsupported mtls_mode: {mtls_mode}")

    weight = svc["traffic_weight"]
    if type(weight) is not int or weight < 0 or weight > 100:
        errors.append("traffic_weight must be an integer between 0 and 100")

    timeout = svc["timeout_ms"]
    if type(timeout) is not int or timeout < 100 or timeout > 60000:
        errors.append("timeout_ms must be an integer between 100 and 60000")

    retries = svc["retry_attempts"]
    if type(retries) is not int or retries < 0 or retries > 10:
        errors.append("retry_attempts must be an integer between 0 and 10")

    if len(str(svc["locality_region"])) < 3:
        errors.append("locality_region must be at least 3 characters")

    return (len(errors) == 0), errors


def validate_service_weight_totals(entries: list[tuple[str, dict[str, Any]]]) -> list[str]:
    totals: dict[tuple[str, str], int] = defaultdict(int)
    for _, svc in entries:
        key = (str(svc.get("namespace", "")), str(svc.get("service_id", "")))
        w = svc.get("traffic_weight", 0)
        if type(w) is int:
            totals[key] += w
    weight_errors: list[str] = []
    for (ns, sid), total in sorted(totals.items()):
        if total != 100:
            weight_errors.append(f"service {ns}/{sid} traffic_weight sum is {total} (expected 100)")
    return weight_errors


def load_mesh_services(mesh_dir: Path) -> list[tuple[str, dict[str, Any]]]:
    items: list[tuple[str, dict[str, Any]]] = []
    for p in sorted(mesh_dir.glob("*.yaml")):
        items.append((p.stem, parse_mesh_yaml(p.read_text(encoding="utf-8"))))
    return items


def compile_mesh(root: Path) -> dict[str, Any]:
    mesh_dir = root / "mesh-services"
    gen_dir = root / "generated"
    envoy_dir = gen_dir / "envoy-bootstrap"
    envoy_dir.mkdir(parents=True, exist_ok=True)

    items = load_mesh_services(mesh_dir)
    if not items:
        raise ValueError("no mesh service YAML manifests found in mesh-services/")

    for name, svc in items:
        ok, errs = validate_mesh_service(svc)
        if not ok:
            raise ValueError(f"mesh service {name} invalid: {'; '.join(errs)}")

    weight_errs = validate_service_weight_totals(items)
    if weight_errs:
        raise ValueError("; ".join(weight_errs))

    ledger = MeshAuditLedger()
    compiled: list[dict[str, Any]] = []

    for name, svc in items:
        cluster = svc["cluster"]
        cluster_dir = gen_dir / cluster
        cluster_dir.mkdir(parents=True, exist_ok=True)

        tfvars_path = cluster_dir / f"{name}.tfvars.json"
        envoy_path = envoy_dir / f"{name}.envoy.json"

        payload = {
            "service_id": svc["service_id"],
            "namespace": svc["namespace"],
            "cluster": svc["cluster"],
            "spiffe_id": svc["spiffe_id"],
            "mtls_mode": svc["mtls_mode"],
            "traffic_weight": svc["traffic_weight"],
            "timeout_ms": svc["timeout_ms"],
            "retry_attempts": svc["retry_attempts"],
            "locality_region": svc["locality_region"],
            "owner_team": svc["owner_team"],
        }
        envoy_payload = {
            "cluster_name": f"outbound|8443||{svc['service_id']}.{svc['namespace']}.global",
            "connect_timeout_ms": svc["timeout_ms"],
            "retry_attempts": svc["retry_attempts"],
            "mtls_mode": svc["mtls_mode"],
            "spiffe_san": svc["spiffe_id"],
            "locality": svc["locality_region"],
            "weight": svc["traffic_weight"],
        }

        tfvars_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        envoy_path.write_text(json.dumps(envoy_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        entry = ledger.append("compiled_mesh_service", payload)
        compiled.append({
            "name": name,
            "tfvars": str(tfvars_path.relative_to(root)),
            "envoy": str(envoy_path.relative_to(root)),
            "hash": entry.entry_hash,
        })

    chain_ok, _ = ledger.verify()
    return {
        "compiled_count": len(compiled),
        "chain_valid": chain_ok,
        "services": compiled,
    }


def run_validate(root: Path) -> int:
    items = load_mesh_services(root / "mesh-services")
    if not items:
        print("x no mesh service YAML manifests found in mesh-services/")
        return 1
    failed = 0
    for name, svc in items:
        ok, errs = validate_mesh_service(svc)
        if ok:
            print(
                f"ok {name}: {svc['namespace']}/{svc['service_id']} -> {svc['cluster']} "
                f"(weight={svc['traffic_weight']}, mtls={svc['mtls_mode']})"
            )
        else:
            failed += 1
            print(f"x {name}: {'; '.join(errs)}")
    weight_errs = validate_service_weight_totals(items)
    for w_err in weight_errs:
        failed += 1
        print(f"x {w_err}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="meshctl")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("compile")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parents[2]
    if args.cmd == "validate":
        return run_validate(root)
    if args.cmd == "compile":
        try:
            summary = compile_mesh(root)
        except ValueError as exc:
            print(f"x {exc}")
            return 1
        print(json.dumps(summary, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
