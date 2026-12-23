#!/usr/bin/env bash
# Run as an unprivileged user. Fetch static files only, never repository scripts.
set -euo pipefail
umask 022
cd /var/www/kepler-docs
exec 9>.lock
flock -n 9
export GIT_TERMINAL_PROMPT=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
url=https://github.com/WillGle/homelab.git
revision=$(git ls-remote --exit-code "$url" refs/heads/docs-site | cut -f1)
[[ $revision =~ ^[0-9a-f]{40}$ ]]
old=$(readlink current || true)
if [[ $old == "$revision" ]]; then exit 0; fi
if [[ -n $old ]]; then [[ $old =~ ^[0-9a-f]{40}$ && -d $old ]]; fi
work=$(mktemp -d .build.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
git clone --quiet --depth 1 --single-branch --branch docs-site --no-tags "$url" "$work/site"
test "$(git -C "$work/site" rev-parse HEAD)" = "$revision"
rm -rf -- "$work/site/.git"
test -z "$(find "$work/site" -type l -print -quit)"
test -z "$(find "$work/site" -name '.*' -print -quit)"
test "$(du -sk "$work/site" | cut -f1)" -lt 51200
grep -q 'Kepler' "$work/site/index.html"
test -s "$work/site"/mermaid-*.min.js
if [[ -e $revision ]]; then
    diff -qr "$work/site" "$revision" >/dev/null
else
    mv "$work/site" "$revision"
fi
switch() {
    ln -s "$1" "$work/link"
    mv -Tf "$work/link" "$2"
}
if [[ -n $old ]]; then switch "$old" previous; fi
switch "$revision" current
if [[ -e /etc/caddy/homelab.caddy ]]; then
    if ! curl -fsS --max-time 8 -H 'Host: homelab.gleworks.io.vn' http://127.0.0.1/ -o "$work/served" ||
        ! cmp -s "$work/served" "$revision/index.html"; then
        if [[ -n $old ]]; then switch "$old" current; else unlink current; fi
        exit 1
    fi
fi
for dir in *; do
    if [[ $dir =~ ^[0-9a-f]{40}$ && $dir != "$revision" && $dir != "$old" && -d $dir && ! -L $dir ]]; then
        rm -rf -- "$dir"
    fi
done
