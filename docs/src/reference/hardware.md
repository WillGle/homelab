# Physical hardware inventory

**Power readiness · 2026-11-29.** Mini and Lenovo report magic-packet
Wake-on-LAN enabled on the Ethernet NIC. Ryzen reports it disabled.
No power-loss or wake test was performed. UPS presence, shared outlets,
switch/router/ONT runtime and BIOS power-restoration policy require on-site
verification before relying on unattended recovery.

**Purpose and scope.** Owns machine identity, CPU, memory, expansion, PCIe and power capabilities. Disk assets and health belong to [storage inventory](storage.md). **OBSERVED** on 2026-11-29 at 05:04–05:06 UTC over SSH using `dmidecode`, `lscpu`, `lspci`, sysfs and `ethtool`. DMI, CPU and PCI enumeration was repeated via Ansible at 12:50 UTC on the three always-on hosts. See [physical topology](../concepts/platform.md#physical-infrastructure-topology).

| Host and site | Manufacturer and model | CPU and virtualization | Installed RAM and DIMM topology | GPU | IOMMU |
|---|---|---|---|---|---|
| `pve-mini`, Vietnam | HP EliteDesk 800 G3 DM 35W | Intel Core i5-6500T, x86-64, 4 cores / 4 threads, VT-x | 16 GB DDR4 at 2133 MT/s. DIMM1 16 GB CT16G4SFRA266.M16FRS, DIMM3 empty | Intel HD Graphics 530, integrated. Dedicated VRAM UNKNOWN | 10 kernel IOMMU groups |
| `pve-hp-ryzen`, Vietnam | HP EliteDesk 705 G4 DM 35W (TAA) | AMD Ryzen 5 PRO 2400GE, x86-64, 4 cores / 8 threads, AMD-V | 8 GB DDR4 at 2400 MT/s. DIMM1 8 GB HMA81GS6MFR8N-UH, DIMM3 empty | Radeon Vega integrated. Driver reports 1 GiB VRAM aperture | 4 kernel IOMMU groups |
| `pve-lenovo-m920q`, Canada | Lenovo ThinkCentre M920q, machine type 10RRS15400 | Intel Core i5-8500T, x86-64, 6 cores / 6 threads, VT-x | 16 GB DDR4 at 2666 MT/s. Channel A 8 GB RMSA3260ME78HAF-2666, Channel B 8 GB M471A1K43CB1-CTD, no free slots | Intel UHD Graphics 630, integrated. Dedicated VRAM UNKNOWN | 7 kernel IOMMU groups |
| Specialized node, Vietnam | DOCUMENTED custom/on-demand compute. Manufacturer, chassis and motherboard UNKNOWN | CPU model documented in canonical inventory. Live topology, extensions and IOMMU UNKNOWN | UNKNOWN | GPU model documented in canonical inventory. Board and VRAM UNKNOWN | UNKNOWN |

Firmware reports a 32 GB memory ceiling and two slots on each always-on host. Validate supported module combinations against the exact SKU before purchase. IOMMU groups establish enumeration. Device isolation, passthrough and reset behavior remain UNKNOWN.

| Host | NIC, PCIe endpoint capabilities and controllers | Expansion and limits | Wake-on-LAN |
|---|---|---|---|
| Mini | Intel I219-LM `8086:15e3` (1 GbE), Intel 8265/8275 Wi-Fi, Intel Q270/PCH SATA AHCI, Samsung NVMe controller, USB xHCI and integrated graphics | SATA and PCIe NVMe occupied. Firmware reports PCIe 3 ×1 and ×4 slot entries. Physical spare connectors and chassis fit UNKNOWN | NIC supports magic packet and advertises `g`. Cold wake is untested |
| Ryzen | Realtek RTL8111 family `10ec:8168` (1 GbE), Intel 7265 Wi-Fi, AMD 300-series SATA and FCH SATA AHCI, Raven Ridge PCIe bridges, Radeon and HDMI audio | SATA occupied. Firmware reports PCIe 3 ×1, ×4 and ×8 entries. Exact expansion connectors and NVMe fit UNKNOWN | NIC supports magic packet. Driver reports disabled (`d`) |
| Lenovo | Intel I219-LM `8086:15bb` (1 GbE), Intel Q370/PCH SATA AHCI, UHD graphics, USB xHCI and AMT/SOL interfaces enumerated | SATA occupied. Broader SKU options documented by Lenovo. Installed riser, NVMe slot availability under current chassis configuration and fit UNKNOWN. [Lenovo PSREF](https://psref.lenovo.com/syspool/Sys/PDF/ThinkCentre/ThinkCentre_M920_Tiny/ThinkCentre_M920_Tiny_Spec.pdf) | NIC supports magic packet and advertises `g`. Cold wake is untested |
| Specialized node | NIC, PCIe topology, disk controllers and device health UNKNOWN | GPU power, thermals, host OS, boot/storage topology and expansion UNKNOWN | UNKNOWN |

Metered wall power and UPS availability are UNKNOWN across all sites. NUT and apcupsd monitoring were inactive on the always-on hosts. Chassis 35 W labels identify the model class. If the specialized node becomes available, collect the same host facts plus `nvidia-smi` and confirm the board SKU, power and execution lifecycle. See [unknowns register](gap-analysis.md).

Git records the intended role, site, lifecycle and placement eligibility
for each node. Private provisioning records carry identifiers for the
specific machine. Use the [provisioning contract](../how-to/provisioning.md#provision-one-bare-metal-candidate)
to register a replacement with the same role before assigning placement.
