from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ledger.mesh_chain import MeshAuditLedger
from meshctl.cli import (
    compile_mesh,
    parse_mesh_yaml,
    run_validate,
    validate_mesh_service,
    validate_service_weight_totals,
)
from scripts.doctor import run_doctor


class TestCrossCloudServiceMesh(unittest.TestCase):
    def test_validate_and_reject_invalid_services(self) -> None:
        ok, errs = validate_mesh_service({
            "service_id": "payments-api",
            "namespace": "payments",
            "cluster": "aws-eks",
            "spiffe_id": "spiffe://mesh.internal.global/ns/payments/sa/payments-api",
            "mtls_mode": "STRICT",
            "traffic_weight": 50,
            "timeout_ms": 2500,
            "retry_attempts": 3,
            "locality_region": "us-east-1",
            "owner_team": "payments-core",
        })
        self.assertTrue(ok, errs)

        bad_ok, bad_errs = validate_mesh_service({
            "service_id": "p",
            "namespace": "x",
            "cluster": "unknown-k8s",
            "spiffe_id": "spiffe://untrusted.org/ns/x/sa/p",
            "mtls_mode": "PLAINTEXT",
            "traffic_weight": 150,
            "timeout_ms": 5,
            "retry_attempts": 99,
            "locality_region": "us",
            "owner_team": "ops",
        })
        self.assertFalse(bad_ok)
        self.assertGreaterEqual(len(bad_errs), 6)

        weight_errs = validate_service_weight_totals([
            ("a", {"namespace": "payments", "service_id": "payments-api", "traffic_weight": 60}),
            ("b", {"namespace": "payments", "service_id": "payments-api", "traffic_weight": 25}),
        ])
        self.assertEqual(len(weight_errs), 1)

    def test_compile_and_mesh_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "mesh-services").mkdir()
            (root / "mesh-services" / "svc-aws.yaml").write_text(
                "service_id: orders-api\n"
                "namespace: orders\n"
                "cluster: aws-eks\n"
                "spiffe_id: spiffe://mesh.internal.global/ns/orders/sa/orders-api\n"
                "mtls_mode: STRICT\n"
                "traffic_weight: 60\n"
                "timeout_ms: 2000\n"
                "retry_attempts: 2\n"
                "locality_region: us-east-1\n"
                "owner_team: orders-team\n",
                encoding="utf-8",
            )
            (root / "mesh-services" / "svc-gcp.yaml").write_text(
                "service_id: orders-api\n"
                "namespace: orders\n"
                "cluster: gcp-gke\n"
                "spiffe_id: spiffe://mesh.internal.global/ns/orders/sa/orders-api\n"
                "mtls_mode: STRICT\n"
                "traffic_weight: 40\n"
                "timeout_ms: 2000\n"
                "retry_attempts: 2\n"
                "locality_region: us-central1\n"
                "owner_team: orders-team\n",
                encoding="utf-8",
            )
            summary = compile_mesh(root)
            self.assertEqual(summary["compiled_count"], 2)
            self.assertTrue(summary["chain_valid"])
            self.assertTrue((root / summary["services"][0]["tfvars"]).exists())
            self.assertTrue((root / summary["services"][0]["envoy"]).exists())

    def test_doctor_and_validate_on_repo(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(run_doctor(root), 0)
        self.assertEqual(run_validate(root), 0)

    def test_yaml_parser_and_ledger_tamper_detection(self) -> None:
        parsed = parse_mesh_yaml("strict: true\ntraffic_weight: 50\ncluster: aws-eks\n")
        self.assertEqual(parsed, {"strict": True, "traffic_weight": 50, "cluster": "aws-eks"})

        ledger = MeshAuditLedger()
        ledger.append("create", {"svc": "s1"})
        ledger.append("update", {"svc": "s2"})
        self.assertTrue(ledger.verify()[0])

        # Mutate first entry hash to verify chain tamper detection.
        ledger._entries[0] = ledger._entries[0].__class__(
            seq=1,
            prev_hash="0" * 64,
            operation="create",
            payload_json='{"svc":"s1"}',
            entry_hash="d" * 64,
        )
        ok, _ = ledger.verify()
        self.assertFalse(ok)

    def test_bench_mesh_validation(self) -> None:
        sample = {
            "service_id": "payments-api",
            "namespace": "payments",
            "cluster": "aws-eks",
            "spiffe_id": "spiffe://mesh.internal.global/ns/payments/sa/payments-api",
            "mtls_mode": "STRICT",
            "traffic_weight": 50,
            "timeout_ms": 2500,
            "retry_attempts": 3,
            "locality_region": "us-east-1",
            "owner_team": "payments-core",
        }
        iters = 2000
        t0 = time.perf_counter()
        for _ in range(iters):
            ok, _ = validate_mesh_service(sample)
            self.assertTrue(ok)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(f"BENCH validate_mesh_service ({iters} ops): {elapsed_ms:.2f} ms ({(elapsed_ms / iters) * 1000:.2f} us/op)")


if __name__ == "__main__":
    unittest.main()
