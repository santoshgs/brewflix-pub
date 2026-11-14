"""Shrink a saved Untappd sign-in to what the daily job needs, as one base64 line.

A browser sign-in file picks up hundreds of ad-tracker cookies and localStorage
entries (100 KB+), but GitHub secrets are capped at 48 KB. Signing in only needs
the untappd.com cookies, so everything else is dropped.

  python scripts/slim_untappd_state.py .secrets/untappd_state.json | gh secret set UNTAPPD_STORAGE_STATE
  pbpaste | python scripts/slim_untappd_state.py | pbcopy      # from the clipboard (macOS)

Accepts the file's JSON or base64 of it (path argument, or stdin). The result goes to
stdout; sizes go to stderr. Exits non-zero if there is no untappd.com sign-in cookie
or the result still doesn't fit.
"""
import base64
import json
import sys

from restore_untappd_state import decode

LIMIT = 48_000  # GitHub's secret size limit is 48 KB


def slim(state: dict) -> dict:
    cookies = [c for c in state.get("cookies", []) if "untappd.com" in c.get("domain", "")]
    return {"cookies": cookies, "origins": []}


def main() -> int:
    raw = open(sys.argv[1]).read() if len(sys.argv) > 1 else sys.stdin.read()
    text = decode(raw)
    if text is None:
        print("Not a saved Untappd sign-in (expected the JSON or base64 of it).", file=sys.stderr)
        return 1
    state = slim(json.loads(text))
    if not any(c["name"].startswith("untappd_") for c in state["cookies"]):
        print("No Untappd sign-in cookie in that file: log in again (scripts/untappd_save_signin.sh --relogin).", file=sys.stderr)
        return 1
    out = base64.b64encode(json.dumps(state, separators=(",", ":")).encode()).decode()
    print(f"{len(state['cookies'])} untappd.com cookies, {len(out)} characters (limit {LIMIT})", file=sys.stderr)
    if len(out) > LIMIT:
        print("Still too large for a GitHub secret.", file=sys.stderr)
        return 1
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
