# What I host

## Everyday services

- [OpenBranch](https://openbranch.link) runs on my main server. I keep a separate copy for testing changes.
- [Draw](https://draw.gleworks.io.vn) is a whiteboard powered by Excalidraw. I host the editor. Drawings stay on the device that created them.
- Navidrome lets me stream my music collection.

I use Prometheus to collect metrics and Grafana to see how the lab is running.

## On the test server

I'm trying out OpenCloud for files and Forgejo for Git repositories. Both
can use Kanidm for sign-in. Zot stores container images and uses a separate
login.

[See how a request reaches OpenBranch](architecture.md)
