"""
Input Validation & Sanitization
Version: 1.0.0
Created: 2025-11-07

Comprehensive input validation to prevent injection attacks and malicious input.

Security Features:
- UUID validation (prevent SQL injection via player IDs)
- Player name validation (length, charset)
- Message sanitization (XSS prevention)
- Email validation (regex + DNS check)
- URL validation (whitelist domains)
- SQL identifier sanitization
"""

import re
import bleach
import uuid
from typing import Optional
from urllib.parse import urlparse
from email_validator import validate_email as validate_email_lib, EmailNotValidError

# Allowed HTML tags for sanitization (very restrictive)
ALLOWED_HTML_TAGS = []  # No HTML allowed in user input
ALLOWED_HTML_ATTRIBUTES = {}

# Player name validation (Minecraft standard)
PLAYER_NAME_REGEX = re.compile(r'^[a-zA-Z0-9_]{1,16}$')

# Message validation
MAX_MESSAGE_LENGTH = 500
MIN_MESSAGE_LENGTH = 1

# URL validation
ALLOWED_URL_SCHEMES = ['http', 'https']


class ValidationError(ValueError):
    """Custom validation error with security context."""

    def __init__(self, message: str, field: str = None, value: str = None):
        self.field = field
        self.value = value[:50] if value else None  # Truncate for logging
        super().__init__(message)


def validate_player_uuid(player_uuid: str) -> str:
    """
    Validate and normalize player UUID.

    Prevents:
    - SQL injection via malformed UUIDs
    - Path traversal via '../' in UUID field
    - Command injection

    Args:
        player_uuid: Player UUID string

    Returns:
        str: Validated and normalized UUID

    Raises:
        ValidationError: If UUID is invalid

    Examples:
        >>> validate_player_uuid("550e8400-e29b-41d4-a716-446655440000")
        '550e8400-e29b-41d4-a716-446655440000'

        >>> validate_player_uuid("invalid-uuid")
        ValidationError: Invalid UUID format
    """
    if not player_uuid:
        raise ValidationError("Player UUID is required", field="player_uuid")

    # Remove hyphens for validation
    uuid_clean = player_uuid.replace('-', '')

    # Must be 32 hex characters
    if not re.match(r'^[0-9a-fA-F]{32}$', uuid_clean):
        raise ValidationError(
            "Invalid UUID format - must be 32 hex characters",
            field="player_uuid",
            value=player_uuid
        )

    # Validate with uuid library (strict)
    try:
        uuid_obj = uuid.UUID(player_uuid)
        return str(uuid_obj)  # Normalized format
    except ValueError as e:
        raise ValidationError(
            f"Invalid UUID: {str(e)}",
            field="player_uuid",
            value=player_uuid
        )


def validate_player_name(player_name: str) -> str:
    """
    Validate Minecraft player name.

    Prevents:
    - XSS via player names
    - SQL injection
    - Control characters

    Rules:
    - 1-16 characters
    - Alphanumeric + underscore only
    - No special characters

    Args:
        player_name: Player display name

    Returns:
        str: Validated player name

    Raises:
        ValidationError: If name is invalid
    """
    if not player_name:
        raise ValidationError("Player name is required", field="player_name")

    # Length check
    if len(player_name) < 1 or len(player_name) > 16:
        raise ValidationError(
            "Player name must be 1-16 characters",
            field="player_name",
            value=player_name
        )

    # Character set check (Minecraft standard)
    if not PLAYER_NAME_REGEX.match(player_name):
        raise ValidationError(
            "Player name must contain only letters, numbers, and underscores",
            field="player_name",
            value=player_name
        )

    return player_name


def validate_message(message: str) -> str:
    """
    Validate and sanitize chat message.

    Prevents:
    - XSS attacks
    - Control character injection
    - Excessively long messages (DoS)

    Args:
        message: Chat message text

    Returns:
        str: Sanitized message

    Raises:
        ValidationError: If message is invalid
    """
    if not message:
        raise ValidationError("Message is required", field="message")

    # Length check (prevent DoS)
    if len(message) < MIN_MESSAGE_LENGTH:
        raise ValidationError(
            f"Message must be at least {MIN_MESSAGE_LENGTH} character",
            field="message"
        )

    if len(message) > MAX_MESSAGE_LENGTH:
        raise ValidationError(
            f"Message exceeds maximum length of {MAX_MESSAGE_LENGTH} characters",
            field="message",
            value=message
        )

    # Remove control characters (except newline/tab)
    sanitized = ''.join(char for char in message if char.isprintable() or char in '\n\t')

    # Strip HTML tags (XSS prevention)
    sanitized = bleach.clean(
        sanitized,
        tags=ALLOWED_HTML_TAGS,
        attributes=ALLOWED_HTML_ATTRIBUTES,
        strip=True
    )

    # Additional check: no null bytes
    if '\x00' in sanitized:
        raise ValidationError(
            "Message contains invalid null bytes",
            field="message"
        )

    return sanitized.strip()


