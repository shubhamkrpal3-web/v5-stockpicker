#!/usr/bin/env bash
# Set up the V5 live desk on an Ubuntu server (an Oracle Cloud free-tier instance works). Run it as the login user
# (e.g. ubuntu), twice: the first run installs and creates ~/.v5_live_desk.env for you to fill in; the second run,
# after you have filled it in, starts the service.
set -euo pipefail
REPO_URL="${REPO_URL:-https://github.com/shubhamkrpal3-web/v5-stockpicker.git}"
DIR="${DIR:-$HOME/v5-stockpicker}"
ENV_FILE="$HOME/.v5_live_desk.env"

sudo apt-get update -y
sudo apt-get install -y git python3-venv python3-pip
sudo timedatectl set-timezone Asia/Kolkata || true      # logs read in IST; the desk itself always works in IST

if [ ! -d "$DIR/.git" ]; then
  git clone --depth 1 "$REPO_URL" "$DIR"                # the desk pulls new commits every morning
fi
python3 -m venv "$DIR/.venv"
"$DIR/.venv/bin/pip" install --quiet --upgrade pip
"$DIR/.venv/bin/pip" install --quiet -r "$DIR/requirements.txt"

if [ ! -f "$ENV_FILE" ]; then
  cp "$DIR/deploy/live_desk.env.example" "$ENV_FILE"
  chmod 600 "$ENV_FILE"
  echo "Created $ENV_FILE. Fill it in (docs/LIVE_DESK.md), then run this script again."
  exit 0
fi

(cd "$DIR" && set -a && . "$ENV_FILE" && set +a && "$DIR/.venv/bin/python" -m live_desk.run --check)

sed "s|__USER__|$USER|g; s|__DIR__|$DIR|g; s|__HOME__|$HOME|g" "$DIR/deploy/live-desk.service" \
  | sudo tee /etc/systemd/system/live-desk.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable --now live-desk
sudo systemctl --no-pager status live-desk | head -12
echo "Logs: journalctl -u live-desk -f"
