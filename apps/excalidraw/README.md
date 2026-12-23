# Kepler drawing board

The public editor runs in unprivileged CT 111 on Mini. Drawings are created
and exported as `.excalidraw` files to the user's own device. The service
keeps no drawing files and creates no sign-in session.

## Current access

On 23 December 2026, the public editor returned 200. The legacy file service
and its Cloudflare Access application are scheduled for removal after the P0
change gate. Until then, the gateway route `/files/*` returns 404 and no new
drawing is uploaded to the server.

## Routing

Use the Cloudflare Tunnel on CT 100. Set the hostname to `draw.gleworks.io.vn`,
leave the path empty and set the service to `http://127.0.0.1:80`.
Preserve the original Host header. Caddy returns 404 for `/files/*` and
forwards the editor to port 13111. The SSH relay connects loopback port 13111
to 8080 on CT 111. Set GATEWAY_IP in the relay unit to the private address
of CT 100. Keep host key checks enabled.

## No server-side storage

The editor has no upload route, no shared collaboration server and no
long-lived session. The browser may keep local state, but saving to a device
uses the editor's normal export action. Do not add a file upload route or a
Cloudflare Access application for Draw.

The legacy `/srv/draw` volume and Mini's `/var/backups/kepler-draw` archives
are retained only for old recovery points. They are not used for new
drawings.

Run `python3 tests/static/test-draw.py` from the repository root. The test
checks that the route, relay and application declaration expose only the
public editor and reject `/files/*`.

## Restore a legacy drawing

On Mini, run the reviewed restore script with a trusted legacy archive and a
new directory under a private parent. Never restore directly into `/srv/draw`.

```sh
python3 restore.py /var/backups/kepler-draw/YYYY-MM-DD.tar.gz /root/draw-recovery
```

The script checks names, file types, sizes, drawing structure and gzip
integrity. It refuses an existing destination. Check each legacy drawing in
the editor and remove the temporary recovery copy after verification.
