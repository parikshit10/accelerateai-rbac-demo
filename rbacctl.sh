#!/usr/bin/env bash
# AccelerateAI RBAC demo control (run from the Mac, in this project dir).
# Reads IP + LOGIN_PASS from ./.env, drives the hermes container over SSH.
#
#   ./rbacctl.sh status              # show current mode / roles / allowed users
#   ./rbacctl.sh preview [phone2]    # OFFLINE: what tools each phone would get (no restart)
#   ./rbacctl.sh capture             # list recent Telegram user IDs (find phone2's ID)
#   ./rbacctl.sh setup               # TELEGRAM_ALLOWED_USERS=* so both phones can talk (+restart)
#   ./rbacctl.sh off                 # NON-RBAC: both phones full access (+restart)
#   ./rbacctl.sh on <phone2_id>      # RBAC: phone1 admin, phone2 restricted (+restart)
#   ./rbacctl.sh logs                # live-tail RBAC / inbound / response lines (Ctrl-C to stop)
#   ./rbacctl.sh revert-hard         # restore pre-session config + run.py from backups (+restart)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="$HERE/.env"
CONTAINER="hermes-agent-u1ly-hermes-agent-1"
PY="/opt/hermes/.venv/bin/python /opt/data/demo/rbacctl.py"

[ -f "$ENV_FILE" ] || { echo "missing $ENV_FILE"; exit 1; }
IP="$(grep -E '^IP=' "$ENV_FILE" | head -1 | cut -d= -f2- | tr -d '[:space:]')"
export SSHPASS="$(grep -E '^LOGIN_PASS=' "$ENV_FILE" | head -1 | cut -d= -f2-)"
command -v sshpass >/dev/null || { echo "sshpass not found (brew install sshpass)"; exit 1; }

SSHOPTS="-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=15"
ssh_() { sshpass -e ssh $SSHOPTS "root@$IP" "$@" 2>/dev/null; }
py_()  { ssh_ "docker exec -i $CONTAINER $PY $*"; }

restart_() {
  echo "  restarting gateway..."
  ssh_ "N=\$(docker exec $CONTAINER sh -c 'grep -c \"telegram connected\" /opt/data/logs/gateway.log 2>/dev/null' || echo 0); \
        docker restart $CONTAINER >/dev/null; \
        for i in \$(seq 1 45); do \
          M=\$(docker exec $CONTAINER sh -c 'grep -c \"telegram connected\" /opt/data/logs/gateway.log 2>/dev/null' || echo 0); \
          if [ \"\$M\" -gt \"\$N\" ]; then echo '  gateway back up (telegram reconnected)'; exit 0; fi; \
          sleep 2; \
        done; echo '  WARNING: gateway did not confirm reconnect in ~90s — check ./rbacctl.sh logs'"
}

cmd="${1:-status}"
case "$cmd" in
  status)   py_ status ;;
  preview)  py_ preview "${2:-}" ;;
  capture)  py_ capture ;;
  setup)    py_ allowall; restart_; echo; py_ status ;;
  off)      py_ off; restart_; echo "  => NON-RBAC (both phones full access)"; echo; py_ status ;;
  on)       [ -n "${2:-}" ] || { echo "usage: ./rbacctl.sh on <phone2_id>"; exit 1; }
            py_ on "$2"; restart_; echo "  => RBAC ON (phone2 $2 restricted)"; echo; py_ preview ;;
  logs)     ssh_ "docker exec -i $CONTAINER tail -n 40 -f /opt/data/logs/gateway.log" \
              | grep --line-buffered -E "RBAC|inbound message|response ready|denied|refus" || true ;;
  revert-hard) py_ revert_hard; restart_; echo; py_ status ;;
  *) echo "unknown command: $cmd"; sed -n '2,16p' "$0"; exit 1 ;;
esac
