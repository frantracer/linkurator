#!/usr/bin/env bash
# Usage:
#   db_backup.sh backup <env_file> [--with-embeddings]
#   db_backup.sh restore <env_file> [backup_file_name]
# If no file name is given to restore, the most recent backup in the bucket is used.
# By default the backup skips the data of the item embedding tables (their schema is kept),
# so a restored database re-embeds every item from scratch. Pass --with-embeddings to keep it.
set -euo pipefail

log() {
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"
}

usage() {
  echo "Usage: $0 backup <env_file> [--with-embeddings]" >&2
  echo "       $0 restore <env_file> [backup_file_name]" >&2
  exit 1
}

ACTION="${1:-}"
ENV_FILE="${2:-}"

if [ "$ACTION" != "backup" ] && [ "$ACTION" != "restore" ]; then
  usage
fi

if [ -z "$ENV_FILE" ]; then
  usage
fi

WITH_EMBEDDINGS=false
if [ "$ACTION" = "backup" ]; then
  case "${3:-}" in
    "") ;;
    --with-embeddings) WITH_EMBEDDINGS=true ;;
    *) usage ;;
  esac
fi

log "Loading environment from $ENV_FILE"
set -a
source "$ENV_FILE"
set +a

REQUIRED_VARS=(POSTGRES_USER POSTGRES_PASS R2_ACCOUNT_ID R2_ACCESS_KEY_ID R2_SECRET_ACCESS_KEY R2_BUCKET R2_BACKUP_PATH)
for VAR in "${REQUIRED_VARS[@]}"; do
  if [ -z "${!VAR:-}" ]; then
    echo "Missing required variable in $ENV_FILE: $VAR" >&2
    exit 1
  fi
done

# aws-cli reads these directly; exporting once here avoids repeating them on every call.
export AWS_ACCESS_KEY_ID="$R2_ACCESS_KEY_ID"
export AWS_SECRET_ACCESS_KEY="$R2_SECRET_ACCESS_KEY"

R2_ENDPOINT="https://${R2_ACCOUNT_ID}.r2.cloudflarestorage.com"
MAX_BACKUPS=5

# Normalize backup_path (e.g. "/develop") into a "develop/" key prefix so
# different environments sharing a bucket don't collide.
R2_PREFIX="${R2_BACKUP_PATH#/}"
R2_PREFIX="${R2_PREFIX%/}"
if [ -n "$R2_PREFIX" ]; then
  R2_PREFIX="${R2_PREFIX}/"
fi

if [ "$ACTION" = "backup" ]; then
  FILE_NAME="linkurator_db_dump_$(date +%Y%m%d%H%M%S).dump"
  KEY="${R2_PREFIX}${FILE_NAME}"

  # The cursor and queue are skipped along with the embeddings, otherwise a restored
  # database would consider the backfill done and never embed the items again.
  EXCLUDE_ARGS=()
  if [ "$WITH_EMBEDDINGS" = false ]; then
    EXCLUDE_ARGS=(
      --exclude-table-data=item_embeddings
      --exclude-table-data=item_embedding_queue
      --exclude-table-data=item_embedding_cursor
    )
  fi

  log "Dumping database 'main' to $FILE_NAME (with embeddings: $WITH_EMBEDDINGS)"
  docker exec -e PGPASSWORD="$POSTGRES_PASS" linkurator-postgres \
    pg_dump --username "$POSTGRES_USER" --format custom --dbname main "${EXCLUDE_ARGS[@]}" > "$FILE_NAME"

  log "Uploading backup to s3://${R2_BUCKET}/${KEY}"
  aws s3 cp "$FILE_NAME" "s3://${R2_BUCKET}/${KEY}" --endpoint-url "$R2_ENDPOINT"

  rm "$FILE_NAME"

  log "Backup uploaded: $KEY"

  log "Checking for old backups to prune (keeping last $MAX_BACKUPS)"
  EXISTING_FILES=$(aws s3 ls "s3://${R2_BUCKET}/${R2_PREFIX}" --endpoint-url "$R2_ENDPOINT" \
    | awk '{print $4}' | sort)

  OLD_FILES=$(echo "$EXISTING_FILES" | head -n -"$MAX_BACKUPS")

  if [ -z "$OLD_FILES" ]; then
    log "No old backups to prune"
  fi

  for OLD_FILE in $OLD_FILES; do
    OLD_KEY="${R2_PREFIX}${OLD_FILE}"
    aws s3 rm "s3://${R2_BUCKET}/${OLD_KEY}" --endpoint-url "$R2_ENDPOINT"

    log "Removed old backup: $OLD_KEY"
  done

  log "Backup complete"

elif [ "$ACTION" = "restore" ]; then
  FILE_NAME="${3:-}"

  if [ -z "$FILE_NAME" ]; then
    log "No backup file given; looking up the most recent backup in s3://${R2_BUCKET}/${R2_PREFIX}"
    FILE_NAME=$(aws s3 ls "s3://${R2_BUCKET}/${R2_PREFIX}" --endpoint-url "$R2_ENDPOINT" \
      | awk '{print $4}' | sort | tail -n 1)

    if [ -z "$FILE_NAME" ]; then
      echo "No backups found in s3://${R2_BUCKET}/${R2_PREFIX}" >&2
      exit 1
    fi
  fi

  KEY="${R2_PREFIX}${FILE_NAME}"
  LOCAL_FILE="$FILE_NAME"

  log "Downloading backup s3://${R2_BUCKET}/${KEY}"
  aws s3 cp "s3://${R2_BUCKET}/${KEY}" "$LOCAL_FILE" --endpoint-url "$R2_ENDPOINT"

  # Otherwise they reconnect mid-restore and the api would run its migrations on a half-restored database
  STOPPED_CONTAINERS=$(docker ps --format '{{.Names}}' --filter name='^linkurator-(api|processor)$')
  if [ -n "$STOPPED_CONTAINERS" ]; then
    log "Stopping $(echo $STOPPED_CONTAINERS)"
    docker stop $STOPPED_CONTAINERS > /dev/null
  fi

  # Dropping the whole database, rather than only the objects in the dump, keeps tables
  # created by migrations newer than the backup from surviving the restore
  log "Recreating database 'main'"
  docker exec -e PGPASSWORD="$POSTGRES_PASS" linkurator-postgres \
    psql --username "$POSTGRES_USER" --dbname postgres -v ON_ERROR_STOP=1 \
    -c 'DROP DATABASE IF EXISTS main WITH (FORCE)' -c 'CREATE DATABASE main'

  log "Restoring database 'main' from $LOCAL_FILE"
  docker exec -i -e PGPASSWORD="$POSTGRES_PASS" linkurator-postgres \
    pg_restore --username "$POSTGRES_USER" --no-owner --exit-on-error --dbname main < "$LOCAL_FILE"

  rm "$LOCAL_FILE"

  if [ -n "$STOPPED_CONTAINERS" ]; then
    log "Starting $(echo $STOPPED_CONTAINERS)"
    docker start $STOPPED_CONTAINERS > /dev/null
  fi

  log "Restored from: $KEY"
fi
