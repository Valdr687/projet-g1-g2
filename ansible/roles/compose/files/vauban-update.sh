#!/bin/bash
# Watchtower-like update of the Vauban stack: pull the images, then recreate the
# services whose container still runs an older image. podman-compose up alone
# only recreates a container when its compose configuration changes.
set -euo pipefail
cd /home/podman/vauban

compose=(podman-compose --env-file vauban.env)

"${compose[@]}" pull

outdated=()
for id in $(podman ps --all --filter label=io.podman.compose.project=vauban --format '{{.ID}}'); do
    image=$(podman container inspect --format '{{.ImageName}}' "$id")
    if [ "$(podman container inspect --format '{{.Image}}' "$id")" != "$(podman image inspect --format '{{.Id}}' "$image")" ]; then
        outdated+=("$(podman container inspect --format '{{index .Config.Labels "com.docker.compose.service"}}' "$id")")
    fi
done

if [ ${#outdated[@]} -eq 0 ]; then
    echo "All services are up to date"
    exit 0
fi

echo "Recreating services with a newer image: ${outdated[*]}"
# Dependents (frontend after api, api after migrate) are recreated by podman-compose
"${compose[@]}" up -d --force-recreate "${outdated[@]}"
