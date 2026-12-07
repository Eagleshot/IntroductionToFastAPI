"""Password cracking demo: why passwords need a salt AND a slow hash function.

leaked_users.csv contains the same 20 users, hashed in three different ways.
Imagine three different websites that were hacked, each storing passwords differently.
We attack them with a list of common passwords (wordlist.txt), including
the usual tricks like "Password1!".

"""
import csv
import hashlib
import time
from pathlib import Path

from pwdlib import PasswordHash

def duration(seconds: float) -> str:
    """Format a duration in a readable unit, e.g. '0.6 µs', '12 ms' or '7.5 min'."""
    for unit, size in [("h", 3600), ("min", 60), ("s", 1), ("ms", 1e-3), ("µs", 1e-6)]:
        if seconds >= size:
            return f"{seconds / size:.1f} {unit}"
    return f"{seconds * 1e9:.0f} ns"


FOLDER = Path(__file__).parent
users = list(csv.DictReader((FOLDER / "leaked_users.csv").read_text().splitlines()))

# Password guesses: every word from the wordlist, also capitalized and with typical endings
guesses = []
for word in (FOLDER / "wordlist.txt").read_text().split():
    for variant in [word, word.capitalize()]:
        for ending in ["", "1", "12", "123", "!", "1!", "2025", "2026"]:
            guesses.append(variant + ending)

print(f"{len(users)} leaked users, {len(guesses)} password guesses")


print("\n=== 1) Website A: MD5 without salt ===")
# Hash every guess ONCE and store it in a lookup table: hash -> password.
# Attackers download huge precomputed tables like this ("rainbow tables").
start = time.perf_counter()
lookup_table = {hashlib.md5(guess.encode()).hexdigest(): guess for guess in guesses}
table_time = time.perf_counter() - start

start = time.perf_counter()
cracked = {user["username"]: lookup_table.get(user["md5"]) for user in users}
lookup_time = time.perf_counter() - start

for user in users:
    password = cracked[user["username"]] or "-- not cracked --"
    print(f"  {user['username']:<8} {user['md5']}  {password}")
print(f"  Time per guess:       {duration(table_time / len(guesses))}")
print(f"  Building the table:   {duration(table_time)} (done once, works for every leak)")
print(f"  Looking up all users: {duration(lookup_time)}")
print("  -> Cracked instantly. Users with the same password even have the same hash!")


print("\n=== 2) Website B: SHA-256 with salt ===")
for user in users[:2]:
    print(f"  {user['username']:<8} salt={user['salt']}  hash={user['sha256_salted'][:32]}...")
print("  -> Same password, different hashes: the lookup table is useless now.")
print("     The attacker has to try every guess for every user separately:")

start = time.perf_counter()
attempts = 0
cracked = []
for user in users:
    for guess in guesses:
        attempts += 1
        if hashlib.sha256((user["salt"] + guess).encode()).hexdigest() == user["sha256_salted"]:
            cracked.append(user["username"])
            break
sha256_time = time.perf_counter() - start
sha256_per_guess = sha256_time / attempts

print(f"  Cracked {len(cracked)} of {len(users)} anyway.")
print(f"  Time per guess: {duration(sha256_per_guess)}")
print(f"  Total time:     {duration(sha256_time)} for {attempts:,} guesses")
print("  -> SHA-256 is too FAST. A gaming graphics card does over 10 billion guesses per second.")


print("\n=== 3) Website C: argon2 (slow on purpose) ===")
password_hash = PasswordHash.recommended()
print(f"  Hash: {users[0]['argon2']}")
print("  (algorithm $ version $ settings $ salt $ hash)")

start = time.perf_counter()
for guess in guesses[:10]:
    password_hash.verify(guess, users[0]["argon2"])
argon2_per_guess = (time.perf_counter() - start) / 10

print(f"  Time per guess: {duration(argon2_per_guess)} ({argon2_per_guess / sha256_per_guess:,.0f} times slower than SHA-256)")
print(f"  Total time:     about {duration(argon2_per_guess * attempts)} for the same {attempts:,} guesses (estimated)")
print("  -> But it does not save weak passwords: '123456' is the very first guess.")


print("""
=== Takeaways ===
  * Never store passwords in plain text or with a fast hash (MD5, SHA-1, SHA-256).
  * A salt makes identical passwords look different and makes lookup tables useless.
  * A slow hash (argon2, bcrypt) makes every single guess expensive.
  * Don't build this yourself: a library like pwdlib does all of the above.
  * No hash protects '123456'. Long passphrases are hard to guess.""")
