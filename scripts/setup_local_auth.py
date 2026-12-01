"""Provision the single local recruiter account for the SmartScreen AI demo."""
from __future__ import annotations

import getpass
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = Path(os.getenv("SMARTSCREEN_AUTH_CONFIG", str(PROJECT_ROOT / "configs" / "local_auth.json"))).expanduser()


def main() -> int:
    from api.auth import hash_password

    print("SmartScreen AI — Local Recruiter Setup")
    print("This creates one local administrator account. It does not create public or multi-user authentication.\n")
    if CONFIG_PATH.exists():
        print(f"Authentication is already provisioned at: {CONFIG_PATH}")
        print("To replace it, back up and remove that file, then run this command again.")
        return 1

    username = input("Recruiter username: ").strip()
    if not username or len(username) > 64:
        print("Username must contain 1–64 characters.", file=sys.stderr)
        return 2

    password = getpass.getpass("Password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        return 2
    if len(password) < 12:
        print("Password must contain at least 12 characters.", file=sys.stderr)
        return 2

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    gitignore_path = PROJECT_ROOT / ".gitignore"
    try:
        relative_config = CONFIG_PATH.resolve().relative_to(PROJECT_ROOT.resolve())
        ignore_rule = "/" + relative_config.as_posix()
    except ValueError:
        ignore_rule = None  # External credential files are outside this repository.
    existing_ignore = gitignore_path.read_text(encoding="utf-8") if gitignore_path.exists() else ""
    if ignore_rule and ignore_rule not in existing_ignore.splitlines():
        with gitignore_path.open("a", encoding="utf-8") as handle:
            if existing_ignore and not existing_ignore.endswith("\n"):
                handle.write("\n")
            handle.write("\n# SmartScreen AI local recruiter credentials\n")
            handle.write(ignore_rule + "\n")
    payload = {
        "username": username,
        "password_hash": hash_password(password),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "auth_mode": "local-single-user",
    }
    temporary = CONFIG_PATH.with_suffix(CONFIG_PATH.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    try:
        os.chmod(temporary, 0o600)
    except OSError:
        pass  # Windows file permissions are inherited from the parent directory ACL.
    temporary.replace(CONFIG_PATH)
    print(f"\nLocal recruiter account created: {username}")
    print(f"Configuration: {CONFIG_PATH}")
    print("Ensure configs/local_auth.json is excluded from Git and stored in a user-private project directory.")
    print("Restart the FastAPI process, then sign in through the React application.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
