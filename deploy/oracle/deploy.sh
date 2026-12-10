#!/usr/bin/env bash
# Deploy the public demo to the Oracle VM, from the repo root on the laptop:
#     deploy/oracle/deploy.sh ubuntu@<vm-ip>
# Ships the COMMITTED code (git HEAD: backend/, config.yaml, deploy/oracle/), runs vm-setup.sh, restarts the service
# and checks it answers locally on the VM. Uncommitted changes are not deployed.
set -euo pipefail
HOST="${1:?usage: deploy/oracle/deploy.sh ubuntu@<vm-ip>}"
cd "$(git rev-parse --show-toplevel)"
REV=$(git rev-parse --short HEAD)
echo "deploying $REV to $HOST"

git archive --format=tar HEAD backend config.yaml deploy/oracle | ssh "$HOST" '
  set -e
  rm -rf /tmp/recallic-demo-src && mkdir -p /tmp/recallic-demo-src && tar -x -C /tmp/recallic-demo-src
  sudo mkdir -p /opt/recallic-demo/app /opt/recallic-demo/units
  sudo rm -rf /opt/recallic-demo/app/backend
  sudo cp -r /tmp/recallic-demo-src/backend /tmp/recallic-demo-src/config.yaml /opt/recallic-demo/app/
  sudo rm -rf /opt/recallic-demo/app/backend/infra_cpp /opt/recallic-demo/app/backend/storage
  sudo cp /tmp/recallic-demo-src/deploy/oracle/demo_server.py /opt/recallic-demo/
  sudo cp /tmp/recallic-demo-src/deploy/oracle/*.service /tmp/recallic-demo-src/deploy/oracle/*.timer /opt/recallic-demo/units/
  sudo bash /tmp/recallic-demo-src/deploy/oracle/vm-setup.sh
  sudo chown -R root:root /opt/recallic-demo/app /opt/recallic-demo/demo_server.py
  rm -rf /tmp/recallic-demo-src
  echo '"$REV"' | sudo tee /opt/recallic-demo/REVISION >/dev/null
  sudo systemctl restart recallic-demo
  echo "waiting for the models to load (first deploy downloads them: a few minutes)"
  for i in $(seq 1 120); do
    code=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/health || true)
    [ "$code" = 403 ] && { echo "demo up (403 without the gate secret, as designed)"; exit 0; }
    sleep 5
  done
  echo "demo did not come up; see: sudo journalctl -u recallic-demo -n 50"; exit 1
'
