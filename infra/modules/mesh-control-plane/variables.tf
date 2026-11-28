variable "cluster" {
  type        = string
  description = "Target Kubernetes cluster identifier (aws-eks, azure-aks, gcp-gke)"
}

variable "trust_domain" {
  type        = string
  description = "Shared SPIFFE trust domain across mesh clusters"
  default     = "mesh.internal.global"
}

variable "mtls_mode" {
  type        = string
  description = "Default PeerAuthentication mTLS mode"
}
