#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'

# Defaults (override with flags)
REMOTE_USER="jack"
REMOTE_HOST="192.168.0.120"
REMOTE_BASE="/home/projects/automated_greenhouse"
LOCAL_BASE=""   # if empty, will default to current working dir
LOGFILE="./deploy.log"
DEFAULT_SERVICES="api.service,monitor.service"

RESTART=false
SERVICES="$DEFAULT_SERVICES"

usage() {
  cat <<EOF
Usage: $0 [--local PATH] [--restart] [--host HOST] [--user USER] [--services svc1,svc2]
  --local PATH        Local base directory containing files (default: current dir)
  --restart           Restart services on the remote host after deploy
  --host HOST         Remote host (default: ${REMOTE_HOST})
  --user USER         Remote user (default: ${REMOTE_USER})
  --services LIST     Comma-separated systemd service names to restart (default: ${DEFAULT_SERVICES})
  -h, --help          Show this help
EOF
  exit 1
}

while [ $# -gt 0 ]; do
  case "$1" in
    --local) LOCAL_BASE="$2"; shift 2 ;;
    --restart) RESTART=true; shift ;;
    --host) REMOTE_HOST="$2"; shift 2 ;;
    --user) REMOTE_USER="$2"; shift 2 ;;
    --services) SERVICES="$2"; shift 2 ;;
    -h|--help) usage ;;
    *) echo "Unknown arg: $1"; usage ;;
  esac
done

# If LOCAL_BASE not provided, use current directory
if [ -z "$LOCAL_BASE" ]; then
  LOCAL_BASE="$(pwd)"
fi

FILES=(
  "monitor.py src/core"
  "read_adc_smbus.py src/drivers/ADC_26_click"
  #"temp_and_hum_23_click.py src/drivers/temp_hum_23_click"
  "index.html web"
  "app.js web"
  "app.py src/api"
  "run_greenhouse.sh")
  

echo "Deploy started: $(date)" | tee -a "$LOGFILE"
echo "Local base: $LOCAL_BASE" | tee -a "$LOGFILE"

# SSH check
echo "Checking SSH connectivity to ${REMOTE_USER}@${REMOTE_HOST}..." | tee -a "$LOGFILE"
if ! ssh -o BatchMode=yes -o ConnectTimeout=5 "${REMOTE_USER}@${REMOTE_HOST}" 'echo ok' >/dev/null 2>&1; then
  echo "Note: passwordless SSH not available or host unreachable. You may be prompted for a password." | tee -a "$LOGFILE"
fi

for entry in "${FILES[@]}"; do
  local_file="$(echo "$entry" | awk '{print $1}')"
  remote_rel="$(echo "$entry" | awk '{print $2}')"
  src_path="${LOCAL_BASE%/}/${local_file}"
  dest_dir="${REMOTE_BASE}/${remote_rel}"

  if [ ! -f "$src_path" ]; then
    echo "ERROR: local file not found: $src_path" | tee -a "$LOGFILE"
    exit 2
  fi

  echo "Ensuring remote directory exists: ${dest_dir}" | tee -a "$LOGFILE"
  ssh "${REMOTE_USER}@${REMOTE_HOST}" "mkdir -p '${dest_dir}'" || { echo "ERROR: failed to create remote directory ${dest_dir}" | tee -a "$LOGFILE"; exit 3; }

  echo "Copying $src_path -> ${REMOTE_USER}@${REMOTE_HOST}:${dest_dir}/" | tee -a "$LOGFILE"
  scp -q "$src_path" "${REMOTE_USER}@${REMOTE_HOST}:${dest_dir}/" || { echo "ERROR: scp failed for $src_path" | tee -a "$LOGFILE"; exit 4; }

  echo "OK: $local_file" | tee -a "$LOGFILE"
done

if [ "$RESTART" = true ]; then
  IFS=',' read -r -a svc_array <<< "$SERVICES"
  echo "Restarting services on ${REMOTE_USER}@${REMOTE_HOST}: ${SERVICES}" | tee -a "$LOGFILE"
  remote_cmd="set -e; echo 'Running remote restart commands';"
  for svc in "${svc_array[@]}"; do
    svc_trimmed="$(echo "$svc" | xargs)"
    remote_cmd+=" echo 'Restarting ${svc_trimmed}'; sudo systemctl restart ${svc_trimmed} || { echo 'FAILED: restart ${svc_trimmed}'; exit 5; }; sudo systemctl status ${svc_trimmed} --no-pager -n 5 || true;"
  done
  if ssh "${REMOTE_USER}@${REMOTE_HOST}" "${remote_cmd}"; then
    echo "Services restarted successfully" | tee -a "$LOGFILE"
  else
    echo "ERROR: failed to restart one or more services on remote host" | tee -a "$LOGFILE"
    exit 6
  fi
fi

echo "Deploy finished: $(date)" | tee -a "$LOGFILE"
echo "Summary written to $LOGFILE"
