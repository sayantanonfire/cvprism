"""Release step: write cvprism/_google_client.py from the GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET secrets."""
import os
import sys
from pathlib import Path


def clean(name: str) -> str:
    return os.environ.get(name, "").strip().strip("'\"").strip()


cid, sec = clean("GOOGLE_CLIENT_ID"), clean("GOOGLE_CLIENT_SECRET")
if not cid:
    print("::warning::GOOGLE_CLIENT_ID is not set: this build has no built-in Google sign-in")
    sys.exit(0)
if not cid.endswith(".apps.googleusercontent.com"):
    sys.exit("::error::GOOGLE_CLIENT_ID doesn't look like a Google client ID (it should end with "
             ".apps.googleusercontent.com)")
default = Path(__file__).resolve().parent.parent / "cvprism" / "_google_client.py"
out = Path(os.environ.get("CVPRISM_GOOGLE_CLIENT_OUT") or default)
lines = ["# Written at release time. Never commit.", f"CLIENT_ID = {cid!r}", f"CLIENT_SECRET = {sec!r}", ""]
out.write_text("\n".join(lines), encoding="utf-8")
print("Google sign-in ID added to the build")
