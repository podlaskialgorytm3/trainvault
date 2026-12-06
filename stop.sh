#!/usr/bin/env bash
# Zatrzymuje bazę (dane zostają). Z flagą --purge usuwa też kontener i dane.
docker stop trainvault-db
[ "$1" = "--purge" ] && docker rm -f trainvault-db
exit 0
