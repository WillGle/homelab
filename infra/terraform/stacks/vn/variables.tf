variable "proxmox_endpoint" {
  type        = string
  description = "HTTPS endpoint matching the Mini certificate"
}

variable "proxmox_api_token" {
  type        = string
  description = "API token format: user@pam!tokenid=secret"
  sensitive   = true
}

variable "proxmox_insecure" {
  type        = bool
  default     = false
  description = "TLS verification must stay enabled"
  nullable    = false
  validation {
    condition     = !var.proxmox_insecure
    error_message = "Trust the Mini CA instead of disabling TLS verification."
  }
}

variable "ssh_public_key" {
  type        = string
  description = "Existing public key for the managed guests"
}
