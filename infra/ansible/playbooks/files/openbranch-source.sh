# Run through a restricted SSH forced command or an operator's manual SSH session.
set -euo pipefail
if [[ -v SSH_ORIGINAL_COMMAND ]]; then
    if [[ ! $SSH_ORIGINAL_COMMAND =~ ^plank-openbranch-v1\ (config|ingress|runtime|database|roles|references|originals|images)$ ]]; then
        exit 2
    fi
    set -- "${BASH_REMATCH[1]}"
fi
test "$#" -eq 1
test "$(hostname -s)" = pve-mini

case "$1" in
    config)
        tar -C / -cf - etc/pve/lxc/{100,108}.conf
        ;;
    ingress)
        pct exec 100 -- tar -C / -cf - etc/caddy etc/cloudflared \
            etc/systemd/system/cloudflared.service root/.ssh/authorized_keys \
            etc/ssh/sshd_config etc/ssh/sshd_config.d \
            var/lib/openbranch-origin/.ssh/authorized_keys
        ;;
    runtime)
        pct exec 108 -- tar -C / -cf - opt/openbranch-prod/.env \
            opt/openbranch-prod/docker-compose{,.override}.yml \
            etc/openbranch-origin etc/systemd/system/openbranch-origin.service
        ;;
    database|roles|references|originals|images)
        pct exec 108 -- bash -s -- "$1" <<'GUEST'
set -euo pipefail
test "$(hostname -s)" = openbranch-prod
db=openbranch-prod-db-1
case "$1" in
    database)
        docker exec "$db" sh -ec '
            test "$POSTGRES_DB" = openbranch_prod
            exec nice -n 10 pg_dump --lock-wait-timeout=3000 -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"
        '
        ;;
    roles)
        docker exec "$db" sh -ec '
            exec pg_dumpall --globals-only --no-role-passwords -U "$POSTGRES_USER"
        '
        ;;
    references)
        docker exec -i "$db" sh -ec '
            exec psql -XqAt -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"
        ' <<'SQL'
BEGIN READ ONLY;
COPY (
    SELECT v.checksum, v.object_key
    FROM file_versions v JOIN materials m ON m.id = v.material_id
    WHERE m.purged_at IS NULL
    ORDER BY v.object_key
) TO STDOUT;
ROLLBACK;
SQL
        ;;
    originals)
        volume=$(docker volume inspect --format '{{.Mountpoint}}' openbranch_prod_originals)
        cd "$volume"
        find . -maxdepth 1 -type f -name '*.original' -print0 | sort -z |
            nice -n 10 tar --null -T - -cf -
        ;;
    images)
        for name in openbranch-prod-{db,web,worker}-1; do
            image=$(docker inspect --format '{{.Image}}' "$name")
            printf '%s\t' "$name"
            docker image inspect --format '{{.Id}} {{json .RepoDigests}}' "$image"
        done
        ;;
esac
GUEST
        ;;
    *) exit 2 ;;
esac
