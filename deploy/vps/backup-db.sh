#!/usr/bin/env bash
# Take a compressed, verified database backup on the VPS before any change that runs a migration.
#
#   VPS_HOST=root@194.164.148.203 deploy/vps/backup-db.sh before-site-admin
#
# The label becomes part of the file name: /srv/oscenia/backups/<label>-<timestamp>.sql.gz (mode 600).
# There is no scheduled backup yet (see docs/GO-LIVE-STATUS.md); this is the manual safety net.
set -euo pipefail
HOST="${VPS_HOST:?set VPS_HOST, e.g. root@194.164.148.203}"
LABEL="${1:?give a label, e.g. before-site-admin}"
ssh "$HOST" LABEL="$LABEL" 'bash -s' <<'REMOTE'
set -euo pipefail
DB=$(grep '^DATABASE_URL=' /srv/oscenia/api.env | sed -E 's#.*/([^/?]+)(\?.*)?$#\1#')
F=/srv/oscenia/backups/${LABEL}-$(date +%Y%m%d-%H%M%S).sql.gz
nice -n 15 runuser -u postgres -- pg_dump -Fp "$DB" | gzip > "$F"
chown oscenia:oscenia "$F"; chmod 600 "$F"
gzip -t "$F" && echo "gzip ok"
echo "tables in dump: $(zcat "$F" | grep -c '^CREATE TABLE')"
ls -la "$F"
REMOTE
