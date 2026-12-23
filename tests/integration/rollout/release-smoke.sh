#!/usr/bin/env bash
set -euo pipefail
umask 077
export ANSIBLE_LOCAL_TEMP=${ANSIBLE_LOCAL_TEMP:-/tmp/kepler-ansible}
dir=$(mktemp -d /tmp/kepler-release-XXXXXXXX)
name="test-$(basename "$dir" | tail -c 9 | tr '[:upper:]' '[:lower:]')"
image=caddy@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0
green_image=caddy@sha256:4c6e91c6ed0e2fa03efd5b44747b625fec79bc9cd06ac5235a779726618e530d
gateway=
network=
mkdir "$dir/routes"
function clean_release() {
    if [[ -n ${gateway:-} ]]; then docker rm -fv "$gateway" >/dev/null; fi
    for slot in blue green; do
        file="$dir/$name/$slot/compose.yml"
        if [[ -e $file ]]; then docker compose -p "kepler-$name-$slot" -f "$file" down -v; fi
    done
    if [[ -n ${network:-} ]]; then docker network rm "$network" >/dev/null; fi
    rm -rf -- "$dir"
}
trap clean_release EXIT
printf '[kepler_candidates]\nkepler-local-test ansible_connection=local ansible_python_interpreter=%s\n' "$(command -v python3)" >"$dir/hosts"
function candidate() {
    local pin=$image
    if [[ $1 == green ]]; then pin=$green_image; fi
    ansible-playbook -i "$dir/hosts" infra/ansible/playbooks/release-compose.yml \
        -e "release_root=$dir release_name=$name release_image=$pin release_memory_mib=128 release_cores=0.5" \
        -e "release_slot=$1 release_health=$2 release_port=80" >"$dir/$1.log"
}
candidate blue / || { tail -12 "$dir/blue.log"; exit 1; }
candidate blue /
grep -E 'changed=0 .*failed=0' "$dir/blue.log"
function mark_slot() {
    docker compose -p "kepler-$name-$1" -f "$dir/$name/$1/compose.yml" \
        exec -T app sh -c 'echo "$1" > /usr/share/caddy/index.html' sh "$1"
}
function render_route() {
    printf ':80 {\n\treverse_proxy %s:80\n}\n' "$1"
}
function check_route() {
    local body
    body=$(curl --noproxy '*' -fsS --max-time 3 http://127.0.0.1:18950/)
    [[ $body == "$1" ]]
}
function switch_route() {
    render_route "$1" >"$dir/next"
    docker exec -i "$gateway" caddy validate --config - --adapter caddyfile <"$dir/next"
    docker exec -i "$gateway" caddy reload --config - --adapter caddyfile <"$dir/next"
    check_route "$1"
    mv "$dir/next" "$dir/routes/Caddyfile"
}
function check_startup() {
    curl --noproxy '*' -fsS --retry 4 --retry-all-errors --max-time 3 http://127.0.0.1:18950/ -o /dev/null
    check_route "$1"
}
mark_slot blue
network=$(docker network create "kepler-$name-route")
for slot in blue green; do
    if [[ $slot == green ]]; then
        if candidate green /no-such-candidate; then exit 1; fi
        grep -q '404' "$dir/green.log"
        check_route blue
        candidate green /
        mark_slot green
    fi
    container=$(docker compose -p "kepler-$name-$slot" -f "$dir/$name/$slot/compose.yml" ps -q app)
    actual=$(docker inspect --format '{{.Image}}' "$container")
    if [[ $slot == blue ]]; then
        blue_id=$actual
        [[ $actual == "$(docker image inspect --format '{{.Id}}' "$image")" ]]
    else
        [[ $actual != "$blue_id" && $actual == "$(docker image inspect --format '{{.Id}}' "$green_image")" ]]
    fi
    docker network connect --alias "$slot" "kepler-$name-route" "$container"
    if [[ $slot == blue ]]; then
        render_route blue >"$dir/routes/Caddyfile"
        gateway=$(docker run -d --network "kepler-$name-route" -p 127.0.0.1:18950:80 \
            -v "$dir/routes:/etc/caddy:ro" "$image")
        check_startup blue
    fi
done
switch_route green
docker restart "$gateway" >/dev/null
check_startup green
switch_route blue
docker compose -p "kepler-$name-green" -f "$dir/$name/green/compose.yml" stop
check_route blue
docker restart "$gateway" >/dev/null
check_startup blue
echo 'The route returned to blue and stayed available after green stopped.'
