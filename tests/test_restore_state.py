"""The saved-sign-in secret is restored when usable and skipped (never fatal) when not."""
import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "restore_untappd_state.py"
STATE = {"cookies": [{"name": "x", "value": "y"}], "origins": []}


def run(secret):
    out = Path(tempfile.mkdtemp()) / "state.json"
    env = {**os.environ, "UNTAPPD_STORAGE_STATE": secret}
    r = subprocess.run([sys.executable, str(SCRIPT), str(out)], env=env, capture_output=True, text=True)
    return r, out


def b64(s):
    return base64.b64encode(s.encode()).decode()


def test_base64_raw_wrapped_and_double_encoded_are_restored():
    js = json.dumps(STATE)
    wrapped = "\n".join(b64(js)[i:i + 20] for i in range(0, len(b64(js)), 20))
    for secret in (b64(js), js, wrapped, b64(b64(js))):
        r, out = run(secret)
        assert r.returncode == 0 and json.loads(out.read_text()) == STATE


def test_bad_secret_is_skipped_without_leaking_it():
    for secret in ("not base64 at all!!", b64("hello"), b64('{"no": "cookies"}')):
        r, out = run(secret)
        assert r.returncode == 0 and not out.exists()
        assert "::warning::" in r.stdout and secret not in r.stdout


def test_slim_drops_tracker_data_and_fits_a_secret():
    state = {"cookies": [{"name": "untappd_session_t", "value": "a", "domain": ".untappd.com"}]
             + [{"name": f"t{i}", "value": "x" * 200, "domain": "tracker.example"} for i in range(500)],
             "origins": [{"origin": "https://untappd.com", "localStorage": [{"name": "k", "value": "v" * 90000}]}]}
    script = SCRIPT.parent / "slim_untappd_state.py"
    r = subprocess.run([sys.executable, str(script)], input=json.dumps(state), capture_output=True, text=True)
    assert r.returncode == 0 and len(r.stdout.strip()) < 48_000
    slimmed = json.loads(base64.b64decode(r.stdout))
    assert [c["name"] for c in slimmed["cookies"]] == ["untappd_session_t"] and slimmed["origins"] == []
    r = subprocess.run([sys.executable, str(script)], input=json.dumps({"cookies": [], "origins": []}), capture_output=True, text=True)
    assert r.returncode == 1
