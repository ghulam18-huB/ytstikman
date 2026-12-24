from __future__ import annotations

import argparse
import os
import re
import webbrowser
from pathlib import Path

from dotenv import load_dotenv
from google.auth.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"
SCOPE = "https://www.googleapis.com/auth/youtube.upload"


def set_env_value(env_file: Path, key: str, value: str) -> None:
    lines = env_file.read_text(encoding="utf-8").splitlines() if env_file.exists() else []
    replacement = f"{key}={value}"
    pattern = re.compile(rf"^{re.escape(key)}=")
    updated_lines = []
    replaced = False
    for line in lines:
        if pattern.match(line):
            if not replaced:
                updated_lines.append(replacement)
                replaced = True
        else:
            updated_lines.append(line)
    if not replaced:
        updated_lines.append(replacement)
    env_file.write_text("\n".join(updated_lines).rstrip() + "\n", encoding="utf-8")
    env_file.chmod(0o600)


def run_oauth_flow(flow: InstalledAppFlow, manual: bool = False) -> Credentials:
    if not manual:
        try:
            return flow.run_local_server(
                host="127.0.0.1",
                port=0,
                open_browser=True,
                access_type="offline",
                prompt="consent",
            )
        except webbrowser.Error:
            print("No browser could be opened here; switching to manual authorization.")

    flow.redirect_uri = "http://localhost"
    auth_url, _ = flow.authorization_url(access_type="offline", prompt="consent")
    print(f"Open this URL in a browser:\n{auth_url}")
    callback_url = input(
        "After consent, paste the full localhost redirect URL from the browser here: "
    ).strip()
    flow.fetch_token(authorization_response=callback_url)
    return flow.credentials


def main() -> int:
    parser = argparse.ArgumentParser(description="Authorize this local app to upload videos to YouTube.")
    parser.add_argument("client_secrets", type=Path, help="Path to your downloaded Google Desktop OAuth client JSON")
    parser.add_argument(
        "--manual",
        action="store_true",
        help="Use a browser on another device and paste its localhost redirect URL",
    )
    args = parser.parse_args()

    if not args.client_secrets.is_file():
        parser.error(f"OAuth client file does not exist: {args.client_secrets}")
    load_dotenv(ENV_FILE, override=False)

    flow = InstalledAppFlow.from_client_secrets_file(str(args.client_secrets), scopes=[SCOPE])
    credentials = run_oauth_flow(flow, manual=args.manual)
    if not credentials.refresh_token:
        raise RuntimeError("Google did not return a refresh token. Revoke this app's previous consent and run again.")

    set_env_value(ENV_FILE, "YOUTUBE_CLIENT_ID", credentials.client_id)
    set_env_value(ENV_FILE, "YOUTUBE_CLIENT_SECRET", credentials.client_secret)
    set_env_value(ENV_FILE, "YOUTUBE_REFRESH_TOKEN", credentials.refresh_token)
    os.chmod(ENV_FILE, 0o600)
    print("YouTube OAuth credentials saved to the local .env file. Secret values were not displayed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
