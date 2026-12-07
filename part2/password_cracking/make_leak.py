"""Generate leaked_users.csv for the cracking demo (you only need this to change the users).

The same users are hashed in three different ways. Imagine three different
websites that were hacked, each storing passwords differently.
"""
import csv
import hashlib
import secrets
from pathlib import Path

from pwdlib import PasswordHash

OUTPUT_PATH = Path(__file__).parent / "leaked_users.csv"

USERS = [
    ("noel", "123456"),
    ("ben", "123456"),
    ("chiara", "password"),
    ("david", "Hallo123"),
    ("elena", "qwertz"),
    ("fabio", "Chur2025"),
    ("gian", "hcdavos1"),
    ("hanna", "Sommer2026"),
    ("ivo", "AIRFRYER!"),
    ("jana", "iloveyou"),
    ("kevin", "123456"),
    ("lara", "Passwort1!"),
    ("marco", "fcbasel"),
    ("nina", "correct-horse-battery-staple"),
    ("oliver", "x7#Qm!p2Lw9z"),
    ("paula", "raclette"),
    ("reto", "Fondue2025"),
    ("sara", "qwerty123"),
    ("tim", "calanda!"),
    ("ursina", "velo-regen-kaffee-bruecke"),
]

password_hash = PasswordHash.recommended()  # argon2

with OUTPUT_PATH.open("w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["username", "md5", "salt", "sha256_salted", "argon2"])
    for username, password in USERS:
        md5 = hashlib.md5(password.encode()).hexdigest()
        salt = secrets.token_hex(8)
        sha256_salted = hashlib.sha256((salt + password).encode()).hexdigest()
        argon2 = password_hash.hash(password)  # argon2 generates and stores its own salt
        writer.writerow([username, md5, salt, sha256_salted, argon2])

print(f"Wrote {len(USERS)} users to {OUTPUT_PATH.name}")
