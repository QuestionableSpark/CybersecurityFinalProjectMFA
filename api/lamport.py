import hashlib
import os
import hmac

def _sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()

def new_seed() -> str:
    """Return a random 32 byte secret string as a hex string."""
    return os.urandom(32).hex()

def hash_chain(seed_hex: str, length: int) -> list[str]:
    """Generates a Lamport hash chain of a given length from a starting seed."""

    if length < 1:
        raise ValueError("Length must be at least 1")
    current = bytes.fromhex(seed_hex)
    chain = [current.hex()]
    for _ in range(length):
        current = _sha256(current)
        chain.append(current.hex())
    return chain

def verify_chain_step(
        revealed_hex: str, anchor_hex: str, steps: int = 1
) -> bool:
    """Verifies that hashing 'revealed_hex' 'steps' times equals the 'anchor'"""
    if steps < 1:
        return False
    try:
        current = bytes.fromhex(revealed_hex)
        anchor = bytes.fromhex(anchor_hex)
    except ValueError:  # not a valid hex
        return False
    for _ in range(steps):
        current = _sha256(current)
    return hmac.compare_digest(current, anchor)