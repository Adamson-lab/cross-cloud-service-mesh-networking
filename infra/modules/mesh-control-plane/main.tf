output "control_plane_binding" {
  value = "${var.cluster}:${var.trust_domain}:mtls=${var.mtls_mode}"
}
