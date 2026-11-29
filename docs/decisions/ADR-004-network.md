# ADR-004 · Native IPv6 and overlay transport

**Decision · PROPOSED.** Retain the working native IPv6 plus Tailscale management model in Canada while evaluating dependency compatibility and direct transport.

**Purpose, context and problem.** Provide predictable independent management, monitoring and backup paths across unlike native address families. [Network design](../architecture/networking.md)

**Constraints and evidence.** Canada IPv6 egress and public HTTPS are verified. Tailscale management is working but relayed between sites. Current LAN controls, upstream ownership, sustained WAN throughput and public IPv6 exposure are incompletely evidenced. [Network inventory](../inventory/network.md)

**Alternatives and trade-offs.** Keep IPv6-only native operation with tailnet IPv4 for private services, accepting relay variability and dependency checks. Obtain dual-stack where a measured compatibility gap and upstream support justify it. Evaluate direct Tailscale with verified compatible endpoints and controlled firewall/NAT behavior. Retain DERP as a fallback if target transfer and alert windows tolerate it. Subnet routing adds guest reachability alongside an expanded trust boundary and needs an explicit requirement.

**Consequences and reconsideration.** Test IPv6 dependencies, off-site backup transfer and independent notification, plus ACL and management exposure review. Reopen if relayed operations fail measured recovery windows, a dependency is IPv4-only, or upstream changes become authorized and measurable.
