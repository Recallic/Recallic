"""The Docker first-start admin key is never printed: it goes to a file only the container user can read, or it is
the operator's own RECALLIC_ADMIN_KEY (hosts without a shell). Runs the real Python block from deploy/entrypoint.sh
with /data pointed at a temporary folder."""
import os
import re
import stat
import subprocess
import sys

import pytest

from tests.conftest import ROOT

from backend.api import keys


def _first_start_block(data_dir):
    script = (ROOT / "deploy" / "entrypoint.sh").read_text()
    block = re.search(r"# first start: the admin API key.*?python - <<'PY'\n(.*?)\nPY\n", script, re.S).group(1)
    return block.replace("/data/.admin_key", str(data_dir / ".admin_key"))


def _run(tmp_path, env_extra):
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k != "RECALLIC_ADMIN_KEY"}
    env.update(env_extra)
    out = subprocess.run([sys.executable, "-c", _first_start_block(data)], cwd=ROOT, env=env,
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return data, out.stdout + out.stderr


def test_generated_admin_key_goes_to_a_private_file_not_the_logs(hermetic, tmp_path):
    data, logs = _run(tmp_path, {})
    path = data / ".admin_key"
    key = path.read_text().strip()
    assert key.startswith("rx_") and key not in logs
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert keys.lookup(key)["role"] == "admin"
    # a second start creates nothing new and still prints no key
    path.unlink()
    _, logs2 = _run(tmp_path, {})
    assert not path.exists() and "rx_" not in logs2


def test_operator_admin_key_is_registered_and_not_printed(hermetic, tmp_path):
    chosen = "Zk3v9QmS2pL7xR4tW8yB1nC6dF0hJ5gK+aE/uI=="
    data, logs = _run(tmp_path, {"RECALLIC_ADMIN_KEY": chosen})
    assert chosen not in logs and not (data / ".admin_key").exists()
    principal = keys.lookup(chosen)
    assert principal["role"] == "admin" and principal["user_id"] == "admin"


@pytest.mark.parametrize("bad", ["short", "has a space in it so it is not a key at all 123", "x" * 300])
def test_register_rejects_weak_or_malformed_keys(hermetic, bad):
    with pytest.raises(ValueError):
        keys.register(bad, "admin", role="admin")
