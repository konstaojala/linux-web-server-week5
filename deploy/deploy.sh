#!/usr/bin/env bash
set -euo pipefail

# The deployment script must run as root.
if [ "$(id -u)" -ne 0 ]; then
    echo "ERROR: Deployment requires root."
    exit 1
fi

# GitHub Actions supplies the commit SHA.
SHA="${1:-}"

if [[ ! "$SHA" =~ ^[0-9a-f]{40}$ ]]; then
    echo "ERROR: Invalid Git commit SHA."
    exit 1
fi

STAGING="/home/week5deploy/staging"
APP="/opt/week5-chat"
NGINX="/etc/nginx/snippets/week5-chat.conf"
SERVICE="/etc/systemd/system/week5-chat.service"

echo "Deploying Week 5 commit: $SHA"

# Accept only the expected deployment files.
for file in \
    app.py \
    templates/index.html \
    requirements.txt \
    nginx/week5-chat.conf \
    systemd/week5-chat.service
do
    if [ ! -f "$STAGING/$file" ] || [ -L "$STAGING/$file" ]; then
        echo "ERROR: Missing or unsafe file: $file"
        exit 1
    fi
done

# Reject unapproved changes to privileged configuration files.
APPROVED="/usr/local/share/week5-deploy"

if ! cmp -s \
    "$STAGING/nginx/week5-chat.conf" \
    "$APPROVED/week5-chat.conf"; then
    echo "ERROR: Nginx configuration differs from the approved version."
    exit 1
fi

if ! cmp -s \
    "$STAGING/systemd/week5-chat.service" \
    "$APPROVED/week5-chat.service"; then
    echo "ERROR: systemd configuration differs from the approved version."
    exit 1
fi

# Install application code with restricted permissions.
install -d -o root -g week5chat -m 750 "$APP"
install -d -o root -g week5chat -m 750 "$APP/templates"

install -o root -g week5chat -m 640 \
    "$STAGING/app.py" "$APP/app.py"

install -o root -g week5chat -m 640 \
    "$STAGING/templates/index.html" "$APP/templates/index.html"

install -o root -g week5chat -m 640 \
    "$STAGING/requirements.txt" "$APP/requirements.txt"

# Create a virtual environment owned by the service user.
install -d -o week5chat -g week5chat -m 750 "$APP/venv"

if [ ! -x "$APP/venv/bin/python" ]; then
    runuser -u week5chat -- python3 -m venv "$APP/venv"
fi

# Install dependencies without executing pip as root.
runuser -u week5chat -- \
    "$APP/venv/bin/pip" install --no-cache-dir \
    -r "$APP/requirements.txt"

# Record the exact version provided by GitHub Actions.
printf '%s\n' "$SHA" > "$APP/VERSION"
chown root:week5chat "$APP/VERSION"
chmod 640 "$APP/VERSION"

# Back up the previous Week 5 Nginx snippet.
BACKUP="$(mktemp)"
trap 'rm -f "$BACKUP"' EXIT

HAD_PREVIOUS=0

if [ -f "$NGINX" ]; then
    cp "$NGINX" "$BACKUP"
    HAD_PREVIOUS=1
fi

# Install and validate the new Nginx snippet.
install -o root -g root -m 644 \
    "$STAGING/nginx/week5-chat.conf" "$NGINX"

if ! nginx -t; then
    echo "ERROR: Nginx configuration failed."

    if [ "$HAD_PREVIOUS" -eq 1 ]; then
        install -o root -g root -m 644 "$BACKUP" "$NGINX"
    else
        rm -f "$NGINX"
    fi

    exit 1
fi

systemctl reload nginx

# Install the Week 5 systemd configuration.
install -o root -g root -m 644 \
    "$STAGING/systemd/week5-chat.service" "$SERVICE"

systemctl daemon-reload
systemctl enable week5-chat
systemctl restart week5-chat

# Verify that Nginx serves the expected deployed version.
for attempt in {1..12}; do
    REPORTED_SHA="$(
        curl -fsS --max-time 5 \
            http://127.0.0.1/viikko5/health 2>/dev/null |
        python3 -c \
            'import json,sys; print(json.load(sys.stdin)["sha"])' \
            2>/dev/null
    )" || REPORTED_SHA=""

    if [ "$REPORTED_SHA" = "$SHA" ] &&
       systemctl is-active --quiet week5-chat; then
        echo "SUCCESS: Week 5 deployed and verified."
        echo "Running commit: $SHA"
        exit 0
    fi

    sleep 2
done

echo "ERROR: Deployment health check failed."
systemctl status week5-chat --no-pager || true
exit 1
