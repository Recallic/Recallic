# The public demo on Oracle Cloud (replaces Modal)

```
browser -> www.recallic.com/demo
        -> demo-api.recallic.com          Cloudflare Worker (deploy/cloudflare/demo-gate): Turnstile, limits in Upstash
        -> demo-origin.recallic.com       Cloudflare Tunnel (no web ports open on the VM)
        -> 127.0.0.1:8000 on the VM       demo_server.py under systemd (recallic-demo.service)
```

- **The API is the same as `deploy/modal/demo.py`:** the same gate secret check, the same limits and the same answers.
- **It's always warm:** there are no cold starts.
- **Visitors' memories are deleted every night:** they live in `/run/recallic-demo`, which is deleted whenever the service stops, and the service restarts every night at 03:00 IST (`recallic-demo-reset.timer`).

## 1. Create the VM (Oracle console, about 5 minutes)

Go to Compute, then Instances, then Create instance:
- **Image:** Canonical Ubuntu 24.04 (not "Minimal").
- **Shape:** Ampere, VM.Standard.A1.Flex, with 2 OCPU and 12 GB. That's half the free allowance and plenty for the demo.
- **Networking:** the default new VCN with a public IPv4 address. Leave the security list as it is (SSH only). The tunnel needs no inbound web ports.
- **SSH keys:** upload your public key (`~/.ssh/id_ed25519.pub`).

If it says "Out of capacity", try again later or pick another availability domain.

## 2. Deploy (laptop, repo root)

```
deploy/oracle/deploy.sh ubuntu@<vm-public-ip>
```

This ships the committed code (git HEAD), installs Python and the packages, creates the `recallic` service user and turns on automatic security updates. It also creates the gate secret in `/etc/recallic-demo.env`, which is root-only and never printed. It starts the service and waits until it answers on the VM. The first deploy downloads the models and takes a few minutes. Run it again after every engine change.

## 3. Cloudflare Tunnel (Cloudflare dashboard, about 5 minutes)

Go to Zero Trust, then Networks, then Tunnels, then Create a tunnel:
- **Type:** Cloudflared. **Name:** `recallic-demo`.
- **Environment:** Debian, arm64. Copy the install command it shows and run it on the VM over SSH. It contains the tunnel token, so paste it straight into the VM, not anywhere else.
- **Public hostname:** `demo-origin.recallic.com` pointing to the service `http://127.0.0.1:8000`.

Check it from the laptop: `curl -s -o /dev/null -w "%{http_code}\n" https://demo-origin.recallic.com/health` should print `403`. That's the gate refusing a request without the secret, as designed.

## 4. Switch the Worker over (laptop)

Copy the new gate secret from the VM straight into the Worker, without printing it:

```
cd deploy/cloudflare/demo-gate
ssh ubuntu@<vm-public-ip> "sudo sed -n 's/^GATE_SECRET=//p' /etc/recallic-demo.env" | npx wrangler@4 secret put GATE_SECRET
```

Then set `DEMO_ORIGIN = "https://demo-origin.recallic.com"` in `wrangler.toml` and run `npx wrangler@4 deploy`.

From the moment the secret changes, Modal refuses the Worker (old secret) and the VM serves the demo. Test it at https://www.recallic.com/demo: store a message, then ask about it.

## 5. Retire Modal

```
uvx --from modal modal app stop recallic-demo
```

Keep `deploy/modal/` until the VM has run for a week, then delete it.

## Day to day

- **Status and logs:** `sudo systemctl status recallic-demo`, `sudo journalctl -u recallic-demo -n 50`
- **Deployed revision:** `cat /opt/recallic-demo/REVISION`
- **Idle VMs:** Oracle reclaims Always Free VMs that stay almost idle (CPU, network and memory under 20%) for 7 days. A quiet demo can look idle. Upgrading the account to Pay As You Go stops reclamation, and Always Free resources stay free. Set a budget alert first (Billing, then Budgets).