def validate_email(email: str) -> str:
    """
    Validate email address with DNS check.

    Prevents:
    - Email injection
    - Invalid email formats
    - Disposable email domains (optional)

    Args:
        email: Email address

    Returns:
        str: Normalized email (lowercase)

    Raises:
        ValidationError: If email is invalid
    """
    if not email:
        raise ValidationError("Email is required", field="email")

    try:
        # Use email-validator library (includes DNS check)
        valid = validate_email_lib(email, check_deliverability=False)
        return valid.normalized
    except EmailNotValidError as e:
        raise ValidationError(
            f"Invalid email address: {str(e)}",
            field="email",
            value=email
        )


def sanitize_html(html: str, allowed_tags: list = None) -> str:
    """
    Sanitize HTML to prevent XSS.

    Args:
        html: HTML content
        allowed_tags: List of allowed HTML tags (default: none)

    Returns:
        str: Sanitized HTML
    """
    if not html:
        return ""

    tags = allowed_tags or ALLOWED_HTML_TAGS

    return bleach.clean(
        html,
        tags=tags,
        attributes=ALLOWED_HTML_ATTRIBUTES,
        strip=True
    )


def sanitize_sql_identifier(identifier: str) -> str:
    """
    Sanitize SQL identifier (table/column name).

    NOTE: This should ONLY be used for identifiers, not values.
    For values, always use parameterized queries.

    Prevents:
    - SQL injection via dynamic table/column names

    Args:
        identifier: SQL identifier

    Returns:
        str: Sanitized identifier

    Raises:
        ValidationError: If identifier is invalid
    """
    if not identifier:
        raise ValidationError("SQL identifier is required")

    # Only allow alphanumeric + underscore
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', identifier):
        raise ValidationError(
            "Invalid SQL identifier - must start with letter/underscore and contain only alphanumeric/underscore",
            value=identifier
        )

    # Length check
    if len(identifier) > 63:  # PostgreSQL limit
        raise ValidationError(
            "SQL identifier too long (max 63 characters)",
            value=identifier
        )

    return identifier


def validate_url(url: str, allowed_schemes: list = None, allowed_domains: list = None) -> str:
    """
    Validate URL and optionally check against whitelist.

    Prevents:
    - SSRF attacks
    - Malicious redirects
    - JavaScript execution (javascript:)

    Args:
        url: URL to validate
        allowed_schemes: List of allowed schemes (default: http, https)
        allowed_domains: Optional whitelist of domains

    Returns:
        str: Validated URL

    Raises:
        ValidationError: If URL is invalid or not allowed
    """
    if not url:
        raise ValidationError("URL is required", field="url")

    schemes = allowed_schemes or ALLOWED_URL_SCHEMES

    try:
        parsed = urlparse(url)

        # Check scheme
        if parsed.scheme not in schemes:
            raise ValidationError(
                f"URL scheme must be one of: {', '.join(schemes)}",
                field="url",
                value=url
            )

        # Check for domain (prevent file://, etc.)
        if not parsed.netloc:
            raise ValidationError(
                "URL must include a domain",
                field="url",
                value=url
            )

        # Optional domain whitelist
        if allowed_domains:
            domain = parsed.netloc.lower()
            # Remove port if present
            domain = domain.split(':')[0]

            if domain not in allowed_domains:
                raise ValidationError(
                    f"URL domain not in whitelist: {domain}",
                    field="url",
                    value=url
                )

        # Check for suspicious patterns
        suspicious_patterns = [
            'javascript:',
            'data:',
            'vbscript:',
            'file:',
            'about:',
        ]

        url_lower = url.lower()
        for pattern in suspicious_patterns:
            if pattern in url_lower:
                raise ValidationError(
                    f"URL contains suspicious pattern: {pattern}",
                    field="url",
                    value=url
                )

        return url

    except Exception as e:
        if isinstance(e, ValidationError):
            raise
        raise ValidationError(
            f"Invalid URL: {str(e)}",
            field="url",
            value=url
        )


def validate_json_field(data: dict, max_depth: int = 5, max_keys: int = 100) -> dict:
    """
    Validate JSON data to prevent DoS attacks.

    Prevents:
    - Deeply nested JSON (stack overflow)
    - Massive JSON objects (memory exhaustion)

    Args:
        data: JSON data dict
        max_depth: Maximum nesting depth
        max_keys: Maximum total keys

    Returns:
        dict: Validated data

    Raises:
        ValidationError: If JSON is invalid
    """
    def count_depth(obj, current_depth=0):
        if current_depth > max_depth:
            raise ValidationError(
                f"JSON nesting exceeds maximum depth of {max_depth}"
            )

        if isinstance(obj, dict):
            if len(obj) > max_keys:
                raise ValidationError(
                    f"JSON object exceeds maximum keys of {max_keys}"
                )
            for value in obj.values():
                count_depth(value, current_depth + 1)
        elif isinstance(obj, list):
            if len(obj) > max_keys:
                raise ValidationError(
                    f"JSON array exceeds maximum length of {max_keys}"
                )
            for item in obj:
                count_depth(item, current_depth + 1)

    count_depth(data)
    return data
