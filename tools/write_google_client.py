"""Release step: write cvprism/_google_client.py from the GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET secrets."""
import os
import sys
from pathlib import Path

cid, sec = os.environ.get("GOOGLE_CLIENT_ID", "").strip(), os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
if not cid:
    print("::warning::GOOGLE_CLIENT_ID is not set: this build has no built-in Google sign-in")
    sys.exit(0)
if not cid.endswith(".apps.googleusercontent.com"):
    sys.exit("GOOGLE_CLIENT_ID doesn't look like a Google client ID")
out = Path(__file__).resolve().parent.parent / "cvprism" / "_google_client.py"
out.write_text(f"# Written at release time. Never commit.
CLIENT_ID = {cid!r}
CLIENT_SECRET = {sec!r}
", encoding="utf-8")
print("Google sign-in ID added to the build")
