terraform {
  required_version = ">= 1.6.0"
}

module "cp_aws" {
  source    = "../../modules/mesh-control-plane"
  cluster   = "aws-eks"
  mtls_mode = "STRICT"
}

module "ew_aws" {
  source          = "../../modules/east-west-gateway"
  cluster         = "aws-eks"
  locality_region = "us-east-1"
}

module "spiffe_payments" {
  source     = "../../modules/spiffe-trust-bundle"
  service_id = "payments-api"
  spiffe_id  = "spiffe://mesh.internal.global/ns/payments/sa/payments-api"
}

output "cross_cloud_mesh_summary" {
  value = "${module.cp_aws.control_plane_binding} | ${module.ew_aws.eastwest_gateway_binding} | ${module.spiffe_payments.spiffe_identity_binding}"
}
