"""
Configuration module for Wardian AI Moderator.

Provides secure secrets management via AWS Secrets Manager with local fallback.
"""

from .secrets import (
    SecretsManager,
    get_secrets_manager,
    get_secret,
    USE_AWS_SECRETS,
)

__all__ = [
    "SecretsManager",
    "get_secrets_manager",
    "get_secret",
    "USE_AWS_SECRETS",
]
