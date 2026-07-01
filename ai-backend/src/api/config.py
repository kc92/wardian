"""Customer configuration utilities."""

from typing import Optional
from sqlalchemy.orm import Session
import logging

from src.db.crud import get_customer_config
from src.db.models import AutomationLevel, CustomerConfig


logger = logging.getLogger(__name__)


def get_automation_level(db: Session, customer_id: int) -> AutomationLevel:
    """
    Get the automation level for a customer.

    This determines how automated the moderation actions should be:
    - alert_only: Only notify, take no automated action
    - auto_warn: Automatically warn players
    - auto_mute: Automatically mute players for violations
    - auto_kick: Automatically kick players for severe violations
    - full_auto: Full automation including bans

    Args:
        db: Database session
        customer_id: Customer ID

    Returns:
        AutomationLevel: Customer's automation level (defaults to AUTO_WARN)
    """
    try:
        config = get_customer_config(db, customer_id)

        if config and config.automation_level:
            logger.debug(
                f"Retrieved automation level for customer {customer_id}: "
                f"{config.automation_level.value}"
            )
            return config.automation_level

        # Default to auto_warn if no config found
        logger.debug(
            f"No config found for customer {customer_id}, using default: auto_warn"
        )
        return AutomationLevel.auto_warn

    except Exception as e:
        logger.error(
            f"Error retrieving automation level for customer {customer_id}: {e}"
        )
        # Safe default
        return AutomationLevel.auto_warn


def get_severity_threshold(db: Session, customer_id: int) -> int:
    """
    Get the severity threshold for a customer.

    Messages with severity below this threshold will only trigger alerts,
    not automated actions.

    Args:
        db: Database session
        customer_id: Customer ID

    Returns:
        int: Severity threshold (1-10, defaults to 7)
    """
    try:
        config = get_customer_config(db, customer_id)

        if config and config.severity_threshold:
            return config.severity_threshold

        # Default threshold
        return 7

    except Exception as e:
        logger.error(
            f"Error retrieving severity threshold for customer {customer_id}: {e}"
        )
        return 7


def get_confidence_threshold(db: Session, customer_id: int) -> float:
    """
    Get the confidence threshold for a customer.

    Actions will only be taken automatically if confidence is above this threshold.

    Args:
        db: Database session
        customer_id: Customer ID

    Returns:
        float: Confidence threshold (0.0-1.0, defaults to 0.85)
    """
    try:
        config = get_customer_config(db, customer_id)

        if config and config.confidence_threshold:
            return float(config.confidence_threshold)

        # Default threshold
        return 0.85

    except Exception as e:
        logger.error(
            f"Error retrieving confidence threshold for customer {customer_id}: {e}"
        )
        return 0.85


def should_require_manual_review(
    db: Session,
    customer_id: int,
    severity: int,
    confidence: float
) -> bool:
    """
    Determine if a moderation decision should require manual review.

    Manual review is required if:
    1. Severity is high (>= 8) but confidence is borderline
    2. Configuration explicitly requires it

    Args:
        db: Database session
        customer_id: Customer ID
        severity: Severity score (1-10)
        confidence: Confidence score (0.0-1.0)

    Returns:
        bool: True if manual review is required
    """
    try:
        config = get_customer_config(db, customer_id)

        # Get thresholds
        confidence_threshold = get_confidence_threshold(db, customer_id)

        # High severity but low confidence = manual review
        if severity >= 8 and confidence < confidence_threshold:
            logger.info(
                f"Manual review required for customer {customer_id}: "
                f"high severity ({severity}) but low confidence ({confidence})"
            )
            return True

        # Check if config requires manual review for all actions
        if config and config.require_manual_review:
            logger.info(
                f"Manual review required for customer {customer_id}: "
                f"enabled in configuration"
            )
            return True

        return False

    except Exception as e:
        logger.error(
            f"Error checking manual review requirement for customer {customer_id}: {e}"
        )
        # Safe default: require review on error
        return True


def get_customer_settings(db: Session, customer_id: int) -> dict:
    """
    Get all customer configuration settings as a dictionary.

    Useful for passing to moderation logic or displaying in UI.

    Args:
        db: Database session
        customer_id: Customer ID

    Returns:
        dict: Customer configuration settings
    """
    try:
        config = get_customer_config(db, customer_id)

        if not config:
            # Return defaults
            return {
                "automation_level": AutomationLevel.auto_warn.value,
                "severity_threshold": 7,
                "confidence_threshold": 0.85,
                "require_manual_review": False,
                "auto_escalate": True,
                "webhook_url": None,
            }

        return {
            "automation_level": config.automation_level.value if config.automation_level else "auto_warn",
            "severity_threshold": config.severity_threshold or 7,
            "confidence_threshold": float(config.confidence_threshold) if config.confidence_threshold else 0.85,
            "require_manual_review": config.require_manual_review or False,
            "auto_escalate": config.auto_escalate or True,
            "webhook_url": config.webhook_url,
        }

    except Exception as e:
        logger.error(
            f"Error retrieving customer settings for customer {customer_id}: {e}"
        )
        # Return defaults on error
        return {
            "automation_level": "auto_warn",
            "severity_threshold": 7,
            "confidence_threshold": 0.85,
            "require_manual_review": False,
            "auto_escalate": True,
            "webhook_url": None,
        }


__all__ = [
    "get_automation_level",
    "get_severity_threshold",
    "get_confidence_threshold",
    "should_require_manual_review",
    "get_customer_settings",
]
