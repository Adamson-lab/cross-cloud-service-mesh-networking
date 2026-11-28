package mesh.policy

import rego.v1

default allow := false

allow if {
	input.cluster in {"aws-eks", "azure-aks", "gcp-gke"}
	input.mtls_mode == "STRICT"
	startswith(input.spiffe_id, "spiffe://mesh.internal.global/")
	input.traffic_weight >= 0
	input.traffic_weight <= 100
	input.timeout_ms >= 100
	input.timeout_ms <= 60000
	input.retry_attempts >= 0
	input.retry_attempts <= 10
}
