# Platform architecture

**Purpose and scope.** Owns site roles, system context and the current/target distinction. Current views use the 2026-11-29 [inventory](../README.md). Target capabilities remain **PROPOSED**. See [reliability](reliability.md) and the [ADR catalog](../decisions/README.md).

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

**Current · deployed service and recovery boundaries.** Solid arrows are an active service path. The dashed arrow is a historical manual archive transfer.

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
            B["Historical archives"]
            X["Stopped restore guest"]
        end
    end
    subgraph CA["Canada"]
        L["Lenovo · standalone PVE, no guests"]
    end
    CF --> GW --> P
    P -.->|"Manual recovery point"| B
```

## Target platform architecture

**PROPOSED · capability boundaries.** Dashed links mark intended capabilities. Ingress and storage technologies await the ADRs.

```mermaid
flowchart LR
    U["Users"] -.-> E["Public HTTPS ingress"]
    subgraph VN["Vietnam · local recovery boundary"]
        M["Mini · primary production and ingress"]
        R["Ryzen · candidate local recovery"]
        Q["Independent quorum vote · location open"]
        G["On-demand GPU · separate compute"]
        M -.->|"Local recovery copy"| R
        Q -.- M
        Q -.- R
    end
    subgraph CA["Canada · independent failure boundary"]
        subgraph L["Lenovo · candidate DR host"]
            B["Versioned off-site backup"]
            O["Independent public probe"]
            D["Candidate recovery origin"]
        end
        B -.-> D
    end
    E -.-> M
    E -.->|"After local recovery validation"| R
    E -.->|"After geographic recovery validation"| D
    M -.->|"Approved recovery points"| B
    O -.->|"HTTPS check"| E
```

First prove independent restore and alert delivery. A Vietnam HA pair and a Canada recovery origin are conditional design directions. See [roadmap](../planning/roadmap.md).
