"""Write the UNTAPPD_STORAGE_STATE secret to a Playwright sign-in file, if it is usable.

The secret is normally base64 of the sign-in JSON (scripts/untappd_save_signin.sh),
but raw JSON, base64 with line breaks and base64 applied twice are accepted too.
Anything else is skipped with a warning: the run carries on using the RSS feed.
Never prints the secret itself, only its length and what kind of text it looks like.

  UNTAPPD_STORAGE_STATE=... python scripts/restore_untappd_state.py [out_path]
"""
import base64
import binascii
import json
import os
import re
import sys
from pathlib import Path


def decode(raw: str):
    s = raw.strip()
    for _ in range(3):
        try:
            data = json.loads(s)
        except ValueError:
            data = None
        if isinstance(data, dict) and "cookies" in data:
            return json.dumps(data)
        t = re.sub(r"\s+", "", s)
        try:
            s = base64.b64decode(t + "=" * (-len(t) % 4), validate=True).decode("utf-8-sig")
        except (binascii.Error, ValueError):
            break
    return None


def describe(raw: str) -> str:
    s = raw.strip()
    kind = ("starts with '{' (JSON without cookies?)" if s.startswith("{")
            else "looks like base64" if re.fullmatch(r"[A-Za-z0-9+/=\s]+", s or "-")
            else "contains characters that are not base64")
    return f"{len(s)} characters, {kind}"


def main() -> int:
    raw = os.environ.get("UNTAPPD_STORAGE_STATE", "")
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".secrets/untappd_state.json")
    text = decode(raw)
    if text is None:
        print("::warning::UNTAPPD_STORAGE_STATE is not a usable Untappd sign-in "
              f"({describe(raw)}), so it is skipped; the RSS feed still works. "
              "Refresh it with scripts/untappd_save_signin.sh.")
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print("Restored the saved Untappd sign-in.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
