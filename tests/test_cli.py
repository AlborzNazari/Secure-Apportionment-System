"""Command-line tool: private key file, and bad input exits instead of guessing."""
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

from src.crypto import decrypt_data

ROOT = Path(__file__).resolve().parent.parent


def _run(tmp_path, *args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    return subprocess.run(
        [sys.executable, "-m", "src.main", *args],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )


def test_cli_writes_owner_only_key_and_round_trips(tmp_path):
    votes = tmp_path / "votes.csv"
    votes.write_text("Group,Votes\nParty_A,390000\nParty_B,280000\nParty_C,200000\nParty_D,130000\n")
    # An older world-readable key must not keep those permissions.
    preexisting = tmp_path / "key.bin"
    preexisting.write_bytes(b"x" * 32)
    preexisting.chmod(0o644)

    result = _run(tmp_path, str(votes), "--seats", "100")
    assert result.returncode == 0, result.stderr
    assert "Party_A" in result.stdout

    key_path = tmp_path / "key.bin"
    if os.name == "posix":
        assert stat.S_IMODE(key_path.stat().st_mode) == 0o600
    opened = json.loads(decrypt_data((tmp_path / "results.json.enc").read_bytes(), key_path.read_bytes()))
    assert opened == {"Party_A": 39, "Party_B": 28, "Party_C": 20, "Party_D": 13}


def test_cli_rejects_duplicate_names(tmp_path):
    votes = tmp_path / "votes.csv"
    votes.write_text("Group,Votes\nA,10\nA,5\n")
    result = _run(tmp_path, str(votes), "--seats", "5")
    assert result.returncode == 1
    assert "appears twice" in result.stderr
    assert not (tmp_path / "key.bin").exists()


def test_cli_rejects_too_few_seats(tmp_path):
    votes = tmp_path / "votes.csv"
    votes.write_text("Group,Votes\nA,10\nB,10\nC,10\n")
    result = _run(tmp_path, str(votes), "--seats", "2")
    assert result.returncode == 1
    assert "at least 3 seats" in result.stderr
