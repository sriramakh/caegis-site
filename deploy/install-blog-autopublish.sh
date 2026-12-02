#!/usr/bin/env bash
# Install the systemd timer that publishes blog-only commits every 15 minutes (deploy/blog-autopublish.sh).
#   ssh "$DEPLOY_HOST" bash /opt/caegis/site/deploy/install-blog-autopublish.sh
# Pause:  systemctl disable --now caegis-blog-publish.timer      Logs: journalctl -u caegis-blog-publish
set -euo pipefail
chmod +x /opt/caegis/site/deploy/blog-autopublish.sh
cat > /etc/systemd/system/caegis-blog-publish.service <<'EOF'
[Unit]
Description=Publish new caegis.club blog articles from GitHub main
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/opt/caegis/site/deploy/blog-autopublish.sh
TimeoutStartSec=600
Nice=10
EOF
cat > /etc/systemd/system/caegis-blog-publish.timer <<'EOF'
[Unit]
Description=Check for new caegis.club blog articles every 15 minutes

[Timer]
OnCalendar=*:0/15
RandomizedDelaySec=60
Persistent=true

[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now caegis-blog-publish.timer
systemctl list-timers caegis-blog-publish.timer --no-pager
