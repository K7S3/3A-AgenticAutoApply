"""
Security utilities for password encryption and other security features.
"""
from cryptography.fernet import Fernet
from app.core.config import settings
import base64
import hashlib


class CredentialEncryption:
    """
    Handles encryption and decryption of sensitive credentials using Fernet symmetric encryption.
    """

    def __init__(self):
        """Initialize with key from settings."""
        # Ensure the key is properly formatted for Fernet
        key = settings.CREDENTIALS_SECRET_KEY.encode()

        # If the key isn't a valid Fernet key, derive one from it
        if len(key) != 44:  # Fernet keys are 44 bytes base64-encoded
            # Derive a 32-byte key using SHA256
            derived_key = hashlib.sha256(key).digest()
            # Encode to base64 for Fernet
            key = base64.urlsafe_b64encode(derived_key)

        self.fernet = Fernet(key)

    def encrypt(self, plaintext: str) -> bytes:
        """
        Encrypt plaintext password.

        Args:
            plaintext: Password in plain text

        Returns:
            Encrypted password as bytes
        """
        if not plaintext:
            raise ValueError("Cannot encrypt empty password")

        return self.fernet.encrypt(plaintext.encode())

    def decrypt(self, encrypted: bytes) -> str:
        """
        Decrypt encrypted password.

        Args:
            encrypted: Encrypted password as bytes

        Returns:
            Decrypted password as string
        """
        if not encrypted:
            raise ValueError("Cannot decrypt empty value")

        return self.fernet.decrypt(encrypted).decode()


def get_credential_encryptor() -> CredentialEncryption:
    """Get credential encryption instance."""
    return CredentialEncryption()


def hash_text(text: str) -> str:
    """
    Create SHA256 hash of text for caching/lookup purposes.

    Args:
        text: Text to hash

    Returns:
        Hex digest of SHA256 hash
    """
    return hashlib.sha256(text.encode()).hexdigest()


def normalize_question(question: str) -> str:
    """
    Normalize question text for consistent caching.
    Removes extra whitespace, converts to lowercase.

    Args:
        question: Original question text

    Returns:
        Normalized question text
    """
    return " ".join(question.lower().split())
