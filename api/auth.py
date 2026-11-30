"""Authentication steps reserved for the course implementation."""

import sqlite3
import secrets
import time
import hashlib

from contextlib import closing

from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from api.lamport import hash_chain, new_seed, verify_chain_step

CHAIN_LENGTH = 100
CHALLENGE_TTL_SECONDS = 300
SESSION_TTL_SECONDS = 1800

_hasher = PasswordHasher()

class UsernameTaken(Exception):
    """Raised when new user attempts an already registered username."""

class InvalidCredentials(Exception):
    """Raised when a username and password pair or a second-factor code is incorrect."""



# create_user function: Checks if new username is taken, if not stores the password
# into the database
def create_user(username: str, password: str, db_path: Path) -> str:
    """Hash the password and store a new user: calls UsernameTaken if username taken"""
    password_hash = hash_password(password)
    secret = new_seed()
    chain = hash_chain(secret, CHAIN_LENGTH)
    try:
        with closing(sqlite3.connect(db_path)) as connection:
            connection.execute( "Insert into users (username, password_hash, otp_anchor, otp_remaining) "
                               "VALUES (?, ?, ?, ?)",
                               (username, password_hash, chain[CHAIN_LENGTH], CHAIN_LENGTH))
            connection.commit()
    except sqlite3.IntegrityError as exc:
        raise UsernameTaken(username) from exc
    return secret

# hash_password function:Adding the password hash that will be called when a user is created
def hash_password(password: str) -> str:
    """Return a salted hash of the password string and store in user.password_hash."""
    return _hasher.hash(password)

# Adding the verify_password which will be called from authenticate_password
# after looking up the user in the database and retrieving the password hash
def verify_password(stored_hash: str, password: str) -> bool:
    """Return True if password matches stored_hash, false otherwise."""
    try:
        return _hasher.verify(stored_hash, password)
    except VerifyMismatchError:
        return False

_DUMMY_HASH = hash_password("not-a-real-password")

# purge_expired function: Small helper to clear up old challenges and sessions
def purge_expired(connection: sqlite3.Connection)   -> None:
    """Delete challenges and sessions that have passed their expiry time."""
    now = time.time()
    connection.execute("DELETE FROM challenges WHERE expires_at < ?", (now,))
    connection.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))

# authenticate_password function: Verifies the inputted password with hashed database
def authenticate_password(username: str, password: str, db_path: Path) -> tuple[str, int]:
    with closing(sqlite3.connect(db_path)) as connection:
        row = connection.execute(
            "SELECT id, password_hash, otp_remaining FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        if row is None:
            verify_password(_DUMMY_HASH, password)
            raise InvalidCredentials

        user_id, stored_hash, otp_remaining = row

        if not verify_password(stored_hash, password):
            raise InvalidCredentials

        purge_expired(connection)
        
        challenge_id = secrets.token_urlsafe(32)
        expires_at = time.time() + CHALLENGE_TTL_SECONDS
        connection.execute( 
            "INSERT INTO challenges (id, user_id, expires_at) VALUES (?, ?, ?)",
            (challenge_id, user_id, expires_at),
        )
        connection.commit()
    return (challenge_id, otp_remaining)
         
# verify_second_factor function: Verifies the OTP tied to that username.
def verify_second_factor(challenge_id: str, code: str, db_path: Path) -> int:
    with closing(sqlite3.connect(db_path)) as connection:
        row = connection.execute(
            "SELECT c.user_id, c.expires_at, c.used, u.otp_anchor "
            "FROM challenges c JOIN users u ON u.id = c.user_id "
            "WHERE c.id = ?",
            (challenge_id,),
        ) .fetchone()
        if row is None:
            raise InvalidCredentials

        user_id, expires_at, used, otp_anchor = row
        if otp_anchor is None or used or time.time() > expires_at:
            raise InvalidCredentials

        cursor = connection.execute(
            "UPDATE challenges SET used = 1 WHERE id = ? AND used = 0",
            (challenge_id,),
        )
        connection.commit()
        if cursor.rowcount !=1:
            raise InvalidCredentials 
        
        if not verify_chain_step(code, otp_anchor, 1):
            raise InvalidCredentials

        new_anchor = bytes.fromhex(code).hex()
        cursor = connection.execute(
            "UPDATE users SET otp_anchor = ?, otp_remaining = otp_remaining - 1 "
            "WHERE id = ? AND otp_anchor = ? AND otp_remaining > 0",
            (new_anchor, user_id, otp_anchor),
        )
        connection.commit()
        if cursor.rowcount != 1:
            raise InvalidCredentials

    return user_id

# create_session function: Creates a session and tracks how long its been going, auto signing out after expiring
def create_session(user_id: int, db_path: Path) -> str:
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expires_at = time.time() + SESSION_TTL_SECONDS
    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
            (token_hash, user_id, expires_at),
        )
        connection.commit()
    return token

# get_session_username function: Keeps track of signed in user upon page refresh
def get_session_username(token: str, db_path: Path) -> str | None:
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with closing(sqlite3.connect(db_path)) as connection:
        row =connection.execute(
            "SELECT u.username, s.expires_at FROM sessions s "
            "JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?",
            (token_hash,),
        ).fetchone()
    if row is None:
        return None
    username, expires_at = row
    if time.time() > expires_at:
        return None
    return username

# delete_session function: Allows us to delete the session and re-sign in or register
def delete_session(token: str, db_path: Path)   -> None:
    """Delete the session for this token if it exists."""
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute(
            "DELETE FROM sessions WHERE token_hash = ?",
            (token_hash,),
        )
        connection.commit()