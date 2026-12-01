"""Create a password hash for config.yaml.

Usage (from the backend/ folder):  python -m app.hash_password
"""
import getpass

from app.core.auth import hash_password

if __name__ == "__main__":
    pw = getpass.getpass("Password: ")
    if pw != getpass.getpass("Repeat:   "):
        raise SystemExit("Passwords differ.")
    if len(pw) < 8:
        raise SystemExit("Please use at least 8 characters.")
    print(hash_password(pw))
