"""
CRUD Operations for AI Game Moderator
Version: 1.0.0
Created: 2025-10-24

This module provides database CRUD (Create, Read, Update, Delete) operations
using SQLAlchemy ORM for all models.
"""

import secrets
import hashlib
import logging
import random
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import bcrypt

logger = logging.getLogger(__name__)

from .models import (
    Customer, ApiKey, CustomerConfig, UsageTracking,
    ModerationLog, PlayerHistory, AdminUser, ManualReview,
    CustomerStatus, CustomerTier, AutomationLevel,
    ModerationAction, ReviewStatus, AdminRole,
    User, Subscription, SubscriptionTier, SubscriptionStatus
)


# ============================================================================
# API KEY UTILITIES
# ============================================================================

def generate_api_key(prefix: str = "sk_live") -> str:
    """
    Generate a secure random API key.

    Args:
        prefix: Prefix for the key (e.g., 'sk_live', 'sk_test')

    Returns:
        str: Generated API key (e.g., 'sk_live_abc123...')
    """
    # Generate 32 random bytes and encode as hex
    random_part = secrets.token_hex(32)
    return f"{prefix}_{random_part}"


def hash_api_key(api_key: str) -> str:
    """
    Hash an API key using SHA-256.

    Args:
        api_key: Plain text API key

    Returns:
        str: SHA-256 hash of the key (hex encoded)
    """
    return hashlib.sha256(api_key.encode('utf-8')).hexdigest()


def verify_api_key(api_key: str, key_hash: str) -> bool:
    """
    Verify an API key against its hash using constant-time comparison.

    Args:
        api_key: Plain text API key
        key_hash: SHA-256 hash to verify against

    Returns:
        bool: True if key matches hash
    """
    computed_hash = hash_api_key(api_key)
    return secrets.compare_digest(computed_hash, key_hash)


def get_key_prefix(api_key: str) -> str:
    """
    Extract the prefix from an API key for identification.

    Args:
        api_key: Full API key

    Returns:
        str: First 16 characters of the key
    """
    return api_key[:16] if len(api_key) >= 16 else api_key


# ============================================================================
# SERVER OPERATIONS
# ============================================================================

def get_or_create_server_for_user(
    db: Session,
    user_id: int,
    server_identifier: Optional[str] = None,
    game_type: str = "minecraft"
) -> "Server":
    """
    Get or auto-create a server for a user.

    This function supports multi-server users by:
    1. If server_identifier provided, look up by user_id + server_identifier
    2. If not found or not provided, get user's first server
    3. If user has no servers, auto-create a default server

    Args:
        db: Database session
        user_id: User ID
        server_identifier: Optional server identifier from plugin/mod
        game_type: Game platform type (minecraft, rust, gmod, etc.)

    Returns:
        Server: Found or created server object
    """
    from .models import Server, GameType, ServerStatus

    # Try to find by server_identifier if provided
    if server_identifier:
        server = db.query(Server).filter(
            Server.user_id == user_id,
            Server.server_identifier == server_identifier
        ).first()

        if server:
            return server

    # Get user's first server
    server = db.query(Server).filter(
        Server.user_id == user_id
    ).order_by(Server.created_at).first()

    if server:
        return server

    # Auto-create default server
    try:
        game_type_enum = GameType[game_type.lower()]
    except KeyError:
        game_type_enum = GameType.minecraft  # Default fallback

    server = Server(
        user_id=user_id,
        name="Default Server",
        game_type=game_type_enum,
        server_identifier=server_identifier,
        status=ServerStatus.unknown
    )
    db.add(server)
    db.commit()
    db.refresh(server)

    return server


def get_server_by_identifier(
    db: Session,
    customer_id: int,
    server_identifier: str
) -> Optional["Server"]:
    """
    Get server by customer_id and server_identifier.

    Used by /v1/moderate endpoint to resolve server from identifier sent by plugin/mod.

    Args:
        db: Database session
        customer_id: Customer ID (from API key auth)
        server_identifier: Server identifier from plugin (e.g., "minecraft-25565")

    Returns:
        Server object if found, None otherwise
    """
    from .models import Server, User

    # Get user_id from customer (assuming 1:1 relationship)
    user = db.query(User).filter(User.customer_id == customer_id).first()
    if not user:
        return None

    # Look up server by user_id + server_identifier
    server = db.query(Server).filter(
        Server.user_id == user.id,
        Server.server_identifier == server_identifier
    ).first()

    return server


# ============================================================================
# CUSTOMER OPERATIONS
# ============================================================================

def create_customer(
    db: Session,
    email: str,
    tier: CustomerTier = CustomerTier.starter,
    tier_limit_messages: int = 10000,
    status: CustomerStatus = CustomerStatus.trial,
    stripe_customer_id: Optional[str] = None
) -> Customer:
    """
    Create a new customer account.

    Args:
        db: Database session
        email: Customer email address
        tier: Subscription tier
        tier_limit_messages: Monthly message limit
        status: Account status
        stripe_customer_id: Stripe customer ID (if applicable)

    Returns:
        Customer: Created customer object

    Raises:
        ValueError: If email already exists
    """
    # Check if email already exists
    existing = db.query(Customer).filter(Customer.email == email).first()
    if existing:
        raise ValueError(f"Customer with email {email} already exists")

    # Create customer
    customer = Customer(
        email=email,
        tier=tier,
        tier_limit_messages=tier_limit_messages,
        status=status,
        stripe_customer_id=stripe_customer_id
    )

    db.add(customer)
    db.commit()
    db.refresh(customer)

    return customer


def get_customer_by_id(db: Session, customer_id: int) -> Optional[Customer]:
    """Get customer by ID."""
    return db.query(Customer).filter(Customer.id == customer_id).first()


def get_customer_by_email(db: Session, email: str) -> Optional[Customer]:
    """Get customer by email address."""
    return db.query(Customer).filter(Customer.email == email).first()


