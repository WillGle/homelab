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

variable "proxmox_endpoint" {
  type        = string
  description = "Canada Proxmox HTTPS endpoint with a trusted certificate."
}

provider "proxmox" {
  endpoint = var.proxmox_endpoint
  insecure = false
}

locals {
  canada     = yamldecode(file("${path.module}/../../../inventory/hosts.yml")).all.children.site_ca.children
  node       = one(keys(local.canada.ca_hypervisors.hosts))
  guest_name = one(keys(local.canada.ca_guests.hosts))
  guest      = local.canada.ca_guests.hosts[local.guest_name]
}

resource "proxmox_virtual_environment_download_file" "debian_template" {
  content_type       = "vztmpl"
  datastore_id       = "local"
  node_name          = local.node
  url                = "https://download.proxmox.com/images/system/debian-13-standard_13.6-1_amd64.tar.zst"
  checksum_algorithm = "sha512"
  checksum           = "4c0c27ca6ceab5ef0b84db57825a00f26157ef1854bafe97297813e1cbe8ecb8cc9c453cab6b3b0efe1ba193a50c47ece1e41d950e411b8730b835b71e9e754b"
}

# NOTE: guest is currently provisioned by Ansible
# (create-ca-monitoring-guest.yml) with these specs; Terraform
# adoption (import) is pending a trusted API endpoint setup.
resource "proxmox_virtual_environment_container" "monitoring" {
  description   = "Independent OpenBranch observability - Managed by Terraform"
  node_name     = local.node
  vm_id         = local.guest.vmid
  unprivileged  = true
  started       = true
  start_on_boot = true

  initialization {
    hostname = local.guest_name

    ip_config {
      ipv6 {
        address = "auto"
      }
    }
  }

  cpu {
    cores = 1
  }

  memory {
    dedicated = 2048
    swap      = 0
  }

  disk {
    datastore_id = "local-lvm"
    size         = 20
  }

  network_interface {
    bridge = "vmbr0"
    name   = "eth0"
  }

  operating_system {
    template_file_id = proxmox_virtual_environment_download_file.debian_template.id
    type             = "debian"
  }
}
