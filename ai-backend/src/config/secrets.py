"""
AWS Secrets Manager Integration

Provides secure secret retrieval from AWS Secrets Manager with local fallback.
Enables secret rotation without application redeployment.

Environment Variables Required:
- AWS_REGION (default: us-east-1)
- AWS_SECRET_NAME (default: wardian/production)
- USE_AWS_SECRETS (default: false) - Set to 'true' to enable AWS Secrets Manager

Security Benefits:
- Centralized secret storage
- Automatic secret rotation
- Audit trail via AWS CloudTrail
- Encryption at rest and in transit
- IAM-based access control
"""

import os
import json
import logging
from typing import Optional, Dict, Any
from functools import lru_cache

logger = logging.getLogger(__name__)

# Check if AWS Secrets Manager is enabled
USE_AWS_SECRETS = os.getenv("USE_AWS_SECRETS", "false").lower() == "true"

# Try to import boto3 (only required if AWS Secrets Manager is enabled)
if USE_AWS_SECRETS:
    try:
        import boto3
        from botocore.exceptions import ClientError, BotoCoreError
        AWS_AVAILABLE = True
    except ImportError:
        logger.error("USE_AWS_SECRETS is true but boto3 is not installed. Run: pip install boto3")
        AWS_AVAILABLE = False
else:
    AWS_AVAILABLE = False


class SecretsManager:
    """
    Manages secrets from AWS Secrets Manager with local environment fallback.

    Usage:
        secrets = SecretsManager()
        db_url = secrets.get("DATABASE_URL")
        anthropic_key = secrets.get("ANTHROPIC_API_KEY")
    """

    def __init__(
        self,
        secret_name: Optional[str] = None,
        region_name: Optional[str] = None
    ):
        """
        Initialize Secrets Manager client.

        Args:
            secret_name: AWS secret name (default: from AWS_SECRET_NAME env var)
            region_name: AWS region (default: from AWS_REGION env var)
        """
        self.use_aws = USE_AWS_SECRETS and AWS_AVAILABLE
        self.secret_name = secret_name or os.getenv("AWS_SECRET_NAME", "wardian/production")
        self.region_name = region_name or os.getenv("AWS_REGION", "us-east-1")

        self._secrets_cache: Optional[Dict[str, Any]] = None
        self._client = None

        if self.use_aws:
            try:
                self._client = boto3.client(
                    service_name='secretsmanager',
                    region_name=self.region_name
                )
                logger.info(f"✓ AWS Secrets Manager initialized (region: {self.region_name}, secret: {self.secret_name})")
            except Exception as e:
                logger.error(f"✗ Failed to initialize AWS Secrets Manager: {e}")
                self.use_aws = False
        else:
            logger.info("Using local environment variables for secrets")

    def _fetch_secrets_from_aws(self) -> Dict[str, Any]:
        """
        Fetch all secrets from AWS Secrets Manager.

        Returns:
            Dictionary of secret key-value pairs

        Raises:
            Exception if secret retrieval fails
        """
        if not self._client:
            raise Exception("AWS Secrets Manager client not initialized")

        try:
            response = self._client.get_secret_value(SecretId=self.secret_name)

            # Secrets can be stored as string or binary
            if 'SecretString' in response:
                secret_dict = json.loads(response['SecretString'])
            else:
                secret_dict = json.loads(response['SecretBinary'].decode('utf-8'))

            logger.info(f"✓ Fetched {len(secret_dict)} secrets from AWS Secrets Manager")
            return secret_dict

        except ClientError as e:
            error_code = e.response['Error']['Code']

            if error_code == 'ResourceNotFoundException':
                raise Exception(f"Secret '{self.secret_name}' not found in AWS Secrets Manager")
            elif error_code == 'InvalidRequestException':
                raise Exception(f"Invalid request to AWS Secrets Manager: {e}")
            elif error_code == 'InvalidParameterException':
                raise Exception(f"Invalid parameter in AWS Secrets Manager request: {e}")
            elif error_code == 'DecryptionFailure':
                raise Exception(f"Failed to decrypt secret from AWS Secrets Manager: {e}")
            elif error_code == 'InternalServiceError':
                raise Exception(f"AWS Secrets Manager internal error: {e}")
            else:
                raise Exception(f"AWS Secrets Manager error ({error_code}): {e}")

        except BotoCoreError as e:
            raise Exception(f"AWS SDK error: {e}")

    def _load_secrets(self) -> Dict[str, Any]:
        """
        Load secrets from AWS or environment variables (cached).

        Returns:
            Dictionary of secret key-value pairs
        """
        if self._secrets_cache is not None:
            return self._secrets_cache

        if self.use_aws:
            try:
                self._secrets_cache = self._fetch_secrets_from_aws()
            except Exception as e:
                logger.error(f"✗ Failed to fetch from AWS Secrets Manager: {e}")
                logger.warning("Falling back to local environment variables")
                self._secrets_cache = {}
        else:
            self._secrets_cache = {}

        return self._secrets_cache

    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        Get a secret value by key.

        Tries AWS Secrets Manager first, then falls back to environment variable.

        Args:
            key: Secret key name (e.g., "DATABASE_URL")
            default: Default value if key not found

        Returns:
            Secret value or default
        """
        # Try AWS Secrets Manager cache first
        secrets = self._load_secrets()
        if key in secrets:
            return secrets[key]

        # Fallback to environment variable
        value = os.getenv(key, default)

        if value is None:
            logger.warning(f"Secret '{key}' not found in AWS Secrets Manager or environment variables")

        return value

    def refresh(self) -> None:
        """
        Refresh secrets cache from AWS Secrets Manager.

        Call this periodically to pick up rotated secrets.
        """
        self._secrets_cache = None
        logger.info("Secrets cache cleared, will reload on next access")


# Global secrets manager instance
_secrets_manager: Optional[SecretsManager] = None


@lru_cache(maxsize=1)
def get_secrets_manager() -> SecretsManager:
    """
    Get global secrets manager instance (singleton).

    Returns:
        SecretsManager instance
    """
    global _secrets_manager
    if _secrets_manager is None:
        _secrets_manager = SecretsManager()
    return _secrets_manager


def get_secret(key: str, default: Optional[str] = None) -> Optional[str]:
    """
    Convenience function to get a secret value.

    Args:
        key: Secret key name
        default: Default value if not found

    Returns:
        Secret value or default
    """
    return get_secrets_manager().get(key, default)


# Example AWS Secrets Manager secret JSON structure:
# {
#   "DATABASE_URL": "postgresql://user:pass@host:5432/wardian",
#   "ANTHROPIC_API_KEY": "sk-ant-...",
#   "JWT_SECRET_KEY": "random-secret-key",
#   "STRIPE_SECRET_KEY": "sk_live_...",
#   "STRIPE_WEBHOOK_SECRET": "whsec_...",
#   "REDIS_PASSWORD": "redis-password"
# }