def get_customer_by_api_key(db: Session, api_key: str) -> Optional[Customer]:
    """
    Get customer by API key (authenticates and returns customer).

    UPDATED: Uses SHA-256 with O(1) database lookup instead of bcrypt linear scan.

    Args:
        db: Database session
        api_key: Plain text API key

    Returns:
        Customer: Customer object if key is valid and active, None otherwise
    """
    # Hash the API key
    key_hash = hash_api_key(api_key)

    # Single database query with index on key_hash
    key_obj = db.query(ApiKey).filter(
        and_(
            ApiKey.key_hash == key_hash,
            ApiKey.is_active == True
        )
    ).first()

    if key_obj:
        # Verify using constant-time comparison (defense in depth)
        if secrets.compare_digest(key_hash, key_obj.key_hash):
            # Update last_used_at
            key_obj.last_used_at = datetime.utcnow()
            db.commit()
            return key_obj.customer

    return None


def update_customer_tier(
    db: Session,
    customer_id: int,
    tier: CustomerTier,
    tier_limit_messages: int
) -> Optional[Customer]:
    """Update customer subscription tier and limits."""
    customer = get_customer_by_id(db, customer_id)
    if not customer:
        return None

    customer.tier = tier
    customer.tier_limit_messages = tier_limit_messages
    db.commit()
    db.refresh(customer)

    return customer


# ============================================================================
# API KEY OPERATIONS
# ============================================================================

def create_api_key(
    db: Session,
    customer_id: int,
    name: str,
    description: Optional[str] = None,
    prefix: str = "sk_test"
) -> tuple[ApiKey, str]:
    """
    Create a new API key for a customer.

    Args:
        db: Database session
        customer_id: Customer ID
        name: User-friendly name for the key
        description: Optional description
        prefix: Key prefix (e.g., 'sk_live', 'sk_test')

    Returns:
        tuple: (ApiKey object, plaintext API key)
        Note: The plaintext key is only returned once!

    Raises:
        ValueError: If customer doesn't exist
    """
    # Verify customer exists
    customer = get_customer_by_id(db, customer_id)
    if not customer:
        raise ValueError(f"Customer with ID {customer_id} not found")

    # Generate API key
    plaintext_key = generate_api_key(prefix)
    key_hash = hash_api_key(plaintext_key)
    key_prefix = get_key_prefix(plaintext_key)

    # Create API key record
    api_key = ApiKey(
        customer_id=customer_id,
        key_hash=key_hash,
        key_prefix=key_prefix,
        name=name,
        description=description,
        is_active=True
    )

    db.add(api_key)
    db.commit()
    db.refresh(api_key)

    return api_key, plaintext_key


def get_api_keys_for_customer(
    db: Session,
    customer_id: int,
    active_only: bool = True
) -> List[ApiKey]:
    """Get all API keys for a customer."""
    query = db.query(ApiKey).filter(ApiKey.customer_id == customer_id)

    if active_only:
        query = query.filter(ApiKey.is_active == True)

    return query.all()


def deactivate_api_key(db: Session, key_id: int) -> Optional[ApiKey]:
    """Deactivate an API key (soft delete)."""
    api_key = db.query(ApiKey).filter(ApiKey.id == key_id).first()
    if not api_key:
        return None

    api_key.is_active = False
    db.commit()
    db.refresh(api_key)

    return api_key


# ============================================================================
# SAAS USER API KEY OPERATIONS (New System)
# ============================================================================

def get_or_create_customer_for_user(db: Session, user: User) -> Customer:
    """
    Get or create a Customer record for a SaaS User.

    When a SaaS user creates their first API key, we auto-create a Customer
    record to maintain compatibility with the moderation system (logs, usage, config).

    Args:
        db: Database session
        user: User object (from User table)

    Returns:
        Customer object (existing or newly created)
    """
    # Check if user already has API keys with customer_id
    existing_key = db.query(ApiKey).filter(
        ApiKey.user_id == user.id,
        ApiKey.customer_id.isnot(None)
    ).first()

    if existing_key and existing_key.customer_id:
        customer = get_customer_by_id(db, existing_key.customer_id)
        if customer:
            return customer

    # Get user's subscription to determine tier
    subscription = db.query(Subscription).filter(Subscription.user_id == user.id).first()

    # Map subscription tier to customer tier
    tier_mapping = {
        SubscriptionTier.starter: CustomerTier.starter,
        SubscriptionTier.growth: CustomerTier.growth,
        SubscriptionTier.pro: CustomerTier.enterprise,
    }

    customer_tier = tier_mapping.get(subscription.tier, CustomerTier.starter) if subscription else CustomerTier.starter

    # Determine customer status based on subscription status
    customer_status = CustomerStatus.trial
    if subscription:
        if subscription.status in (SubscriptionStatus.active, "active"):
            customer_status = CustomerStatus.active
        elif subscription.status in (SubscriptionStatus.suspended, "suspended"):
            customer_status = CustomerStatus.suspended
        elif subscription.status in (SubscriptionStatus.canceled, "canceled"):
            customer_status = CustomerStatus.canceled

    # Map subscription tier to message limits
    tier_limits = {
        SubscriptionTier.starter: 5000,
        SubscriptionTier.growth: 30000,
        SubscriptionTier.pro: 100000,
    }
    message_limit = tier_limits.get(subscription.tier, 5000) if subscription else 5000

    # Generate default server name from email
    email_prefix = user.email.split('@')[0] if '@' in user.email else user.email
    server_name = f"Server - {email_prefix}"

    # Create new Customer for this user with all required fields
    customer = Customer(
        email=user.email,
        server_name=server_name,
        tier=customer_tier,
        status=customer_status,
        automation_level=AutomationLevel.auto_warn,
        monthly_request_limit=message_limit
    )

    db.add(customer)
    db.commit()
    db.refresh(customer)

    return customer


