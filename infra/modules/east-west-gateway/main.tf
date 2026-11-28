output "eastwest_gateway_binding" {
  value = "${var.cluster}:${var.locality_region}:port=${var.gateway_port}"
}
