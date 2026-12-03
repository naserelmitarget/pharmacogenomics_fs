#!/usr/bin/env bash
# Pull the pinned PharmCAT container image and record its digest.
#
# Why a container rather than a jar: the PharmCAT release image bundles the
# allele definitions, the preprocessor, and the ~880 MB GRCh38 reference FASTA
# that the preprocessor otherwise downloads from Zenodo at first run. Pinning
# the image pins all of that together.
#
# Verified on 2026-12-01: pgkb/pharmcat:3.4.0 is a native linux/arm64 image and
# runs on this host. The host's docker bridge network is broken, so containers
# are run with --network none; PharmCAT needs no network.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/../config/config.sh"

pgx_need "${DOCKER_BIN}" docker

pgx_log "Pulling ${PHARMCAT_IMAGE} (this can take several minutes)"
"${DOCKER_BIN}" pull "${PHARMCAT_IMAGE}"

ARCH="$("${DOCKER_BIN}" image inspect "${PHARMCAT_IMAGE}" --format '{{.Architecture}}/{{.Os}}')"
DIGEST="$("${DOCKER_BIN}" image inspect "${PHARMCAT_IMAGE}" --format '{{index .RepoDigests 0}}' 2>/dev/null || echo 'no-digest')"
pgx_log "Image architecture: ${ARCH}"
[[ "${ARCH}" == "arm64/linux" ]] || pgx_log "WARNING: image is ${ARCH}, not arm64/linux. It may run under emulation, slowly."

VER="$("${DOCKER_BIN}" run ${DOCKER_COMMON_ARGS} "${PHARMCAT_IMAGE}" /pharmcat/pharmcat --version 2>&1 | head -1)"
pgx_log "Container reports: ${VER}"

cat > "${SCRIPT_DIR}/containers.lock.txt" <<LOCK
# Pinned container images. Generated $(date -u +'%Y-%m-%dT%H:%M:%SZ')
pharmcat_image=${PHARMCAT_IMAGE}
pharmcat_digest=${DIGEST}
pharmcat_architecture=${ARCH}
pharmcat_version_string=${VER}
LOCK
pgx_log "Wrote ${SCRIPT_DIR}/containers.lock.txt"
