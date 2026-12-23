terraform {
  required_version = ">= 1.5.0"
  backend "local" {}
  required_providers {
    proxmox = {
      source  = "bpg/proxmox"
      version = "0.70.1"
    }
  }
}
variable "endpoint" {
  type = string
}
variable "ssh_public_key" {
  type = string
}
variable "enabled" {
  type = set(string)
  validation {
    condition     = length(setsubtract(var.enabled, ["bao", "identity", "glance", "loki"])) == 0
    error_message = "Use only reviewed platform guests."
  }
}
provider "proxmox" {
  endpoint = var.endpoint
  insecure = false
}

locals {
  guests = {
    bao      = { id = 120, cpu = 1, ram = 1024, disk = 8 }
    identity = { id = 121, cpu = 1, ram = 1024, disk = 8 }
    glance   = { id = 122, cpu = 1, ram = 512, disk = 8 }
    loki     = { id = 123, cpu = 2, ram = 2048, disk = 32 }
  }
}
resource "proxmox_virtual_environment_container" "platform" {
  for_each      = { for name, spec in local.guests : name => spec if contains(var.enabled, name) }
  node_name     = "pve-hp-ryzen"
  vm_id         = each.value.id
  unprivileged  = true
  started       = true
  start_on_boot = true
  lifecycle {
    prevent_destroy = true
  }
  initialization {
    hostname = "kepler-${each.key}"
    ip_config {
      ipv4 {
        address = "dhcp"
      }
    }
    user_account {
      keys = [trimspace(var.ssh_public_key)]
    }
  }
  cpu {
    cores = each.value.cpu
  }
  memory {
    dedicated = each.value.ram
    swap      = 0
  }
  disk {
    datastore_id = "local-lvm"
    size         = each.value.disk
  }
  operating_system {
    template_file_id = "local:vztmpl/debian-12-standard_12.12-1_amd64.tar.zst"
    type             = "debian"
  }
  network_interface {
    name   = "eth0"
    bridge = "vmbr0"
  }
  features {
    nesting = true
    keyctl  = true
  }
}
