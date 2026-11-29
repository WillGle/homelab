# Storage architecture

**Purpose and scope.** Owns persistence boundaries and replication options. See [actual storage](../inventory/storage.md), [backup retention and restore](backup-and-dr.md) and [storage ADR](../decisions/ADR-003-storage.md). Current volumes are **OBSERVED**. Replication and offline retention options are **PROPOSED**.

## Storage and replication topology

**Current and proposed · volumes, device failure domains and candidate copies.** Solid edges show current backing. Dotted edges show an unselected future path.

```mermaid
flowchart LR
    subgraph VN["Vietnam"]
        subgraph M["Mini"]
            W["108 · database and originals"] --> S["mini-sata · LVM-thin"] --> D["SATA SSD"]
            Q["101 · research DB volume"] --> N["local-lvm · LVM-thin"] --> V["Boot NVMe"]
        end
        subgraph R["Ryzen"]
            L["Restore guest · LVM-thin"] --> RD["SATA SSD"]
            B["Historical archives · host root"] --> RD
            RR["Candidate replica storage"]
        end
    end
    subgraph CA["Canada"]
        subgraph H["Lenovo"]
            C["Candidate independent backup storage"]
        end
    end
    S -.->|"Candidate replicated storage path"| RR
    W -.->|"Candidate versioned data copies"| C
```

A failed Mini SATA SSD affects all Mini guest roots even with its NVMe boot disk intact. A failed Ryzen SATA SSD affects both the available restore guest and archives on Ryzen. Track thin data and metadata growth, filesystem reserve and free restore workspace separately. Preserve any existing USB data before assigning devices. Keep shared files and media independent of required production state. Compare application backups, replicated local guest volumes and shared storage using the measured IO, lag and failure budget in the ADR.
