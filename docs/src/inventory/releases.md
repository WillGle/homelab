# Application routes

Generated from app.yml and Compose. This table shows intended access. Check the running service before granting access. Draw uses Cloudflare Access. The owner upload test is pending.

| App | Owner | Environment | Host | ID | Route | Access | Guest port | Health |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| excalidraw | operator | production | pve-mini | 111 | draw.gleworks.io.vn/ | public | 8080 | / |
| excalidraw | operator | production | pve-mini | 111 | draw.gleworks.io.vn/files/ | owner | 8081 | / |
