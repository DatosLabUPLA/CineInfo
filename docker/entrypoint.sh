#!/bin/sh
set -e

if [ ! -s /srv/cineinfo/data/db.sqlite3 ]; then
    echo >&2 'Falta db.sqlite3 en el volumen. Importa el respaldo antes de iniciar CineInfo.'
    exit 1
fi

su -s /bin/sh www-data -c 'python3.5 /app/manage.py check'
. /etc/apache2/envvars
set -u
mkdir -p "$APACHE_RUN_DIR" "$APACHE_LOCK_DIR"
exec /usr/sbin/apache2 -DFOREGROUND
