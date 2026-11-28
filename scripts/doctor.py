import json
from pathlib import Path
import sys


def run_doctor(root: Path) -> int:
    failures: list[str] = []
    cfg_path = root / "config" / "mesh_defaults.json"
    schema_path = root / "schema" / "mesh_service.schema.json"
    mesh_dir = root / "mesh-services"

    if not cfg_path.exists():
        failures.append("x missing config/mesh_defaults.json")
    else:
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if cfg.get("trust_domain") != "mesh.internal.global":
                failures.append("x trust_domain must equal mesh.internal.global in config/mesh_defaults.json")
        except Exception as exc:
            failures.append(f"x invalid json in config/mesh_defaults.json: {exc}")

    if not schema_path.exists():
        failures.append("x missing schema/mesh_service.schema.json")
    else:
        try:
            json.loads(schema_path.read_text(encoding="utf-8"))
        except Exception as exc:
            failures.append(f"x invalid json in schema/mesh_service.schema.json: {exc}")

    manifests = sorted(mesh_dir.glob("*.yaml")) if mesh_dir.exists() else []
    if not manifests:
        failures.append("x no YAML files found in mesh-services/")

    if failures:
        for f in failures:
            print(f)
        return 1

    print(f"ok mesh config, schema, and {len(manifests)} service manifests verified")
    return 0


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[1]
    sys.exit(run_doctor(repo_root))
