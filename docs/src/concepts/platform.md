# Platform architecture

**Purpose and scope.** Owns site roles, system context and the current/target distinction. The [discovery evidence](../reference/discovery-evidence.md) includes the 2026-12-23 node refresh and earlier infrastructure observations. Target capabilities remain **PROPOSED**. See [reliability](reliability.md) and the [ADR catalog](../decisions/index.md).

## Physical infrastructure topology

**Current · physical sites and uplinks.** Solid links were observed. Dotted links mark an unverified attachment.

```mermaid
flowchart LR
    WAN["Internet and upstream providers"]
    subgraph VN["Vietnam · primary site"]
        VL["Shared Ethernet LAN and gateway"]
        M["pve-mini · always-on"]
        R["pve-hp-ryzen · always-on"]
        G["5600X / MI50 · on-demand, documented"]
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
path, a scheduled recovery point or a bounded probe, as labeled.

```mermaid
flowchart LR
    U["Internet user"] --> CF["Cloudflare DNS, proxy and TLS · verified<br/>Free-only policy, account tier UNKNOWN"]
    subgraph VN["Vietnam"]
        subgraph M["Mini · standalone"]
            GW["100 · observed Tunnel connector and Caddy"]
            P["108 · production workload"]
            O["103 · local metrics"]
            N["CT 106 rollback copy · stopped"]
            D["111 · auxiliary service"]
            A102["102 · CI runner guest"]
        end
        subgraph R["Ryzen · single-node cluster"]
            B["Verified production data point"]
            S106["106 · staging workload"]
            V110["VM 110 · platform staging"]
            X["107 · stopped restore guest"]
        end
    end
    subgraph CA["Canada"]
        L["Lenovo · standalone PVE, no guests<br/>Previously verified on-demand public probe"]
    end
    GW -->|"SSH relay"| D
    CF --> GW -->|"Reverse SSH relay"| P
    P -->|"2026-12-22 capture"| A["Operator receiver"]
    A -->|"Checksum-verified copy"| B
    L -->|"Public probe sample"| CF
```

## Target platform architecture

**PROPOSED · service and recovery boundaries.** Solid lines show established
execution or traffic paths. Dashed lines show candidate paths and the local
HA boundary. Rounded boxes indicate virtual workloads or services.

```mermaid
flowchart TB
    U["Internet users"] --> E["Cloudflare Free-only edge<br/>DNS, TLS, CDN, DDoS and WAF"]
    E --> TV["Vietnam Tunnel"]
    O["Operator management<br/>Terraform (VN) · Ansible · Proxmox Web UI"]
    CI["GitHub-hosted CI/CD"]
    subgraph VN["Vietnam · primary site"]
        subgraph HA["Local HA · BLOCKED_DEPENDENCY"]
            subgraph M["pve-mini · always on"]
                GW(["Caddy / ingress"]) --> P(["Production workloads"])
                P --> S[("Guest storage")]
            end
            subgraph R["pve-hp-ryzen · always on"]
                RS[("Candidate replica")] -.-> RR(["Recovery guests"])
            end
            S -.->|"Local replication"| RS
        end
        ST["Ryzen · staging"]
        Q["Independent quorum vote<br/>Location open"] -.- HA
        GPU["5600X / MI50 · on demand<br/>Non-critical batch work"]
    end
    subgraph CA["Canada · independent site"]
        subgraph L["pve-lenovo-m920q · always on"]
            B[("Versioned off-site backup<br/>BLOCKED_APPROVAL")] -.->|"Restore"| D(["Recovery origin"])
            OBS(["Independent monitoring guest<br/>BLOCKED_APPROVAL"])
        end
    end
    TV --> GW
    CI -.->|"Deploy pinned artifact or revision"| ST
    ST -.->|"Promote after staging checks pass"| P
    TV -.->|"Redundant connector after origin validation"| CG["Candidate VN connector and Caddy on Ryzen"]
    CG -.->|"Same active origin through a private path"| P
    E -.->|"Approved DNS switch after fencing"| TC["Canada Tunnel"]
    TC -.-> D
    S -.->|"Asynchronous backups"| B
    OBS -.->|"Public probe"| E
    OBS -.->|"Direct SMTP or REST"| MAIL["Email Sending · PROPOSED<br/>Verified operator destinations"]
    W["Optional scheduled edge check"] -.->|"Supplementary probe"| E
    W -.->|"Bounded notifications"| MAIL
    O --> VN
    O --> CA
    O -.->|"Reviewed traffic switch"| E
    style HA stroke-dasharray: 5 5
```

Canada owns independent observability and recovery. A scheduled watchdog is
optional and its quota only affects its own signal. Geographic switching
requires a verified origin, fencing and an operator-approved DNS change.
VN connector redundancy covers connector failure after origin-path
validation. The same active origin still shares Mini's failure domain.
See the [edge policy](../decisions/ADR-008-edge-free-only.md),
[reliability gates](reliability.md) and [roadmap](../roadmap.md).
