#!/bin/sh
# Crea el .env local con claves aleatorias. No reemplaza uno existente.
set -eu
cd "$(dirname "$0")/.."
[ -f .env ] && exit 0
umask 077
clave() { od -An -N"$1" -tx1 /dev/urandom | tr -d ' \n'; }
sed -e "s/^SECRET_KEY=.*/SECRET_KEY=$(clave 40)/" \
    -e "s/^DB_PASSWORD=.*/DB_PASSWORD=$(clave 20)/" .env.example > .env
echo "Archivo .env creado."
