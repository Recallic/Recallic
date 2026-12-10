#!/usr/bin/env bash
# One-time setup on the Oracle VM (Ubuntu 24.04, Ampere A1 / arm64). Run by deploy.sh as: sudo bash vm-setup.sh
# Safe to run again: it only adds what is missing.
set -euo pipefail

PACKAGES=(fastapi">=0.110" uvicorn">=0.27" pydantic">=2.5" requests">=2.33.0" numpy">=1.26" pyyaml">=6.0"
          python-dotenv">=1.2.2" starlette">=1.3.1" h11">=0.16.0" urllib3">=2.8.0" jinja2">=3.1.6"
          onnxruntime">=1.20" transformers">=5.10.0" huggingface_hub">=0.30")

apt-get update -q
DEBIAN_FRONTEND=noninteractive apt-get install -y -q python3 python3-venv unattended-upgrades curl
dpkg-reconfigure -f noninteractive unattended-upgrades   # security updates install themselves

id recallic >/dev/null 2>&1 || useradd --system --home /opt/recallic-demo --shell /usr/sbin/nologin recallic
mkdir -p /opt/recallic-demo/app /opt/recallic-demo/models
[ -x /opt/recallic-demo/venv/bin/python ] || python3 -m venv /opt/recallic-demo/venv
/opt/recallic-demo/venv/bin/pip install -q --upgrade pip
/opt/recallic-demo/venv/bin/pip install -q "${PACKAGES[@]}"
chown -R recallic:recallic /opt/recallic-demo/models

# the gate secret: made here once, never printed; copy it to the Worker with the command in README.md
if [ ! -f /etc/recallic-demo.env ]; then
    umask 077
    echo "GATE_SECRET=$(head -c 32 /dev/urandom | base64 | tr -d '/+=\n')" > /etc/recallic-demo.env
fi
chmod 600 /etc/recallic-demo.env

install -m 644 /opt/recallic-demo/units/recallic-demo.service /opt/recallic-demo/units/recallic-demo-reset.service \
    /opt/recallic-demo/units/recallic-demo-reset.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now recallic-demo-reset.timer
systemctl enable recallic-demo.service
echo "vm-setup done"
