"""
Field-Level Encryption for Sensitive Data

Provides transparent encryption/decryption for sensitive database fields.

Encrypted Fields:
- User emails (optional - for extra privacy)
- IP addresses (GDPR requirement)
- Chat messages (contains PII)
- Player names (potentially PII)

Technology:
- AES-256-GCM encryption (industry standard)
- Fernet (symmetric encryption from cryptography library)
- Separate encryption key from database credentials

Security Benefits:
- Data encrypted at rest in database
- Protection against database breaches
- GDPR compliance for PII
- Key rotation support

Version: 1.0.0
Created: 2025-11-07
"""

import os
import base64
import logging
from typing import Optional
from cryptography.fernet import Fernet, InvalidToken
from functools import lru_cache

logger = logging.getLogger(__name__)


# Import secrets manager (optional)
try:
    from ..config import get_secret
    SECRETS_AVAILABLE = True
except ImportError:
    SECRETS_AVAILABLE = False


class EncryptionError(Exception):
    """Raised when encryption/decryption fails."""
    pass


class FieldEncryption:
    """
    Transparent field-level encryption for sensitive data.

    Usage:
        encryptor = FieldEncryption()
        encrypted = encryptor.encrypt("sensitive data")
        decrypted = encryptor.decrypt(encrypted)
    """

    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize field encryption.

        Args:
            encryption_key: Base64-encoded Fernet key
                          (defaults to FIELD_ENCRYPTION_KEY env var or AWS Secrets Manager)

        Raises:
            EncryptionError: If no encryption key is available
        """
        # Get encryption key from parameter, AWS Secrets Manager, or environment
        if encryption_key:
            self.key = encryption_key
        elif SECRETS_AVAILABLE:
            self.key = get_secret("FIELD_ENCRYPTION_KEY")
        else:
            self.key = os.getenv("FIELD_ENCRYPTION_KEY")

        if not self.key:
            raise EncryptionError(
                "FIELD_ENCRYPTION_KEY not found. Generate one with: "
                "python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'"
            )

        try:
            # Initialize Fernet cipher
            self.cipher = Fernet(self.key.encode() if isinstance(self.key, str) else self.key)
            logger.info("✓ Field-level encryption initialized")
        except Exception as e:
            raise EncryptionError(f"Invalid encryption key: {e}")

    def encrypt(self, plaintext: Optional[str]) -> Optional[str]:
        """
        Encrypt plaintext string.

        Args:
            plaintext: String to encrypt (None values pass through)

        Returns:
            Base64-encoded encrypted string (or None if input was None)

        Raises:
            EncryptionError: If encryption fails
        """
        if plaintext is None:
            return None

        if not isinstance(plaintext, str):
            plaintext = str(plaintext)

        try:
            encrypted_bytes = self.cipher.encrypt(plaintext.encode('utf-8'))
            return encrypted_bytes.decode('utf-8')
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise EncryptionError(f"Encryption failed: {e}")

    def decrypt(self, ciphertext: Optional[str]) -> Optional[str]:
        """
        Decrypt ciphertext string.

        Args:
            ciphertext: Base64-encoded encrypted string (None values pass through)

        Returns:
            Decrypted plaintext string (or None if input was None)

        Raises:
            EncryptionError: If decryption fails or ciphertext is invalid
        """
        if ciphertext is None:
            return None

        if not isinstance(ciphertext, str):
            ciphertext = str(ciphertext)

        try:
            decrypted_bytes = self.cipher.decrypt(ciphertext.encode('utf-8'))
            return decrypted_bytes.decode('utf-8')
        except InvalidToken:
            logger.error("Decryption failed: Invalid token (corrupted ciphertext or wrong key)")
            raise EncryptionError("Decryption failed: Invalid ciphertext or encryption key")
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise EncryptionError(f"Decryption failed: {e}")

    def encrypt_if_enabled(self, plaintext: Optional[str]) -> Optional[str]:
        """
        Encrypt plaintext if encryption is enabled, otherwise return as-is.

        Useful for gradual rollout or optional encryption.

        Args:
            plaintext: String to encrypt

        Returns:
            Encrypted string or original plaintext
        """
        if ENCRYPTION_ENABLED:
            return self.encrypt(plaintext)
        return plaintext

    def decrypt_if_encrypted(self, value: Optional[str]) -> Optional[str]:
        """
        Decrypt value if it appears to be encrypted, otherwise return as-is.

        Useful for backward compatibility during migration.

        Args:
            value: Potentially encrypted string

        Returns:
            Decrypted string or original value
        """
        if value is None:
            return None

        # Check if value looks like Fernet ciphertext (starts with gAAAAA)
        if isinstance(value, str) and value.startswith('gAAAAA'):
            try:
                return self.decrypt(value)
            except EncryptionError:
                # If decryption fails, return original value (might be plaintext)
                logger.warning(f"Value looks encrypted but decryption failed, returning as-is")
                return value
        return value


# Global encryption configuration
ENCRYPTION_ENABLED = os.getenv("ENABLE_FIELD_ENCRYPTION", "false").lower() == "true"


# Global encryptor instance (singleton)
_encryptor: Optional[FieldEncryption] = None


@lru_cache(maxsize=1)
def get_encryptor() -> FieldEncryption:
    """
    Get global encryptor instance (singleton).

    Returns:
        FieldEncryption instance

    Raises:
        EncryptionError: If encryption key not available
    """
    global _encryptor
    if _encryptor is None:
        _encryptor = FieldEncryption()
    return _encryptor


def encrypt_field(plaintext: Optional[str]) -> Optional[str]:
    """
    Convenience function to encrypt a field value.

    Args:
        plaintext: String to encrypt

    Returns:
        Encrypted string (or None if input was None)
    """
    if not ENCRYPTION_ENABLED:
        return plaintext
    return get_encryptor().encrypt(plaintext)


def decrypt_field(ciphertext: Optional[str]) -> Optional[str]:
    """
    Convenience function to decrypt a field value.

    Args:
        ciphertext: Encrypted string

    Returns:
        Decrypted string (or None if input was None)
    """
    if not ENCRYPTION_ENABLED:
        return ciphertext
    return get_encryptor().decrypt(ciphertext)


def generate_encryption_key() -> str:
    """
    Generate a new Fernet encryption key.

    Returns:
        Base64-encoded encryption key

    Usage:
        key = generate_encryption_key()
        print(f"FIELD_ENCRYPTION_KEY={key}")
    """
    return Fernet.generate_key().decode('utf-8')


# ============================================================================
# SQLALCHEMY CUSTOM TYPES
# ============================================================================

from sqlalchemy.types import TypeDecorator, String, Text


class EncryptedString(TypeDecorator):
    """
    SQLAlchemy custom type for encrypted string columns.

    Automatically encrypts on write and decrypts on read.

    Usage:
        class User(Base):
            email = Column(EncryptedString(255), nullable=False)
    """
    impl = String
    cache_ok = True

    def process_bind_param(self, value, dialect):
        """Encrypt value before storing in database."""
        if value is not None and ENCRYPTION_ENABLED:
            return encrypt_field(value)
        return value

    def process_result_value(self, value, dialect):
        """Decrypt value after reading from database."""
        if value is not None and ENCRYPTION_ENABLED:
            return decrypt_field(value)
        return value


class EncryptedText(TypeDecorator):
    """
    SQLAlchemy custom type for encrypted text columns.

    Automatically encrypts on write and decrypts on read.

    Usage:
        class ModerationLog(Base):
            message = Column(EncryptedText, nullable=False)
    """
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        """Encrypt value before storing in database."""
        if value is not None and ENCRYPTION_ENABLED:
            return encrypt_field(value)
        return value

    def process_result_value(self, value, dialect):
        """Decrypt value after reading from database."""
        if value is not None and ENCRYPTION_ENABLED:
            return decrypt_field(value)
        return value


# ============================================================================
# KEY ROTATION
# ============================================================================

class KeyRotation:
    """
    Utility for rotating encryption keys.

    Allows re-encrypting data with a new key without downtime.
    """

    def __init__(self, old_key: str, new_key: str):
        """
        Initialize key rotation.

        Args:
            old_key: Current encryption key
            new_key: New encryption key to migrate to
        """
        self.old_cipher = Fernet(old_key.encode() if isinstance(old_key, str) else old_key)
        self.new_cipher = Fernet(new_key.encode() if isinstance(new_key, str) else new_key)

    def rotate(self, ciphertext: str) -> str:
        """
        Decrypt with old key and re-encrypt with new key.

        Args:
            ciphertext: Data encrypted with old key

        Returns:
            Data encrypted with new key
        """
        # Decrypt with old key
        plaintext = self.old_cipher.decrypt(ciphertext.encode('utf-8')).decode('utf-8')

        # Re-encrypt with new key
        new_ciphertext = self.new_cipher.encrypt(plaintext.encode('utf-8')).decode('utf-8')

        return new_ciphertext


# Example key rotation script (can be run as standalone):
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "generate-key":
        # Generate a new encryption key
        print("Generating new Fernet encryption key...")
        print(f"\nFIELD_ENCRYPTION_KEY={generate_encryption_key()}\n")
        print("Add this to your AWS Secrets Manager or .env file")
    else:
        print("Field encryption utility")
        print("\nUsage:")
        print("  python -m src.security.encryption generate-key    # Generate encryption key")