def create_api_key_for_user(
    db: Session,
    user: User,
    name: str,
    description: Optional[str] = None,
    prefix: str = "sk_live"
) -> tuple[ApiKey, str]:
    """
    Create a new API key for a SaaS User.

    Automatically creates a linked Customer record if this is the user's first API key.
    Sets both user_id and customer_id on the ApiKey for backward compatibility.

    Args:
        db: Database session
        user: User object
        name: User-friendly name for the key
        description: Optional description
        prefix: Key prefix (e.g., 'sk_live', 'sk_test')

    Returns:
        tuple: (ApiKey object, plaintext API key)
        Note: The plaintext key is only returned once!
    """
    # Get or create customer for this user
    customer = get_or_create_customer_for_user(db, user)

    # Generate API key
    plaintext_key = generate_api_key(prefix)
    key_hash = hash_api_key(plaintext_key)
    key_prefix = get_key_prefix(plaintext_key)

    # Create API key record with both user_id and customer_id
    api_key = ApiKey(
        user_id=user.id,
        customer_id=customer.id,
        key_hash=key_hash,
        key_prefix=key_prefix,
        name=name,
        description=description,
        is_active=True
    )

    db.add(api_key)
    db.commit()
    db.refresh(api_key)

    return api_key, plaintext_key


def get_api_keys_for_user(
    db: Session,
    user_id: int,
    active_only: bool = True
) -> List[ApiKey]:
    """
    Get all API keys for a SaaS User.

    Args:
        db: Database session
        user_id: User ID
        active_only: If True, only return active keys

    Returns:
        List of ApiKey objects
    """
    query = db.query(ApiKey).filter(ApiKey.user_id == user_id)

    if active_only:
        query = query.filter(ApiKey.is_active == True)

    return query.all()


# ============================================================================
# CUSTOMER CONFIG OPERATIONS
# ============================================================================

def get_customer_config(db: Session, customer_id: int) -> Optional[CustomerConfig]:
    """
    Get customer configuration.

    Note: Config is auto-created by trigger when customer is created.
    """
    return db.query(CustomerConfig).filter(
        CustomerConfig.customer_id == customer_id
    ).first()


def update_customer_config(
    db: Session,
    customer_id: int,
    **kwargs
) -> Optional[CustomerConfig]:
    """
    Update customer configuration.

    Args:
        db: Database session
        customer_id: Customer ID
        **kwargs: Configuration fields to update

    Returns:
        CustomerConfig: Updated configuration
    """
    config = get_customer_config(db, customer_id)
    if not config:
        return None

    # Update fields
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)

    db.commit()
    db.refresh(config)

    return config


