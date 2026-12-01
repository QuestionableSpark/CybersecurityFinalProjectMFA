#  

import sqlite3

con = sqlite3.connect("data/auth.db")
query = "SELECT username, password_hash, otp_anchor, otp_remaining FROM users"
for username, password_hash, otp_anchor, otp_remaining in con.execute(query):
    anchor = otp_anchor[:16] + "..." if otp_anchor else None
    print(username, password_hash[:30] + "...", anchor, otp_remaining)

print("--- challenges ---")
for row in con.execute("SELECT id, user_id, expires_at, used FROM challenges"):
    print(row[0][:10] + "...", row[1], row[2], row[3])

print("--- sessions ---")
for token_hash, user_id, expires_at in con.execute(
    "SELECT token_hash, user_id, expires_at FROM sessions"
):
    print(token_hash[:16] + "...", user_id, expires_at)