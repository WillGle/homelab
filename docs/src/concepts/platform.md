# Platform architecture

**Purpose and scope.** Owns site roles, system context and the current/target distinction. Current views use the 2026-11-29 [inventory](../reference/discovery-evidence.md). Target capabilities remain **PROPOSED**. See [reliability](reliability.md) and the [ADR catalog](../decisions/README.md).

## Physical infrastructure topology

**Current · physical sites and uplinks.** Solid links were observed. Dotted links mark an unverified attachment.

```mermaid
flowchart LR
    WAN["Internet and upstream providers"]
    subgraph VN["Vietnam · primary site"]
        VL["Shared Ethernet LAN and gateway"]
        M["pve-mini · always-on"]
        R["pve-hp-ryzen · always-on"]
        G["5600X / RTX 2060 · on-demand, documented"]
        M --- VL
        R --- VL
        G -.-|"Attachment unknown"| VL
    end
    subgraph CA["Canada · independent site"]
        CL["Ethernet and IPv6 uplink"]
        L["pve-lenovo-m920q · always-on"]
        L --- CL
    end
    VL --- WAN
    CL --- WAN
```

The operator administers the Canadian hardware, PVE host, host network configuration and guests. ISP and upstream administration are UNKNOWN. Vietnam's always-on hosts share a LAN and site. Separate switch and power feeds are unverified.

## Current platform architecture

**Current · verified service and recovery boundaries.** Arrows show an active
service path, the manual recovery point or a bounded probe, as labeled.

```mermaid
flowchart LR
    U["Internet user"] --> CF["Cloudflare edge"]
    subgraph VN["Vietnam"]
        subgraph M["Mini · standalone"]
            GW["Public gateway"]
            P["OpenBranch production"]
            O["Local metrics"]
            N["Staging and other workloads"]
        end
        subgraph R["Ryzen · single-node cluster"]
            B["Verified production data point"]
            X["Stopped restore guest"]
        end
    end
    subgraph CA["Canada"]
        L["Lenovo · standalone PVE<br/>Verified on-demand public probe"]
    end
    CF --> GW --> P
    P -->|"2026-11-29 capture"| A["Operator receiver"]
    A -->|"Checksum-verified copy"| B
    L -->|"Public /blog sample"| CF
```

## Target platform architecture

**PROPOSED · service and recovery boundaries.** Solid lines show established
execution or traffic paths. Dashed lines show candidate paths and the local
HA boundary. Rounded boxes indicate virtual workloads or services.

```mermaid
flowchart TB
    U["Internet users"] --> E["Cloudflare Tunnel"]
    O["Operator management<br/>Terraform (VN) · Ansible · Proxmox Web UI"]
    subgraph VN["Vietnam · primary site"]
        subgraph HA["Local HA · BLOCKED_DEPENDENCY"]
            subgraph M["pve-mini · always on"]
                GW(["Caddy / ingress"]) --> P(["Production guests"])
                P --> S[("Guest storage")]
            end
            subgraph R["pve-hp-ryzen · always on"]
                RS[("Candidate replica")] -.-> RR(["Recovery guests"])
            end
            S -.->|"Local replication"| RS
        end
        Q["Independent quorum vote<br/>Location open"] -.- HA
        GPU["5600X / RTX 2060 · on demand<br/>Non-critical batch work"]
    end
    subgraph CA["Canada · independent site"]
        subgraph L["pve-lenovo-m920q · always on"]
            B[("Versioned off-site backup<br/>BLOCKED_APPROVAL")] -.->|"Restore"| D(["Recovery origin"])
            OBS(["Independent monitoring guest<br/>BLOCKED_APPROVAL"])
        end
    end
    E --> GW
    E -.->|"Local failover"| RR
    E -.->|"Geographic failover"| D
    S -.->|"Asynchronous backups"| B
    OBS -.->|"Public probe"| E
    O --> VN
    O --> CA
    style HA stroke-dasharray: 5 5
```

First prove independent restore and alert delivery. The Vietnam HA pair and
Canada recovery origin depend on the [reliability gates](reliability.md) and
[roadmap](../roadmap.md).
