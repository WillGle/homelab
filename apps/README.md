# Applications

Application source and build pipelines stay with their application repositories.
These directories record the deployment boundary of each workload. Import a
reviewed deployment specification when its live configuration and owner can be
identified. The [workload inventory](../docs/src/reference/workloads.md) owns
observed placement and runtime status.

- [OpenBranch](openbranch/README.md)
- [Excalidraw](excalidraw/README.md)
- [Media and music](media-music/README.md)
- [OpenCloud, Zot and Forgejo](platform-services/README.md)

Ingress, monitoring, backup, Docker host configuration and runner infrastructure
belong to [the platform](../docs/src/concepts/management.md).
