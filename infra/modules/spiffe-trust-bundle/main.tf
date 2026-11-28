output "spiffe_identity_binding" {
  value = "${var.service_id}=${var.spiffe_id}"
}
