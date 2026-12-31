#!/bin/sh
set -eu

# Hydrate runtime secrets from Locket tmpfs without writing anything to disk
if [ -f /run/secrets/locket/secrets.env ]; then
  set -a
  # shellcheck disable=SC1091
  . /run/secrets/locket/secrets.env
  set +a
fi

exec "$@"
