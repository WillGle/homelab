#!/usr/bin/env bash
set -euo pipefail
umask 077

point=$(realpath -e -- "$1")
images=$(realpath -e -- "$2")
recipients=$(realpath -e -- "$3")
destination=$(realpath -e -- "$4")
scripts=$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")
name=$(basename -- "$point")

if [[ ! $name =~ ^openbranch-prod-[0-9]{8}T[0-9]{15}Z$ ]]; then
    echo 'Expected a named OpenBranch production recovery point.' >&2
    exit 2
fi
if [[ ! -d $destination || ! -O $destination || $(stat -c %a "$destination") != 700 ]]; then
    echo 'Use an existing owner-only (0700) package destination.' >&2
    exit 2
fi

point_files=(database.dump roles.sql originals.tar references.tsv guests.tar
             runtime.tar ingress.tar images.tsv manifest.txt SHA256SUMS)
image_files=(openbranch-db-image.tar.gz openbranch-web-image.tar.gz openbranch-worker-image.tar.gz)
for file in "${point_files[@]}"; do
    [[ -f $point/$file && ! -L $point/$file ]]
done
for file in "${image_files[@]}" images.SHA256SUMS; do
    [[ -f $images/$file && ! -L $images/$file ]]
done
python3 "$scripts/verify-openbranch.py" "$point" --check-age --check-ingress --images "$images"

required_kib=$(du -ck -- "${point_files[@]/#/$point/}" "${image_files[@]/#/$images/}" | awk 'END {print $1}')
available_kib=$(df -Pk -- "$destination" | awk 'END {print $4}')
if (( available_kib < required_kib + 16384 )); then
    echo 'Package destination has insufficient free space.' >&2
    exit 2
fi

package="$destination/$name.tar.age"
partial=$(mktemp "$destination/.openbranch-seal.XXXXXX")
trap 'rm -f -- "$partial"' EXIT
tar -cf - -C "$point" "${point_files[@]}" -C "$images" images.SHA256SUMS "${image_files[@]}" |
    age --encrypt --recipients-file "$recipients" --output "$partial"
# Publish the completed ciphertext without replacing an existing point.
ln -T -- "$partial" "$package"
sha256sum -- "$package"