def get_effective_prefilter_config(
    db: Session,
    customer_id: int,
    server_id: Optional[int] = None,
    game_type: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get effective pre-filter configuration with inheritance hierarchy.

    Inheritance order (highest priority first):
    1. Server-specific config (server_config.pre_filter_config)
    2. Customer default config (customer_config.pre_filter_config)
    3. Game type defaults

    Args:
        db: Database session
        customer_id: Customer ID
        server_id: Optional server ID for server-specific config
        game_type: Optional game type for game-specific defaults

    Returns:
        Dict: Merged pre-filter configuration
    """
    from .models import Server, ServerConfig
    from ..ai.tolerance_levels import get_default_tolerance_for_game

    # Base defaults
    config = {
        "enabled": True,
        "block_urls": True,
        "block_spam": True,
        "max_caps_percentage": 70,
        "custom_blocked_words": [],
        "tolerance_level": "moderate",  # Default
    }

    # Get customer config
    customer_config = get_customer_config(db, customer_id)
    if customer_config and customer_config.pre_filter_config:
        # Merge customer pre-filter config
        config.update(customer_config.pre_filter_config)

        # Add customer tolerance level if set
        if hasattr(customer_config, 'default_tolerance_level') and customer_config.default_tolerance_level:
            config["tolerance_level"] = customer_config.default_tolerance_level

        # Add customer custom blocked words if set
        if customer_config.custom_blocked_words:
            config["custom_blocked_words"] = customer_config.custom_blocked_words

    # Get server-specific config (highest priority)
    if server_id:
        server = db.query(Server).filter(Server.id == server_id).first()
        if server:
            # Get game type from server if not provided
            if not game_type and server.game_type:
                game_type = server.game_type

            # Check for server config
            server_config = db.query(ServerConfig).filter(
                ServerConfig.server_id == server_id
            ).first()

            if server_config and server_config.pre_filter_config:
                # Merge server-specific overrides
                config.update(server_config.pre_filter_config)

            # Merge server custom blocked words if set
            if server_config and server_config.custom_blocked_words:
                # Combine customer and server blocked words
                combined_words = list(set(
                    config.get("custom_blocked_words", []) +
                    server_config.custom_blocked_words
                ))
                config["custom_blocked_words"] = combined_words

    # Apply game type defaults for tolerance level if not explicitly set
    if game_type and config.get("tolerance_level") == "moderate":
        # Check if we should use game-specific default
        game_default_tolerance = get_default_tolerance_for_game(game_type)
        if game_default_tolerance != "moderate":
            config["tolerance_level"] = game_default_tolerance

    return config


# ============================================================================
# USAGE TRACKING OPERATIONS
# ============================================================================

def get_or_create_usage_tracking(
    db: Session,
    customer_id: int,
    period: Optional[str] = None
) -> UsageTracking:
    """
    Get or create usage tracking record for a period.

    Args:
        db: Database session
        customer_id: Customer ID
        period: YYYY-MM format (defaults to current month)

    Returns:
        UsageTracking: Usage tracking record
    """
    if period is None:
        period = datetime.utcnow().strftime("%Y-%m")

    usage = db.query(UsageTracking).filter(
        and_(
            UsageTracking.customer_id == customer_id,
            UsageTracking.period == period
        )
    ).first()

    if not usage:
        usage = UsageTracking(
            customer_id=customer_id,
            period=period
        )
        db.add(usage)
        db.commit()
        db.refresh(usage)

    return usage


def increment_usage(
    db: Session,
    customer_id: int,
    messages_analyzed: int = 1,
    filtered_pre_llm: bool = False,
    llm_cost: Decimal = Decimal("0.0")
) -> UsageTracking:
    """
    Increment usage metrics for a customer.

    Args:
        db: Database session
        customer_id: Customer ID
        messages_analyzed: Number of messages analyzed (default 1)
        filtered_pre_llm: Whether message was filtered pre-LLM
        llm_cost: Cost of LLM call in USD

    Returns:
        UsageTracking: Updated usage record
    """
    usage = get_or_create_usage_tracking(db, customer_id)

    usage.messages_analyzed += messages_analyzed

    if filtered_pre_llm:
        usage.messages_filtered_pre_llm += 1
    else:
        usage.llm_calls += 1

    usage.total_cost_usd += llm_cost

    db.commit()
    db.refresh(usage)

    return usage


# ============================================================================
# MODERATION LOG OPERATIONS
# ============================================================================

def create_moderation_log(
    db: Session,
    customer_id: int,
    player_uuid: str,
    player_name: str,
    message: str,
    server_fk_id: Optional[int] = None,
    **kwargs
) -> ModerationLog:
    """
    Create a moderation log entry.

    Args:
        db: Database session
        customer_id: Customer ID
        player_uuid: Player UUID
        player_name: Player name
        message: Chat message
        server_fk_id: Server foreign key ID (for multi-server support)
        **kwargs: Additional fields (ai_category, ai_severity, etc.)

    Returns:
        ModerationLog: Created log entry

    Note: created_at is automatically set by database server_default
    """
    log = ModerationLog(
        customer_id=customer_id,
        server_fk_id=server_fk_id,
        player_uuid=player_uuid,
        player_name=player_name,
        message=message,
        **kwargs
    )

    db.add(log)
    db.commit()
    db.refresh(log)

    return log


def get_moderation_logs(
    db: Session,
    customer_id: int,
    limit: int = 50,
    offset: int = 0,
    player_uuid: Optional[str] = None,
    require_manual_review: Optional[bool] = None
) -> List[ModerationLog]:
    """
    Get moderation logs with optional filters.

    Args:
        db: Database session
        customer_id: Customer ID
        limit: Maximum number of logs to return
        offset: Offset for pagination
        player_uuid: Filter by player UUID
        require_manual_review: Filter by manual review requirement

    Returns:
        List[ModerationLog]: List of moderation logs
    """
    query = db.query(ModerationLog).filter(
        ModerationLog.customer_id == customer_id
    )

    if player_uuid:
        query = query.filter(ModerationLog.player_uuid == player_uuid)

    if require_manual_review is not None:
        query = query.filter(
            ModerationLog.manual_review_required == require_manual_review
        )

    return query.order_by(desc(ModerationLog.created_at)).limit(limit).offset(offset).all()


# ============================================================================
# PLAYER HISTORY OPERATIONS
# ============================================================================

def get_player_history(
    db: Session,
    customer_id: int,
    player_uuid: str,
    server_fk_id: Optional[int] = None
) -> Optional[PlayerHistory]:
    """
    Get player history for a specific player.

    Args:
        db: Database session
        customer_id: Customer ID
        player_uuid: Player UUID
        server_fk_id: Optional server FK (for per-server player history)

    Returns:
        PlayerHistory object or None
    """
    query = db.query(PlayerHistory).filter(
        and_(
            PlayerHistory.customer_id == customer_id,
            PlayerHistory.player_uuid == player_uuid
        )
    )

    # Filter by server if provided
    if server_fk_id is not None:
        query = query.filter(PlayerHistory.server_fk_id == server_fk_id)

    return query.first()


def update_player_history(
    db: Session,
    customer_id: int,
    player_uuid: str,
    player_name: str,
    action: Optional[str] = None,
    server_fk_id: Optional[int] = None
) -> PlayerHistory:
    """
    Update or create player history.

    This is typically called after logging a moderation event.

    Args:
        db: Database session
        customer_id: Customer ID
        player_uuid: Player UUID
        player_name: Player name
        action: Action taken ('warn', 'mute', 'kick', 'ban', or None)
        server_fk_id: Server foreign key ID (for per-server player history)

    Returns:
        PlayerHistory: Updated player history
    """
    history = get_player_history(db, customer_id, player_uuid, server_fk_id)

    if not history:
        # Create new history
        history = PlayerHistory(
            customer_id=customer_id,
            server_fk_id=server_fk_id,
            player_uuid=player_uuid,
            player_name=player_name,
            total_messages=0,
            total_violations=0,
            warnings_count=0,
            mutes_count=0,
            kicks_count=0,
            bans_count=0
        )
        db.add(history)

    # Update stats
    history.total_messages += 1
    history.player_name = player_name  # Update in case name changed
    history.last_seen = datetime.utcnow()

    if action and action != 'none':
        history.total_violations += 1

        if action == 'warn':
            history.warnings_count += 1
        elif action == 'mute':
            history.mutes_count += 1
        elif action == 'kick':
            history.kicks_count += 1
        elif action == 'ban':
            history.bans_count += 1

    db.commit()
    db.refresh(history)

    return history


# ============================================================================
# ADMIN USER OPERATIONS
# ============================================================================

def create_admin_user(
    db: Session,
    customer_id: int,
    email: str,
    password: str,
    name: str,
    role: AdminRole = AdminRole.admin
) -> AdminUser:
    """
    Create an admin user for a customer.

    Args:
        db: Database session
        customer_id: Customer ID
        email: Admin email
        password: Plain text password (will be hashed)
        name: Admin name
        role: Admin role

    Returns:
        AdminUser: Created admin user
    """
    # Hash password
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(12)).decode('utf-8')

    admin = AdminUser(
        customer_id=customer_id,
        email=email,
        password_hash=password_hash,
        name=name,
        role=role
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return admin


def verify_admin_credentials(
    db: Session,
    email: str,
    password: str
) -> Optional[AdminUser]:
    """
    Verify admin credentials and return admin user if valid.

    Args:
        db: Database session
        email: Admin email
        password: Plain text password

    Returns:
        AdminUser: Admin user if credentials are valid, None otherwise
    """
    admin = db.query(AdminUser).filter(
        and_(
            AdminUser.email == email,
            AdminUser.is_active == True
        )
    ).first()

    if not admin:
        return None

    # Verify password
    if bcrypt.checkpw(password.encode('utf-8'), admin.password_hash.encode('utf-8')):
        # Update last login
        admin.last_login_at = datetime.utcnow()
        db.commit()
        return admin

    return None


# ============================================================================
# MUTE OPERATIONS
# ============================================================================

def calculate_mute_expiry(duration_hours: Optional[int] = None) -> Optional[datetime]:
    """
    Calculate mute expiration timestamp.

    Args:
        duration_hours: Mute duration in hours (None = permanent)

    Returns:
        datetime: Expiration timestamp or None for permanent mute
    """
    if duration_hours is None:
        return None  # Permanent mute
    from datetime import timedelta
    return datetime.utcnow() + timedelta(hours=duration_hours)


def get_active_mute(
    db: Session,
    customer_id: int,
    player_uuid: str,
    server_id: Optional[str] = None
) -> Optional["Mute"]:
    """
    Get active mute for a player (query-time expiration check).

    Checks both server-specific and global mutes.

    Args:
        db: Database session
        customer_id: Customer ID
        player_uuid: Player UUID
        server_id: Server ID (checks both server-specific and global)

    Returns:
        Mute object if player is actively muted, None otherwise
    """
    from .models import Mute

    # Build query for active mutes
    query = db.query(Mute).filter(
        Mute.customer_id == customer_id,
        Mute.player_uuid == player_uuid,
        Mute.is_active == True
    )

    # Include both server-specific and global mutes
    if server_id:
        query = query.filter(
            or_(
                Mute.server_id == server_id,
                Mute.server_id.is_(None)  # Global mutes
            )
        )
    else:
        query = query.filter(Mute.server_id.is_(None))

    # Get most recent active mute
    mute = query.order_by(Mute.issued_at.desc()).first()

    # Check if expired (query-time validation)
    if mute and mute.expires_at and datetime.utcnow() > mute.expires_at:
        # Auto-deactivate expired mute
        mute.is_active = False
        db.commit()
        return None

    return mute


def create_mute(
    db: Session,
    customer_id: int,
    player_uuid: str,
    player_name: str,
    reason: str,
    issued_by: str = "system",
    duration: Optional[str] = None,
    server_id: Optional[str] = None
) -> "Mute":
    """
    Create a new mute for a player.

    Args:
        db: Database session
        customer_id: Customer ID
        player_uuid: Player UUID
        player_name: Player name
        reason: Reason for mute
        issued_by: Admin email or "system"
        duration: Mute duration as string ('1h', '6h', '1d', '7d', 'permanent') or hours as int
        server_id: Server ID (None = global mute)

    Returns:
        Mute object
    """
    from .models import Mute

    # Convert duration string to hours
    duration_hours = None
    if duration and duration != 'permanent':
        duration_map = {
            '1h': 1,
            '6h': 6,
            '1d': 24,
            '7d': 168,
            '30d': 720
        }
        duration_hours = duration_map.get(duration)
        if duration_hours is None:
            # Try parsing as integer (backward compatibility)
            try:
                duration_hours = int(duration)
            except (ValueError, TypeError):
                logger.warning(f"Invalid duration format: {duration}, defaulting to 1 hour")
                duration_hours = 1

    expires_at = calculate_mute_expiry(duration_hours)

    mute = Mute(
        customer_id=customer_id,
        player_uuid=player_uuid,
        player_name=player_name,
        reason=reason,
        issued_by=issued_by,
        expires_at=expires_at,
        server_id=server_id,
        is_active=True
    )

    db.add(mute)
    db.commit()
    db.refresh(mute)

    return mute


def unmute_player(
    db: Session,
    customer_id: int,
    player_uuid: str,
    unmuted_by: str = "system",
    server_id: Optional[str] = None
) -> Optional["Mute"]:
    """
    Unmute a player by deactivating their active mute.

    Args:
        db: Database session
        customer_id: Customer ID
        player_uuid: Player UUID
        unmuted_by: Admin email or "system"
        server_id: Server ID (None = unmute globally)

    Returns:
        Mute object that was deactivated, or None if no active mute
    """
    mute = get_active_mute(db, customer_id, player_uuid, server_id)

    if mute:
        mute.is_active = False
        mute.unmuted_at = datetime.utcnow()
        mute.unmuted_by = unmuted_by
        db.commit()
        db.refresh(mute)

    return mute


def get_mute_history(
    db: Session,
    customer_id: int,
    player_uuid: str,
    limit: int = 10
) -> List["Mute"]:
    """
    Get mute history for a player.

    Args:
        db: Database session
        customer_id: Customer ID
        player_uuid: Player UUID
        limit: Maximum number of records

    Returns:
        List of Mute objects (most recent first)
    """
    from .models import Mute

    return db.query(Mute).filter(
        Mute.customer_id == customer_id,
        Mute.player_uuid == player_uuid
    ).order_by(Mute.issued_at.desc()).limit(limit).all()


def get_active_mutes_for_customer(
    db: Session,
    customer_id: int,
    limit: int = 50,
    offset: int = 0
) -> List["Mute"]:
    """
    Get all active mutes for a customer.

    Args:
        db: Database session
        customer_id: Customer ID
        limit: Maximum number of records
        offset: Pagination offset

    Returns:
        List of active Mute objects
    """
    from .models import Mute

    return db.query(Mute).filter(
        Mute.customer_id == customer_id,
        Mute.is_active == True
    ).order_by(Mute.issued_at.desc()).limit(limit).offset(offset).all()


# ============================================================================
# ACTION POLLING OPERATIONS (Plugin Execution System)
# ============================================================================

def create_pending_action(
    db: Session,
    customer_id: int,
    action_type: str,
    player_uuid: str,
    player_name: str,
    reason: str,
    created_by: str,
    user_id: Optional[int] = None,
    server_fk_id: Optional[int] = None,
    duration: Optional[str] = None,
    expires_at: Optional[datetime] = None,
    action_params: Optional[Dict[str, Any]] = None,
    source_type: str = 'manual',
    source_id: Optional[int] = None,
    priority: int = 5,
    max_retries: int = 3
) -> "PendingAction":
    """
    Create a new pending action for plugin execution.

    Args:
        db: Database session
        customer_id: Customer ID
        action_type: 'ban', 'unban', 'kick', 'mute', 'unmute', 'warn'
        player_uuid: Player UUID
        player_name: Player display name
        reason: Action reason
        created_by: Email of admin creating action
        user_id: SaaS user ID (for multi-server)
        server_fk_id: Target server (NULL = all servers)
        duration: Duration string ('1h', '7d', 'permanent')
        expires_at: Calculated expiry timestamp
        action_params: Additional parameters (JSONB)
        source_type: Source of action ('manual_review', 'player_ban', etc.)
        source_id: Source record ID
        priority: Action priority (1=highest, 10=lowest)
        max_retries: Maximum retry attempts

    Returns:
        PendingAction: Created action object
    """
    from .models import PendingAction

    action = PendingAction(
        customer_id=customer_id,
        user_id=user_id,
        server_fk_id=server_fk_id,
        action_type=action_type,
        player_uuid=player_uuid,
        player_name=player_name,
        reason=reason,
        duration=duration,
        expires_at=expires_at,
        action_params=action_params or {},
        status='pending',
        created_by=created_by,
        source_type=source_type,
        source_id=source_id,
        priority=priority,
        max_retries=max_retries,
        retry_count=0
    )

    db.add(action)
    db.commit()
    db.refresh(action)

    logger.info(f"Created pending action {action.id}: {action_type} for {player_name} ({player_uuid})")

    return action


def get_pending_actions(
    db: Session,
    customer_id: int,
    server_fk_id: Optional[int] = None,
    server_identifier: Optional[str] = None,
    limit: int = 10
) -> List["PendingAction"]:
    """
    Get pending actions for polling and automatically claim them.

    Transitions actions from 'pending' to 'claimed' and sets claimed_by/claimed_at.
    Uses SELECT FOR UPDATE SKIP LOCKED to prevent race conditions.

    Args:
        db: Database session
        customer_id: Customer ID
        server_fk_id: Server ID (filters by NULL or matching)
        server_identifier: Server identifier for claimed_by field
        limit: Maximum actions to return

    Returns:
        List[PendingAction]: Claimed actions ready for execution
    """
    from .models import PendingAction

    # Query pending actions with row-level locking
    # Only return actions that are ready to retry (next_retry_at is NULL or has passed)
    query = db.query(PendingAction).filter(
        PendingAction.customer_id == customer_id,
        PendingAction.status == 'pending',
        or_(
            PendingAction.server_fk_id.is_(None),
            PendingAction.server_fk_id == server_fk_id
        ),
        # Exponential backoff filter - only get actions ready to retry
        or_(
            PendingAction.next_retry_at.is_(None),
            PendingAction.next_retry_at <= datetime.utcnow()
        )
    ).order_by(
        PendingAction.priority.asc(),
        PendingAction.created_at.asc()
    ).limit(limit).with_for_update(skip_locked=True)

    actions = query.all()

    # Transition to claimed
    for action in actions:
        action.status = 'claimed'
        action.claimed_by = server_identifier
        action.claimed_at = datetime.utcnow()

        # Create execution log entry
        from .models import ActionExecutionLog
        log = ActionExecutionLog(
            action_id=action.id,
            status='claimed',
            server_identifier=server_identifier,
            started_at=datetime.utcnow()
        )
        db.add(log)

    db.commit()

    if actions:
        logger.info(f"Claimed {len(actions)} pending actions for server '{server_identifier}'")

    return actions


def acknowledge_action(
    db: Session,
    action_id: int,
    customer_id: int,
    status: str,
    server_identifier: Optional[str] = None,
    execution_time_ms: Optional[int] = None,
    error_message: Optional[str] = None,
    error_code: Optional[str] = None,
    execution_context: Optional[Dict[str, Any]] = None
) -> "PendingAction":
    """
    Acknowledge action execution (success or failure).

    Updates action status and creates execution log entry.
    Handles auto-retry logic for retryable errors.

    Args:
        db: Database session
        action_id: Action ID
        customer_id: Customer ID (for authorization)
        status: 'completed' or 'failed'
        server_identifier: Server that executed the action
        execution_time_ms: Execution duration
        error_message: Error description (if failed)
        error_code: Error code (if failed)
        execution_context: Execution metadata

    Returns:
        PendingAction: Updated action

    Raises:
        ValueError: If action not found or unauthorized
    """
    from .models import PendingAction, ActionExecutionLog

    action = db.query(PendingAction).filter(
        PendingAction.id == action_id,
        PendingAction.customer_id == customer_id
    ).first()

    if not action:
        raise ValueError(f"Action {action_id} not found or unauthorized")

    # Update action timestamps
    action.acknowledged_at = datetime.utcnow()
    action.executed_at = datetime.utcnow()

    if status == 'failed':
        action.last_error = error_message

        # Auto-retry if error is retryable (uses exponential backoff)
        retryable_codes = ['API_TIMEOUT', 'EXECUTION_ERROR', 'NETWORK_ERROR', 'PLAYER_OFFLINE']

        if error_code in retryable_codes and action.retry_count < action.max_retries:
            # Use exponential backoff retry logic
            action.retry_count += 1
            delay_seconds = calculate_retry_delay(action.retry_count)
            action.next_retry_at = datetime.utcnow() + timedelta(seconds=delay_seconds)
            action.status = 'pending'
            action.claimed_by = None
            action.claimed_at = None
            logger.warning(
                f"Action {action_id} failed, will retry in {delay_seconds}s "
                f"(attempt {action.retry_count}/{action.max_retries}): {error_message}"
            )
        else:
            # Non-retryable error or max retries exceeded
            action.status = 'failed'
            logger.error(f"Action {action_id} failed permanently: {error_message}")
    else:
        # Success
        action.status = status

    # Create execution log
    log = ActionExecutionLog(
        action_id=action_id,
        status=status,
        server_identifier=server_identifier or action.claimed_by,
        started_at=action.claimed_at or datetime.utcnow(),
        completed_at=datetime.utcnow(),
        duration_ms=execution_time_ms,
        success=(status == 'completed'),
        error_message=error_message,
        error_code=error_code,
        execution_context=execution_context
    )

    db.add(log)
    db.commit()
    db.refresh(action)

    if status == 'completed':
        logger.info(f"Action {action_id} completed successfully by {server_identifier}")

    return action


def update_action_status(
    db: Session,
    action_id: int,
    customer_id: int,
    status: str,
    server_identifier: Optional[str] = None
) -> "PendingAction":
    """
    Update action status during execution (e.g., 'executing').

    Args:
        db: Database session
        action_id: Action ID
        customer_id: Customer ID
        status: New status ('executing', etc.)
        server_identifier: Server executing the action

    Returns:
        PendingAction: Updated action
    """
    from .models import PendingAction

    action = db.query(PendingAction).filter(
        PendingAction.id == action_id,
        PendingAction.customer_id == customer_id
    ).first()

    if not action:
        raise ValueError(f"Action {action_id} not found")

    action.status = status
    action.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(action)

    return action


def calculate_retry_delay(retry_count: int) -> int:
    """
    Calculate exponential backoff delay in seconds with jitter.

    Uses 2^retry_count with a maximum of 300 seconds (5 minutes).
    Adds ±20% jitter to prevent thundering herd problem.

    Args:
        retry_count: Number of previous retries (0-indexed)

    Returns:
        int: Delay in seconds before next retry

    Examples:
        retry_count=0 -> ~2 seconds (±20%)
        retry_count=1 -> ~4 seconds (±20%)
        retry_count=2 -> ~8 seconds (±20%)
        retry_count=3 -> ~16 seconds (±20%)
    """
    # Exponential backoff: 2^retry_count, capped at 300 seconds
    base_delay = min(2 ** retry_count, 300)

    # Add ±20% jitter to prevent thundering herd
    jitter = base_delay * 0.2 * (random.random() * 2 - 1)  # Random value between -20% and +20%

    final_delay = int(base_delay + jitter)

    # Ensure minimum delay of 1 second
    return max(final_delay, 1)


def should_retry_action(action: "PendingAction") -> bool:
    """
    Check if an action should be retried based on retry count and delay.

    Args:
        action: PendingAction object

    Returns:
        bool: True if action should be retried, False otherwise
    """
    from .models import PendingAction

    # Check if we've exceeded max retries
    if action.retry_count >= action.max_retries:
        return False

    # Check if we need to wait before retry (exponential backoff)
    if action.next_retry_at and datetime.utcnow() < action.next_retry_at:
        return False

    return True


def mark_action_failed_with_retry(
    db: Session,
    action_id: int,
    error_message: str,
    error_code: Optional[str] = None
) -> "PendingAction":
    """
    Mark action as failed and schedule retry with exponential backoff.

    If retry limit is not reached, calculates next retry time using exponential backoff.
    Otherwise, marks action as permanently failed.

    Args:
        db: Database session
        action_id: Action ID
        error_message: Error description
        error_code: Optional error code for categorization

    Returns:
        PendingAction: Updated action object

    Raises:
        ValueError: If action not found
    """
    from .models import PendingAction

    action = db.query(PendingAction).filter(PendingAction.id == action_id).first()

    if not action:
        raise ValueError(f"Action {action_id} not found")

    # Update error information
    action.last_error = error_message
    action.retry_count += 1

    # Determine if we should retry
    if action.retry_count < action.max_retries:
        # Calculate exponential backoff delay
        delay_seconds = calculate_retry_delay(action.retry_count)
        action.next_retry_at = datetime.utcnow() + timedelta(seconds=delay_seconds)
        action.status = 'pending'

        # Clear claim information for retry
        action.claimed_by = None
        action.claimed_at = None

        logger.info(
            f"Action {action_id} will retry in {delay_seconds}s "
            f"(attempt {action.retry_count}/{action.max_retries}): {error_message}"
        )
    else:
        # Max retries exceeded - mark as permanently failed
        action.status = 'failed'
        logger.warning(
            f"Action {action_id} failed permanently after {action.retry_count} attempts: {error_message}"
        )

    db.commit()
    db.refresh(action)

    return action


# ============================================================================
# MANUAL REVIEW OPERATIONS
# ============================================================================

def create_manual_review(
    db: Session,
    customer_id: int,
    log_id: int,
    assigned_to: Optional[str] = None
) -> ManualReview:
    """Create a manual review request."""
    review = ManualReview(
        customer_id=customer_id,
        log_id=log_id,
        assigned_to=assigned_to,
        status=ReviewStatus.pending
    )

    db.add(review)
    db.commit()
    db.refresh(review)

    return review


def get_pending_reviews(
    db: Session,
    customer_id: int,
    limit: int = 50
) -> List[ManualReview]:
    """Get pending manual reviews for a customer."""
    return db.query(ManualReview).filter(
        and_(
            ManualReview.customer_id == customer_id,
            ManualReview.status == ReviewStatus.pending
        )
    ).limit(limit).all()


def complete_manual_review(
    db: Session,
    review_id: int,
    reviewed_by: str,
    comments: Optional[str] = None,
    custom_action: Optional[str] = None
) -> Optional[ManualReview]:
    """Complete a manual review."""
    review = db.query(ManualReview).filter(ManualReview.id == review_id).first()
    if not review:
        return None

    review.status = ReviewStatus.completed
    review.reviewed_at = datetime.utcnow()
    review.review_comments = comments
    review.custom_action = custom_action

    # Update the related moderation log
    if review.log:
        review.log.manual_review_status = 'completed'
        review.log.manual_reviewed_by = reviewed_by
        review.log.manual_reviewed_at = datetime.utcnow()
        if custom_action:
            review.log.final_action = custom_action

    db.commit()
    db.refresh(review)

    return review


# ============================================================================
# AUDIT LOG OPERATIONS
# ============================================================================

def create_audit_log(
    db: Session,
    action: str,
    category: str,
    actor_type: str,
    actor_id: Optional[int] = None,
    actor_email: Optional[str] = None,
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    target_name: Optional[str] = None,
    description: Optional[str] = None,
    server_id: Optional[int] = None,
    customer_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    old_value: Optional[Dict[str, Any]] = None,
    new_value: Optional[Dict[str, Any]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    success: bool = True,
    error_message: Optional[str] = None
) -> "AuditLog":
    """
    Create a new audit log entry.

    Args:
        db: Database session
        action: Action type (e.g., "player_banned", "config_updated")
        category: Category (e.g., "moderation", "authentication", "config")
        actor_type: Type of actor (e.g., "user", "system", "api_key", "plugin")
        actor_id: Optional user ID of actor
        actor_email: Optional email of actor
        target_type: Type of target (e.g., "player", "server", "config")
        target_id: ID of target
        target_name: Name of target (for display)
        description: Human-readable description
        server_id: Optional server FK
        customer_id: Customer identifier
        ip_address: Client IP address
        user_agent: Client user agent
        old_value: Previous value (for change tracking)
        new_value: New value (for change tracking)
        metadata: Additional metadata
        success: Whether action succeeded
        error_message: Error message if failed

    Returns:
        Created AuditLog object
    """
    from .models import AuditLog

    audit_log = AuditLog(
        action=action,
        category=category,
        actor_type=actor_type,
        actor_id=actor_id,
        actor_email=actor_email,
        target_type=target_type,
        target_id=target_id,
        target_name=target_name,
        description=description,
        server_id=server_id,
        customer_id=customer_id,
        ip_address=ip_address,
        user_agent=user_agent,
        old_value=old_value,
        new_value=new_value,
        metadata_json=metadata,
        success=success,
        error_message=error_message
    )

    db.add(audit_log)
    db.commit()
    db.refresh(audit_log)

    logger.debug(f"Created audit log: action={action}, actor={actor_email}, target={target_type}:{target_id}")

    return audit_log


def get_audit_logs(
    db: Session,
    customer_id: Optional[str] = None,
    actor_id: Optional[int] = None,
    category: Optional[str] = None,
    action: Optional[str] = None,
    target_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    success: Optional[bool] = None,
    limit: int = 100,
    offset: int = 0
) -> List["AuditLog"]:
    """
    Query audit logs with filters.

    Args:
        db: Database session
        customer_id: Filter by customer ID
        actor_id: Filter by actor user ID
        category: Filter by category
        action: Filter by action type
        target_type: Filter by target type
        start_date: Filter from date
        end_date: Filter to date
        success: Filter by success status
        limit: Maximum results
        offset: Offset for pagination

    Returns:
        List of AuditLog objects
    """
    from .models import AuditLog

    query = db.query(AuditLog)

    if customer_id:
        query = query.filter(AuditLog.customer_id == customer_id)

    if actor_id:
        query = query.filter(AuditLog.actor_id == actor_id)

    if category:
        query = query.filter(AuditLog.category == category)

    if action:
        query = query.filter(AuditLog.action == action)

    if target_type:
        query = query.filter(AuditLog.target_type == target_type)

    if start_date:
        query = query.filter(AuditLog.timestamp >= start_date)

    if end_date:
        query = query.filter(AuditLog.timestamp <= end_date)

    if success is not None:
        query = query.filter(AuditLog.success == success)

    return query.order_by(desc(AuditLog.timestamp)).offset(offset).limit(limit).all()


def get_audit_log_by_id(db: Session, log_id: int) -> Optional["AuditLog"]:
    """
    Get a single audit log by ID.

    Args:
        db: Database session
        log_id: Audit log ID

    Returns:
        AuditLog object or None
    """
    from .models import AuditLog

    return db.query(AuditLog).filter(AuditLog.id == log_id).first()


def get_audit_summary(
    db: Session,
    customer_id: str,
    days: int = 7
) -> Dict[str, Any]:
    """
    Get audit log summary statistics.

    Args:
        db: Database session
        customer_id: Customer ID to summarize
        days: Number of days to include

    Returns:
        Summary statistics dictionary
    """
    from .models import AuditLog

    start_date = datetime.utcnow() - timedelta(days=days)

    base_query = db.query(AuditLog).filter(
        AuditLog.customer_id == customer_id,
        AuditLog.timestamp >= start_date
    )

    total = base_query.count()

    category_counts = db.query(
        AuditLog.category,
        func.count(AuditLog.id)
    ).filter(
        AuditLog.customer_id == customer_id,
        AuditLog.timestamp >= start_date
    ).group_by(AuditLog.category).all()

    action_counts = db.query(
        AuditLog.action,
        func.count(AuditLog.id)
    ).filter(
        AuditLog.customer_id == customer_id,
        AuditLog.timestamp >= start_date
    ).group_by(AuditLog.action).order_by(desc(func.count(AuditLog.id))).limit(10).all()

    return {
        "total_events": total,
        "events_by_category": {cat: cnt for cat, cnt in category_counts if cat},
        "events_by_action": {act: cnt for act, cnt in action_counts if act},
        "period_days": days
    }


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    # Utilities
    "generate_api_key",
    "hash_api_key",
    "verify_api_key",
    "get_key_prefix",

    # Customer operations
    "create_customer",
    "get_customer_by_id",
    "get_customer_by_email",
    "get_customer_by_api_key",
    "update_customer_tier",

    # API key operations
    "create_api_key",
    "get_api_keys_for_customer",
    "deactivate_api_key",

    # Config operations
    "get_customer_config",
    "update_customer_config",

    # Usage tracking
    "get_or_create_usage_tracking",
    "increment_usage",

    # Moderation logs
    "create_moderation_log",
    "get_moderation_logs",

    # Player history
    "get_player_history",
    "update_player_history",

    # Admin users
    "create_admin_user",
    "verify_admin_credentials",

    # Manual reviews
    "create_manual_review",
    "get_pending_reviews",
    "complete_manual_review",

    # Action retry logic (exponential backoff)
    "calculate_retry_delay",
    "should_retry_action",
    "mark_action_failed_with_retry",

    # Audit log operations
    "create_audit_log",
    "get_audit_logs",
    "get_audit_log_by_id",
    "get_audit_summary",
]
