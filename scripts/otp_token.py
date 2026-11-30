# This file imitates the storage the hardware that would store the Lamport
# one-time-password scheme. So the secret value "w" given at registration is stored
# and then the code is printed for entering at login.
# Stored ehre so it is independent of the server and only knows the SHA-256

import hashlib
import json
from getpass import getpass
from pathlib import Path

STORE = Path.home() / ".mfa_demo_token.json"

def load_store() -> dict[str, str]:
    """Return the saved secret hex for that username dict, or an empty dict is none exists"""
    if not STORE.exists():
        return {}
    try:
        return json.loads(STORE.read_text())            # Turns text file into a Python dict
    except json.JSONDecodeError:                        # Handler for damaged file
        raise SystemExit(f"{STORE} is corrupted. Delete and enroll again.")
    #return the saved {username: secret_hex} dict or {} if file DNE

def save_store(store: dict[str, str]) -> None:
    """Write the dict to STORE as JSON, so its readable only by the owner."""
    STORE.write_text(json.dumps(store))             # Turns python dict into text file
    STORE.chmod(0o600)                              # Restricts file to owner on MAC and Linux
                                                    # Windows unaffected (limitation)
def compute_code(secret_hex: str, remaining: int) -> str:
    """Return H^(remaining - 1)(w) as a hex string."""
    current = bytes.fromhex(secret_hex)
    for _ in range(remaining - 1):
        current = hashlib.sha256(current).digest()
    return current.hex()

def is_valid_secret(value: str) -> bool:
    return len(value) == 64 and all(c in "0123456789abcdefABCDEF" for c in value)

def main() -> None:
    username = input("Username: ").strip()
    store = load_store()

    if username not in store:           # only asks for secret w when the username has none saved
        secret = getpass("otp_secret from registration (hidden): ").strip()
        if not is_valid_secret(secret):             # check for valid secret w format
            raise SystemExit("That is not in correct form (64 hex characters).")
        store[username] = secret.lower()
        save_store(store)
        print(f"Saved the secret for {username}.")

    try:
        number = int(input("Code number shown on the login page (the small whole number): ").strip())
    except ValueError:
        raise SystemExit("The code number must be a whole number.")
    if number < 1:
        raise SystemExit("The code number must be greater than 1.")

    print(compute_code(store[username], number))

if __name__ == "__main__":
    main()