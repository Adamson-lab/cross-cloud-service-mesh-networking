variable "cluster" {
  type        = string
  description = "Cluster hosting the east-west SNI passthrough gateway"
}

variable "locality_region" {
  type        = string
  description = "Cloud locality region for priority routing"
}

variable "gateway_port" {
  type        = number
  description = "East-west mTLS passthrough port"
  default     = 15443
}
