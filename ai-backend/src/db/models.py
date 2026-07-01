"""
SQLAlchemy ORM Models for AI Game Moderator
Version: 1.0.0
Created: 2025-10-24

This module defines all database models using SQLAlchemy ORM.
Models correspond to tables defined in create_schema.sql
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from decimal import Decimal

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, TIMESTAMP, Date,
    Numeric, ForeignKey, CheckConstraint, Index, BigInteger,
    Enum as SQLEnum
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
import enum

# Create declarative base
Base = declarative_base()

# ============================================================================
# ENUMS
# ============================================================================

class CustomerStatus(str, enum.Enum):
    """Customer account status"""
    active = "active"
    suspended = "suspended"
    canceled = "canceled"
    trial = "trial"


class CustomerTier(str, enum.Enum):
    """Customer subscription tier"""
    starter = "starter"
    growth = "growth"
    business = "business"
    enterprise = "enterprise"


class AutomationLevel(str, enum.Enum):
    """Moderation automation level"""
    monitor_only = "monitor_only"
    auto_warn = "auto_warn"
    auto_mute = "auto_mute"
    auto_kick = "auto_kick"
    auto_ban = "auto_ban"


class ModerationAction(str, enum.Enum):
    """Moderation action types"""
    none = "none"
    warn = "warn"
    mute = "mute"
    kick = "kick"
    ban = "ban"


class ReviewStatus(str, enum.Enum):
    """Manual review status"""
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    dismissed = "dismissed"


class AdminRole(str, enum.Enum):
    """Admin user role"""
    owner = "owner"
    admin = "admin"
    moderator = "moderator"
    viewer = "viewer"


class SubscriptionStatus(str, enum.Enum):
    """Subscription status for SaaS users"""
    trial = "trial"
    active = "active"
    suspended = "suspended"
    canceled = "canceled"


class SubscriptionTier(str, enum.Enum):
    """Subscription tier for SaaS pricing"""
    starter = "starter"
    growth = "growth"
    pro = "pro"


class GameType(str, enum.Enum):
    """Game platform type for multi-game support"""
    minecraft = "minecraft"
    rust = "rust"
    gmod = "gmod"
    fivem = "fivem"
    discord = "discord"
    zomboid = "zomboid"


class ServerStatus(str, enum.Enum):
    """Server status for monitoring"""
    online = "online"
    offline = "offline"
    unknown = "unknown"


# ============================================================================
# MODELS
# ============================================================================

class User(Base):
    """
    SaaS user accounts for authentication and subscription management

    Represents individual users who sign up for Wardian. Each user
    has their own authentication credentials and subscription.
    """
    __tablename__ = "users"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Authentication
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)

    # Email Verification
    verified = Column(Boolean, nullable=False, default=False)
    verification_token = Column(String(255), nullable=True, index=True)
    verification_token_expires = Column(TIMESTAMP, nullable=True)

    # Password Reset
    reset_token = Column(String(255), nullable=True, index=True)
    reset_token_expires = Column(TIMESTAMP, nullable=True)

    # Abuse Detection
    registration_ip = Column(String(45), nullable=True, index=True)  # IP used during registration
    registration_user_agent = Column(Text, nullable=True)  # User agent during registration
    abuse_score = Column(Integer, nullable=False, default=0, index=True)  # 0-100, higher = more suspicious
    abuse_flags = Column(JSONB, nullable=True)  # List of abuse indicators: ["disposable_email", "vpn_detected"]

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    subscription = relationship("Subscription", back_populates="user", uselist=False, cascade="all, delete-orphan")
    api_keys = relationship("ApiKey", back_populates="user", cascade="all, delete-orphan")
    usage_tracking = relationship("UserUsageTracking", back_populates="user", cascade="all, delete-orphan")
    servers = relationship("Server", back_populates="user", cascade="all, delete-orphan")
    pending_actions = relationship("PendingAction", back_populates="user", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    blacklisted_tokens = relationship("TokenBlacklist", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', verified={self.verified})>"


class Subscription(Base):
    """
    User subscription and payment information

    Manages subscription tiers, Stripe integration, and billing periods.
    One subscription per user.
    """
    __tablename__ = "subscriptions"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    # Stripe Integration
    stripe_customer_id = Column(String(255), nullable=True, index=True)
    stripe_subscription_id = Column(String(255), nullable=True, index=True)

    # Subscription Details
    tier = Column(SQLEnum(SubscriptionTier, name='subscription_tier', native_enum=True, create_constraint=False), nullable=False)
    status = Column(SQLEnum(SubscriptionStatus, name='subscription_status', native_enum=True, create_constraint=False), nullable=False, default=SubscriptionStatus.trial, index=True)

    # Billing Period
    current_period_start = Column(TIMESTAMP, nullable=True)
    current_period_end = Column(TIMESTAMP, nullable=True)
    cancel_at_period_end = Column(Boolean, nullable=False, default=False)

    # Server Tracking & Billing
    server_count = Column(Integer, nullable=False, default=1)
    extra_servers_charge = Column(Numeric(10, 2), nullable=False, default=0.00)
    overage_messages = Column(Integer, nullable=False, default=0)
    overage_charge = Column(Numeric(10, 2), nullable=False, default=0.00)

    # Payment Dunning (Retry Logic)
    payment_retry_count = Column(Integer, nullable=False, default=0)  # Number of failed payment attempts
    payment_failed_at = Column(TIMESTAMP(timezone=True), nullable=True)  # When first payment failure occurred
    grace_period_ends = Column(TIMESTAMP(timezone=True), nullable=True, index=True)  # When service will be suspended
    last_dunning_email_sent = Column(TIMESTAMP(timezone=True), nullable=True)  # Last dunning email timestamp

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="subscription")
    usage_tracking = relationship("UserUsageTracking", back_populates="subscription", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Subscription(id={self.id}, user_id={self.user_id}, tier={self.tier.value}, status={self.status.value})>"


class UserUsageTracking(Base):
    """
    Message quota tracking per billing period for subscription limits
    """
    __tablename__ = "user_usage_tracking"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False, index=True)

    # Billing Period
    period_start = Column(TIMESTAMP, nullable=False)
    period_end = Column(TIMESTAMP, nullable=False)

    # Usage
    messages_processed = Column(Integer, nullable=False, default=0)

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="usage_tracking")
    subscription = relationship("Subscription", back_populates="usage_tracking")

    # Indexes
    __table_args__ = (
        Index('idx_usage_tracking_user_period', 'user_id', 'period_start', 'period_end'),
        CheckConstraint('messages_processed >= 0', name='chk_messages_processed_non_negative'),
    )

    def __repr__(self):
        return f"<UserUsageTracking(user_id={self.user_id}, period={self.period_start} to {self.period_end}, messages={self.messages_processed})>"


class RefreshToken(Base):
    """
    Refresh tokens for JWT authentication

    Enables long-lived authentication while keeping access tokens short-lived.
    Allows token revocation (logout) by marking tokens as revoked.
    """
    __tablename__ = "refresh_tokens"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Token
    token_hash = Column(String(255), nullable=False, unique=True, index=True)  # bcrypt hash of token

    # Expiration
    expires_at = Column(TIMESTAMP(timezone=True), nullable=False, index=True)

    # Tracking
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    last_used_at = Column(TIMESTAMP(timezone=True), nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    user_agent = Column(String(500), nullable=True)

    # Revocation
    is_revoked = Column(Boolean, nullable=False, default=False, index=True)
    revoked_at = Column(TIMESTAMP(timezone=True), nullable=True)
    revocation_reason = Column(String(255), nullable=True)

    # Relationships
    user = relationship("User", back_populates="refresh_tokens")

    def __repr__(self):
        return f"<RefreshToken(id={self.id}, user_id={self.user_id}, expires_at={self.expires_at}, is_revoked={self.is_revoked})>"


class TokenBlacklist(Base):
    """
    Blacklisted JWT tokens (for immediate invalidation)

    When a user logs out or a token is compromised, add the token's JTI
    to this table to immediately invalidate it before natural expiration.
    """
    __tablename__ = "token_blacklist"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # JWT Identifier
    jti = Column(String(36), nullable=False, unique=True, index=True)  # UUID v4

    # Token Info
    token_type = Column(String(20), nullable=False)  # 'access' or 'refresh'
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    # Blacklist Info
    blacklisted_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    expires_at = Column(TIMESTAMP(timezone=True), nullable=False, index=True)  # When token naturally expires
    reason = Column(String(255), nullable=True)

    # Relationships
    user = relationship("User", back_populates="blacklisted_tokens")

    def __repr__(self):
        return f"<TokenBlacklist(jti={self.jti}, token_type={self.token_type}, blacklisted_at={self.blacklisted_at})>"


class Customer(Base):
    """
    Customer accounts (server owners/organizations)

    Represents a customer account that can have multiple API keys,
    configuration settings, and moderation logs.
    """
    __tablename__ = "customers"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Account Info
    email = Column(String(255), unique=True, nullable=False, index=True)
    server_name = Column(String(255), nullable=False)

    # Subscription Info
    tier = Column(SQLEnum(CustomerTier, name='customertier', native_enum=True, create_constraint=False), nullable=False, default=CustomerTier.starter)
    status = Column(SQLEnum(CustomerStatus, name='customerstatus', native_enum=True, create_constraint=False), nullable=False, default=CustomerStatus.trial, index=True)
    automation_level = Column(SQLEnum(AutomationLevel, name='automationlevel', native_enum=True, create_constraint=False), nullable=False, default=AutomationLevel.auto_warn)
    monthly_request_limit = Column(Integer, nullable=False, default=10000)

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    api_keys = relationship("ApiKey", back_populates="customer", cascade="all, delete-orphan")
    config = relationship("CustomerConfig", back_populates="customer", uselist=False, cascade="all, delete-orphan")
    usage_tracking = relationship("UsageTracking", back_populates="customer", cascade="all, delete-orphan")
    moderation_logs = relationship("ModerationLog", back_populates="customer", cascade="all, delete-orphan")
    player_history = relationship("PlayerHistory", back_populates="customer", cascade="all, delete-orphan")
    admin_users = relationship("AdminUser", back_populates="customer", cascade="all, delete-orphan")
    manual_reviews = relationship("ManualReview", back_populates="customer", cascade="all, delete-orphan")
    bans = relationship("Ban", back_populates="customer", cascade="all, delete-orphan")
    mutes = relationship("Mute", back_populates="customer", cascade="all, delete-orphan")
    pending_actions = relationship("PendingAction", back_populates="customer", cascade="all, delete-orphan")
    player_notes = relationship("PlayerNote", back_populates="customer", cascade="all, delete-orphan")
    player_tags = relationship("PlayerTag", back_populates="customer", cascade="all, delete-orphan")
    daily_stats = relationship("DailyStats", back_populates="customer", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Customer(id={self.id}, email='{self.email}', tier={self.tier.value}, status={self.status.value})>"


class ApiKey(Base):
    """
    API authentication keys for users

    Stores bcrypt hashed API keys. The plaintext key is only shown
    once at creation time. Each API key belongs to a user account.
    """
    __tablename__ = "api_keys"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=True, index=True)  # Legacy, nullable
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)  # New SaaS system

    # Key Data
    key_hash = Column(String(255), unique=True, nullable=False, index=True)
    key_prefix = Column(String(16), nullable=False)

    # Metadata
    name = Column(String(100))
    description = Column(Text)

    # Server Tracking (for per-server usage monitoring)
    server_id = Column(String(255), nullable=True, index=True)
    server_name = Column(String(255), nullable=True)

    # Status
    is_active = Column(Boolean, nullable=False, default=True)

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    last_used_at = Column(TIMESTAMP)
    expires_at = Column(TIMESTAMP)

    # Relationships
    customer = relationship("Customer", back_populates="api_keys")  # Legacy
    user = relationship("User", back_populates="api_keys")  # New SaaS system

    # Indexes
    __table_args__ = (
        Index('idx_api_keys_active', 'is_active', 'customer_id'),
        Index('idx_api_keys_user', 'user_id', 'is_active'),
    )

    def __repr__(self):
        return f"<ApiKey(id={self.id}, prefix='{self.key_prefix}', active={self.is_active})>"


class CustomerConfig(Base):
    """
    Per-customer moderation configuration and settings

    One-to-one relationship with Customer. Stores automation settings,
    custom rules, and thresholds.
    """
    __tablename__ = "customer_config"

    # Primary Key (also FK)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), primary_key=True)

    # Automation Settings
    automation_level = Column(SQLEnum(AutomationLevel, name='automation_level', create_constraint=True), nullable=False, default=AutomationLevel.auto_warn)

    # Server Rules
    server_rules = Column(Text, nullable=False, default="- No harassment\n- No hate speech\n- Keep chat friendly")

    # Custom Filters (JSONB)
    custom_blocked_words = Column(JSONB, nullable=False, server_default="[]")

    # Notification Settings (JSONB)
    notification_settings = Column(JSONB, nullable=False, server_default='{"notify_admins_on_action": true, "notify_admins_on_review": true, "daily_summary_email": false}')

    # AI Settings
    confidence_threshold = Column(Numeric(3, 2), nullable=False, default=0.70)

    # Pre-filter Configuration (JSONB)
    pre_filter_config = Column(JSONB, nullable=False, server_default='{"enabled": true, "block_urls": true, "block_spam": true, "max_caps_percentage": 70}')

    # Escalation
    escalation_enabled = Column(Boolean, nullable=False, default=True)

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    customer = relationship("Customer", back_populates="config")

    # Constraints
    __table_args__ = (
        CheckConstraint('confidence_threshold >= 0.0 AND confidence_threshold <= 1.0', name='chk_confidence_range'),
    )

    def __repr__(self):
        return f"<CustomerConfig(customer_id={self.customer_id}, automation={self.automation_level.value})>"


class UsageTracking(Base):
    """
    Monthly usage metrics per customer for billing and analytics
    """
    __tablename__ = "usage_tracking"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)

    # Period (YYYY-MM format)
    period = Column(String(7), nullable=False)

    # Usage Metrics
    messages_analyzed = Column(Integer, nullable=False, default=0)
    messages_filtered_pre_llm = Column(Integer, nullable=False, default=0)
    llm_calls = Column(Integer, nullable=False, default=0)
    total_cost_usd = Column(Numeric(10, 4), nullable=False, default=0.0000)

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    customer = relationship("Customer", back_populates="usage_tracking")

    # Constraints and Indexes
    __table_args__ = (
        CheckConstraint('messages_analyzed >= 0', name='chk_messages_analyzed_non_negative'),
        CheckConstraint('llm_calls >= 0', name='chk_llm_calls_non_negative'),
        CheckConstraint('total_cost_usd >= 0', name='chk_cost_non_negative'),
        Index('idx_usage_customer_period', 'customer_id', 'period'),
        Index('idx_usage_period', 'period'),
        # Unique constraint on customer_id + period
        {'sqlite_autoincrement': True},
    )

    def __repr__(self):
        return f"<UsageTracking(customer_id={self.customer_id}, period='{self.period}', messages={self.messages_analyzed})>"


class ModerationLog(Base):
    """
    All moderation events - high volume table

    Stores detailed information about each message analyzed,
    AI decisions, and actions taken.
    """
    __tablename__ = "moderation_logs"

    # Primary Key
    id = Column(BigInteger, primary_key=True, autoincrement=True)

    # Foreign Keys
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    server_fk_id = Column(Integer, ForeignKey("servers.id", ondelete="SET NULL"), nullable=True, index=True, comment="FK to servers table (new multi-server system)")

    # Player Info
    player_uuid = Column(String(36), nullable=False)
    player_name = Column(String(16))

    # Message
    message = Column(Text, nullable=False)

    # AI Analysis
    ai_category = Column(String(50))
    ai_severity = Column(Integer)
    ai_confidence = Column(Numeric(3, 2))
    ai_reasoning = Column(Text)

    # Actions
    recommended_action = Column(String(20))
    final_action = Column(String(20))

    # Performance Metrics
    filtered_pre_llm = Column(Boolean, nullable=False, default=False)
    llm_cost_usd = Column(Numeric(6, 4))
    processing_time_ms = Column(Integer)

    # Context (JSONB)
    player_context = Column(JSONB)

    # Manual Review
    manual_review_required = Column(Boolean, nullable=False, default=False)
    manual_review_status = Column(String(20))
    manual_reviewed_by = Column(String(255))
    manual_reviewed_at = Column(TIMESTAMP)

    # Metadata
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())

    # Relationships
    customer = relationship("Customer", back_populates="moderation_logs")
    manual_review = relationship("ManualReview", back_populates="log", uselist=False)
    server = relationship("Server", back_populates="moderation_logs", foreign_keys=[server_fk_id])

    # Constraints and Indexes
    __table_args__ = (
        CheckConstraint('ai_severity IS NULL OR (ai_severity >= 1 AND ai_severity <= 10)', name='chk_severity_range'),
        CheckConstraint('ai_confidence IS NULL OR (ai_confidence >= 0.0 AND ai_confidence <= 1.0)', name='chk_confidence_range'),
        Index('idx_logs_customer_timestamp', 'customer_id', 'created_at'),
        Index('idx_logs_player', 'player_uuid', 'customer_id'),
        Index('idx_logs_action', 'final_action', 'customer_id'),
        Index('idx_logs_timestamp', 'created_at'),
    )

    def __repr__(self):
        return f"<ModerationLog(id={self.id}, player='{self.player_name}', category={self.ai_category}, action={self.final_action})>"


class ModerationLogArchive(Base):
    """
    Archive table for moderation logs older than retention period (90 days).

    Same structure as ModerationLog but optimized for cold storage.
    Used to keep the main moderation_logs table small and performant.
    """
    __tablename__ = "moderation_logs_archive"

    # Primary Key
    id = Column(BigInteger, primary_key=True, autoincrement=True)

    # Foreign Keys (no relationships in archive - reduce complexity)
    customer_id = Column(Integer, nullable=False)
    server_fk_id = Column(Integer, nullable=True)

    # Player Info
    player_uuid = Column(String(36), nullable=False)
    player_name = Column(String(16))

    # Message
    message = Column(Text, nullable=False)

    # AI Analysis
    ai_category = Column(String(50))
    ai_severity = Column(Integer)
    ai_confidence = Column(Numeric(3, 2))
    ai_reasoning = Column(Text)

    # Actions
    recommended_action = Column(String(20))
    final_action = Column(String(20))

    # Performance Metrics
    filtered_pre_llm = Column(Boolean, nullable=False, default=False)
    llm_cost_usd = Column(Numeric(6, 4))
    processing_time_ms = Column(Integer)

    # Context (JSONB)
    player_context = Column(JSONB)

    # Manual Review
    manual_review_required = Column(Boolean, nullable=False, default=False)
    manual_review_status = Column(String(20))
    manual_reviewed_by = Column(String(255))
    manual_reviewed_at = Column(TIMESTAMP)

    # Metadata
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    archived_at = Column(TIMESTAMP, nullable=False, server_default=func.now())

    # Constraints and Indexes
    __table_args__ = (
        CheckConstraint('ai_severity IS NULL OR (ai_severity >= 1 AND ai_severity <= 10)', name='chk_archive_severity_range'),
        CheckConstraint('ai_confidence IS NULL OR (ai_confidence >= 0.0 AND ai_confidence <= 1.0)', name='chk_archive_confidence_range'),
        Index('idx_archive_customer_timestamp', 'customer_id', 'created_at'),
        Index('idx_archive_player', 'player_uuid', 'customer_id'),
        Index('idx_archive_timestamp', 'created_at'),
        Index('idx_archive_archived_at', 'archived_at'),
    )

    def __repr__(self):
        return f"<ModerationLogArchive(id={self.id}, player='{self.player_name}', created_at={self.created_at})>"


class DailyStats(Base):
    """
    Pre-calculated daily statistics for fast dashboard queries.

    Stores aggregated metrics per customer per day to avoid expensive
    real-time aggregation on the moderation_logs table.
    """
    __tablename__ = "daily_stats"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    server_id = Column(Integer, ForeignKey("servers.id", ondelete="CASCADE"), nullable=True)

    # Date
    date = Column(Date, nullable=False)

    # Message Statistics
    total_messages = Column(Integer, nullable=False, default=0)
    total_violations = Column(Integer, nullable=False, default=0)
    violation_rate = Column(Numeric(5, 2))

    # Pre-filter Statistics
    filtered_pre_llm = Column(Integer, nullable=False, default=0)
    sent_to_llm = Column(Integer, nullable=False, default=0)
    prefilter_efficiency = Column(Numeric(5, 2))

    # Action Statistics
    warnings_issued = Column(Integer, nullable=False, default=0)
    mutes_issued = Column(Integer, nullable=False, default=0)
    kicks_issued = Column(Integer, nullable=False, default=0)
    bans_issued = Column(Integer, nullable=False, default=0)

    # Category Breakdown (JSONB)
    category_breakdown = Column(JSONB)

    # Cost & Performance
    total_llm_cost_usd = Column(Numeric(10, 4))
    avg_processing_time_ms = Column(Integer)

    # Player Statistics
    unique_players = Column(Integer, nullable=False, default=0)
    flagged_players = Column(Integer, nullable=False, default=0)

    # Manual Review Statistics
    manual_reviews_required = Column(Integer, nullable=False, default=0)
    manual_reviews_completed = Column(Integer, nullable=False, default=0)

    # Metadata
    calculated_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    customer = relationship("Customer", back_populates="daily_stats")
    server = relationship("Server", back_populates="daily_stats")

    # Constraints and Indexes
    __table_args__ = (
        Index('idx_daily_stats_customer_date', 'customer_id', 'date'),
        Index('idx_daily_stats_server_date', 'server_id', 'date'),
        Index('idx_daily_stats_date', 'date'),
        {'sqlite_autoincrement': True},
    )

    def __repr__(self):
        return f"<DailyStats(customer_id={self.customer_id}, date={self.date}, messages={self.total_messages})>"


class PlayerHistory(Base):
    """
    Aggregated player statistics for providing context to AI
    """
    __tablename__ = "player_history"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    server_fk_id = Column(Integer, ForeignKey("servers.id", ondelete="CASCADE"), nullable=True, index=True, comment="FK to servers table (new multi-server system)")

    # Player Identification
    player_uuid = Column(String(36), nullable=False)
    player_name = Column(String(16))

    # Aggregate Statistics
    total_messages = Column(Integer, nullable=False, default=0)
    total_violations = Column(Integer, nullable=False, default=0)

    # Action Counts
    warnings_count = Column(Integer, nullable=False, default=0)
    mutes_count = Column(Integer, nullable=False, default=0)
    kicks_count = Column(Integer, nullable=False, default=0)
    bans_count = Column(Integer, nullable=False, default=0)

    # Timestamps
    first_seen = Column(TIMESTAMP, nullable=False, server_default=func.now())
    last_seen = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    customer = relationship("Customer", back_populates="player_history")
    server = relationship("Server", back_populates="player_history", foreign_keys=[server_fk_id])

    # Constraints and Indexes
    __table_args__ = (
        CheckConstraint('total_messages >= 0', name='chk_total_messages_non_negative'),
        CheckConstraint('total_violations >= 0', name='chk_total_violations_non_negative'),
        Index('idx_player_history_lookup', 'customer_id', 'player_uuid', unique=True),
        Index('idx_player_history_name', 'customer_id', 'player_name'),
    )

    def __repr__(self):
        return f"<PlayerHistory(uuid='{self.player_uuid}', name='{self.player_name}', violations={self.total_violations})>"


class AdminUser(Base):
    """
    Dashboard users with access to customer account
    """
    __tablename__ = "admin_users"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)

    # Credentials
    email = Column(String(255), nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)

    # Profile
    name = Column(String(100))

    # Authorization
    role = Column(SQLEnum(AdminRole, name='admin_role', create_constraint=True), nullable=False, default=AdminRole.admin)

    # Status
    is_active = Column(Boolean, nullable=False, default=True)

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    last_login_at = Column(TIMESTAMP)

    # Relationships
    customer = relationship("Customer", back_populates="admin_users")

    # Constraints
    __table_args__ = (
        Index('idx_admin_users_customer_email', 'customer_id', 'email', unique=True),
    )

    def __repr__(self):
        return f"<AdminUser(id={self.id}, email='{self.email}', role={self.role.value})>"


class ManualReview(Base):
    """
    Queue for moderation decisions requiring human review
    """
    __tablename__ = "manual_reviews"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    log_id = Column(BigInteger, ForeignKey("moderation_logs.id", ondelete="CASCADE"), nullable=False, index=True)
    server_fk_id = Column(Integer, ForeignKey("servers.id", ondelete="SET NULL"), nullable=True, index=True, comment="FK to servers table (new multi-server system)")

    # Review Status
    status = Column(SQLEnum(ReviewStatus, name='review_status', create_constraint=True), nullable=False, default=ReviewStatus.pending)

    # Assignment
    assigned_to = Column(String(255))

    # Review Data
    review_comments = Column(Text)
    custom_action = Column(String(20))

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    reviewed_at = Column(TIMESTAMP)

    # Relationships
    customer = relationship("Customer", back_populates="manual_reviews")
    log = relationship("ModerationLog", back_populates="manual_review")
    server = relationship("Server", back_populates="manual_reviews", foreign_keys=[server_fk_id])

    # Indexes
    __table_args__ = (
        Index('idx_manual_reviews_status', 'status', 'customer_id'),
    )

    def __repr__(self):
        return f"<ManualReview(id={self.id}, log_id={self.log_id}, status={self.status.value})>"


class RagEmbedding(Base):
    """
    Vector embeddings for RAG (Retrieval Augmented Generation) knowledge base
    """
    __tablename__ = "rag_embeddings"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Content Identification
    content_type = Column(String(50), nullable=False)
    content_id = Column(String(100))

    # Content
    content_text = Column(Text, nullable=False)

    # Vector Embedding (1536 dimensions for text-embedding-3-small)
    embedding = Column(Vector(1536))

    # Metadata (renamed to avoid SQLAlchemy reserved word)
    metadata_json = Column("metadata", JSONB)

    # Status
    is_active = Column(Boolean, nullable=False, default=True)

    # Timestamps
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP, nullable=False, server_default=func.now(), onupdate=func.now())

    # Indexes
    __table_args__ = (
        Index('idx_rag_content_type', 'content_type', 'is_active'),
    )

    def __repr__(self):
        return f"<RagEmbedding(id={self.id}, type='{self.content_type}', active={self.is_active})>"


class Ban(Base):
    """
    Player bans with reasons, durations, and expiry tracking
    Supports player bans, IP bans, and multi-server bans
    """
    __tablename__ = "bans"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Player Identification
    player_uuid = Column(String(36), nullable=False)
    player_name = Column(String(16), nullable=True)

    # Customer Association
    customer_id = Column(Integer, ForeignKey('customers.id', ondelete='CASCADE'), nullable=False)

    # Server Scope (NULL = all servers)
    server_id = Column(String(255), nullable=True, comment='NULL = all servers')

    # Ban Details
    reason = Column(Text, nullable=False)
    duration = Column(String(20), nullable=True, comment='1h, 1d, 7d, 30d, permanent')
    expires_at = Column(TIMESTAMP(timezone=True), nullable=True, comment='NULL = permanent')

    # Ban Tracking
    banned_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    banned_by = Column(String(255), nullable=False, comment='Email of admin or "system"')
    unbanned_at = Column(TIMESTAMP(timezone=True), nullable=True)
    unbanned_by = Column(String(255), nullable=True)
    is_active = Column(Boolean, nullable=False, server_default='true')

    # Ban Type
    ban_type = Column(String(20), nullable=False, server_default='player', comment='player, ip, both')
    ip_address = Column(String(45), nullable=True, comment='For IP bans')

    # Constraints
    __table_args__ = (
        CheckConstraint("ban_type IN ('player', 'ip', 'both')", name='chk_ban_type'),
        CheckConstraint("duration IN ('1h', '6h', '1d', '7d', '30d', 'permanent') OR duration IS NULL", name='chk_duration'),
        Index('idx_bans_player_lookup', 'player_uuid', 'customer_id', 'is_active'),
        Index('idx_bans_customer_active', 'customer_id', 'is_active'),
    )

    # Relationships
    customer = relationship("Customer", back_populates="bans")

    def __repr__(self):
        status = "active" if self.is_active else "inactive"
        return f"<Ban(id={self.id}, player='{self.player_name}', type='{self.ban_type}', status='{status}')>"


class Mute(Base):
    """
    Player mutes with expiration tracking and audit trail

    Supports temporary and permanent mutes with complete history.
    Soft delete preserves audit trail.
    """
    __tablename__ = "mutes"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Player Identification
    player_uuid = Column(String(255), nullable=False, index=True)
    player_name = Column(String(255), nullable=False)

    # Customer Association
    customer_id = Column(Integer, ForeignKey('customers.id', ondelete='CASCADE'), nullable=False, index=True)

    # Server Scope (NULL = global mute across all servers)
    server_id = Column(String(255), nullable=True, comment='NULL = all servers')

    # Mute Details
    reason = Column(Text, nullable=False)
    issued_by = Column(String(255), nullable=False, server_default='system', comment='Admin email or "system"')
    issued_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Expiration (NULL = permanent)
    expires_at = Column(TIMESTAMP(timezone=True), nullable=True, comment='NULL = permanent mute')

    # Unmute Tracking
    is_active = Column(Boolean, nullable=False, server_default='true')
    unmuted_at = Column(TIMESTAMP(timezone=True), nullable=True)
    unmuted_by = Column(String(255), nullable=True, comment='Admin who unmuted or "system"')

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    customer = relationship("Customer", back_populates="mutes")

    def is_expired(self) -> bool:
        """Check if mute has expired (query-time validation)."""
        if not self.is_active:
            return True
        if self.expires_at is None:
            return False  # Permanent mute
        return datetime.utcnow() > self.expires_at

    def __repr__(self):
        status = "active" if self.is_active and not self.is_expired() else "expired/inactive"
        duration = "permanent" if self.expires_at is None else f"until {self.expires_at}"
        return f"<Mute(id={self.id}, player='{self.player_name}', {duration}, status='{status}')>"


class PendingAction(Base):
    """
    Pending moderation actions waiting for plugin execution

    Actions created by dashboard reviews or direct admin actions.
    Plugins poll this table to execute actions in-game.
    Supports ban, unban, kick, mute, unmute, warn actions.
    """
    __tablename__ = "pending_actions"

    # Primary Key
    id = Column(BigInteger, primary_key=True, autoincrement=True)

    # Ownership & Scope
    customer_id = Column(Integer, ForeignKey('customers.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=True, index=True)
    server_fk_id = Column(Integer, ForeignKey('servers.id', ondelete='CASCADE'), nullable=True, index=True)

    # Action Details
    action_type = Column(String(20), nullable=False)  # ban, unban, kick, mute, unmute, warn
    player_uuid = Column(String(36), nullable=False)
    player_name = Column(String(255))
    reason = Column(Text, nullable=False)
    duration = Column(String(20))  # '1h', '6h', '1d', '7d', '30d', 'permanent'
    expires_at = Column(TIMESTAMP(timezone=True))
    action_params = Column(JSONB, nullable=False, server_default='{}')  # Additional parameters

    # Lifecycle State Machine
    status = Column(String(20), nullable=False, server_default='pending')  # pending, claimed, executing, completed, failed, expired
    claimed_by = Column(String(255))  # Server identifier that claimed this action
    claimed_at = Column(TIMESTAMP(timezone=True))
    executed_at = Column(TIMESTAMP(timezone=True))
    acknowledged_at = Column(TIMESTAMP(timezone=True))

    # Error Handling & Retry Logic
    retry_count = Column(Integer, nullable=False, server_default='0')
    max_retries = Column(Integer, nullable=False, server_default='3')
    next_retry_at = Column(TIMESTAMP(timezone=True))  # For exponential backoff scheduling
    last_error = Column(Text)

    # Metadata
    created_by = Column(String(255), nullable=False)  # Email of admin who created action
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    priority = Column(Integer, nullable=False, server_default='5')  # 1=highest, 10=lowest
    source_type = Column(String(50), nullable=False, server_default='manual_review')  # manual_review, player_ban, etc.
    source_id = Column(BigInteger)  # Reference to source record
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    customer = relationship("Customer", back_populates="pending_actions")
    user = relationship("User", back_populates="pending_actions")
    server = relationship("Server", back_populates="pending_actions")
    execution_logs = relationship("ActionExecutionLog", back_populates="action", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<PendingAction(id={self.id}, type='{self.action_type}', player='{self.player_name}', status='{self.status}')>"


class ActionExecutionLog(Base):
    """
    Audit log of action execution attempts

    Records every attempt to execute a pending action, including successes and failures.
    Provides complete audit trail for troubleshooting and compliance.
    """
    __tablename__ = "action_execution_log"

    # Primary Key
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    action_id = Column(BigInteger, ForeignKey('pending_actions.id', ondelete='CASCADE'), nullable=False)

    # Execution Details
    status = Column(String(20), nullable=False)  # claimed, executing, completed, failed
    server_identifier = Column(String(255))  # Which server executed this

    # Timing
    started_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    completed_at = Column(TIMESTAMP(timezone=True))
    duration_ms = Column(Integer)

    # Results
    success = Column(Boolean)
    error_message = Column(Text)
    error_code = Column(String(50))  # PLAYER_OFFLINE, EXECUTION_ERROR, etc.
    execution_context = Column(JSONB)  # Server state, online players, etc.

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    action = relationship("PendingAction", back_populates="execution_logs")

    def __repr__(self):
        return f"<ActionExecutionLog(id={self.id}, action_id={self.action_id}, status='{self.status}', success={self.success})>"


class PlayerNote(Base):
    """
    Admin notes/annotations on player profiles
    """
    __tablename__ = "player_notes"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Player Identification
    player_uuid = Column(String(36), nullable=False)

    # Customer Association
    customer_id = Column(Integer, ForeignKey('customers.id', ondelete='CASCADE'), nullable=False)

    # Note Details
    created_by = Column(String(255), nullable=False, comment='Email of admin')
    note = Column(Text, nullable=False)

    # Timestamp
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Indexes
    __table_args__ = (
        Index('idx_player_notes_lookup', 'player_uuid', 'customer_id'),
        Index('idx_player_notes_customer', 'customer_id', 'created_at'),
    )

    # Relationships
    customer = relationship("Customer", back_populates="player_notes")

    def __repr__(self):
        preview = self.note[:50] + "..." if len(self.note) > 50 else self.note
        return f"<PlayerNote(id={self.id}, player_uuid='{self.player_uuid}', note='{preview}')>"


class PlayerTag(Base):
    """
    Tags for categorizing players (VIP, Staff, Suspicious, etc.)
    """
    __tablename__ = "player_tags"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Player Identification
    player_uuid = Column(String(36), nullable=False)

    # Customer Association
    customer_id = Column(Integer, ForeignKey('customers.id', ondelete='CASCADE'), nullable=False)

    # Tag Details
    tag = Column(String(50), nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    created_by = Column(String(255), nullable=True, comment='Email of admin')

    # Constraints - unique per player/customer/tag combination
    __table_args__ = (
        Index('idx_player_tags_lookup', 'player_uuid', 'customer_id'),
        Index('idx_player_tags_customer', 'customer_id', 'tag'),
    )

    # Relationships
    customer = relationship("Customer", back_populates="player_tags")

    def __repr__(self):
        return f"<PlayerTag(id={self.id}, player_uuid='{self.player_uuid}', tag='{self.tag}')>"


class Server(Base):
    """
    User's game servers across multiple platforms

    Manages servers for multi-game expansion. Each server belongs to a user
    and represents a game server instance (Minecraft, Rust, GMod, etc.)
    """
    __tablename__ = "servers"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # User Association
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)

    # Server Details
    name = Column(String(255), nullable=False, comment='Display name (e.g., "My PvP Server")')
    game_type = Column(SQLEnum(GameType, name='game_type', native_enum=True, create_constraint=False), nullable=False, index=True)
    server_identifier = Column(String(255), nullable=True, index=True, comment='Optional server ID from plugin/mod')
    ip_address = Column(String(255), nullable=True, comment='Server IP:port for display')

    # Status Tracking
    status = Column(SQLEnum(ServerStatus, name='server_status', native_enum=True, create_constraint=False),
                   nullable=False, server_default='unknown', index=True)
    last_ping = Column(TIMESTAMP(timezone=True), nullable=True, comment='Last time server contacted API')

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="servers")
    config = relationship("ServerConfig", back_populates="server", uselist=False, cascade="all, delete-orphan")
    moderation_logs = relationship("ModerationLog", back_populates="server", cascade="all, delete-orphan")
    player_history = relationship("PlayerHistory", back_populates="server", cascade="all, delete-orphan")
    manual_reviews = relationship("ManualReview", back_populates="server", cascade="all, delete-orphan")
    pending_actions = relationship("PendingAction", back_populates="server", cascade="all, delete-orphan")
    daily_stats = relationship("DailyStats", back_populates="server", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index('idx_servers_user_game', 'user_id', 'game_type'),
        Index('idx_servers_status_ping', 'status', 'last_ping'),
    )

    def __repr__(self):
        return f"<Server(id={self.id}, name='{self.name}', game='{self.game_type.value}', status='{self.status.value}')>"


class ServerConfig(Base):
    """
    Per-server configuration overrides

    Allows customizing moderation settings per server. Inherits from user's
    global config but can override specific settings.
    """
    __tablename__ = "server_config"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key (one-to-one with Server)
    server_id = Column(Integer, ForeignKey('servers.id', ondelete='CASCADE'), nullable=False, unique=True, index=True)

    # Automation Settings (overrides)
    automation_level = Column(String(50), nullable=True, comment='Override automation level')
    confidence_threshold = Column(Numeric(3, 2), nullable=True, comment='Override confidence threshold')

    # Custom Filters
    custom_blocked_words = Column(JSONB, nullable=False, server_default='[]')

    # Notification Settings
    notification_settings = Column(JSONB, nullable=False, server_default='{}')

    # Enabled Actions
    enabled_actions = Column(JSONB, nullable=False,
                            server_default='{"warn": true, "mute": true, "kick": true, "ban": true}')

    # Server Rules
    server_rules = Column(Text, nullable=True, comment='Custom rules for this server')

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    server = relationship("Server", back_populates="config")

    # Constraints
    __table_args__ = (
        CheckConstraint('confidence_threshold IS NULL OR (confidence_threshold >= 0.0 AND confidence_threshold <= 1.0)',
                       name='chk_server_config_confidence_range'),
    )

    def __repr__(self):
        return f"<ServerConfig(id={self.id}, server_id={self.server_id})>"


class UrlWhitelist(Base):
    """
    URL whitelist for game-specific domain filtering.

    Allows trusted domains (Steam, YouTube, gaming sites) while
    blocking spam/advertising URLs.
    """
    __tablename__ = "url_whitelists"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Game Type
    game_type = Column(String(20), nullable=False)

    # Domain Information
    domain = Column(String(255), nullable=False)
    category = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)

    # Flags
    is_active = Column(Boolean, nullable=False, default=True)
    is_global = Column(Boolean, nullable=False, default=False)

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "game_type IN ('minecraft', 'rust', 'gmod', 'fivem', 'discord', 'zomboid', 'global')",
            name='chk_url_whitelist_game_type'
        ),
        CheckConstraint(
            "category IN ('gaming_platform', 'media_hosting', 'community', 'workshop', 'game_specific', 'streaming', 'social_media')",
            name='chk_url_whitelist_category'
        ),
        Index('idx_url_whitelists_game_active', 'game_type', 'is_active'),
        Index('idx_url_whitelists_domain', 'domain'),
    )

    def __repr__(self):
        return f"<UrlWhitelist(id={self.id}, game={self.game_type}, domain={self.domain})>"


class ProcessedWebhookEvent(Base):
    """
    Processed Stripe webhook events for idempotency checking.

    Prevents replay attacks by tracking which webhook events have been processed.
    Each Stripe event has a unique event_id that we use to ensure we only
    process it once, even if Stripe retries the webhook delivery.
    """
    __tablename__ = "processed_webhook_events"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Event Identification
    event_id = Column(String(255), nullable=False, unique=True, index=True)  # Stripe event ID (e.g., evt_...)
    event_type = Column(String(100), nullable=False, index=True)  # e.g., 'checkout.session.completed'

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), index=True)
    processed_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    event_created = Column(TIMESTAMP(timezone=True), nullable=True)  # Timestamp from Stripe

    # Request Tracking
    request_id = Column(String(255), nullable=True)  # Stripe request ID (for debugging)
    idempotency_key = Column(String(255), nullable=True)  # Our generated idempotency key

    # Processing Status
    processing_status = Column(
        String(50),
        nullable=False,
        server_default='processed',
        index=True
    )  # 'processed', 'failed', 'duplicate'
    error_message = Column(Text, nullable=True)  # Error details if failed

    # Payload Verification
    payload_hash = Column(String(64), nullable=True)  # SHA256 hash of full payload

    def __repr__(self):
        return f"<ProcessedWebhookEvent(id={self.id}, event_id={self.event_id}, type={self.event_type}, status={self.processing_status})>"


class RegistrationAttempt(Base):
    """
    Track all registration attempts for abuse detection.

    Used to detect:
    - Multiple registrations from same IP
    - Disposable email usage patterns
    - Trial farming attempts
    - Automated abuse
    """
    __tablename__ = "registration_attempts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), nullable=False, index=True)
    ip_address = Column(String(45), nullable=False, index=True)  # IPv4/IPv6
    user_agent = Column(Text, nullable=True)
    success = Column(Boolean, nullable=False, default=False)
    failure_reason = Column(String(255), nullable=True)  # e.g., "disposable_email", "duplicate_ip"
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), index=True)

    def __repr__(self):
        return f"<RegistrationAttempt(id={self.id}, email={self.email}, ip={self.ip_address}, success={self.success})>"


class BlockedIP(Base):
    """
    IPs blocked for abuse (temporary or permanent).

    Block reasons:
    - trial_farming: Multiple free trial signups
    - automated_abuse: Bot/script detected
    - payment_fraud: Fraudulent payment attempts
    - manual: Manually blocked by admin
    """
    __tablename__ = "blocked_ips"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ip_address = Column(String(45), nullable=False, unique=True, index=True)
    reason = Column(String(255), nullable=False)
    blocked_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    expires_at = Column(TIMESTAMP(timezone=True), nullable=True, index=True)  # NULL = permanent
    blocked_by = Column(String(50), nullable=False, default='system')  # 'system' or admin email

    def __repr__(self):
        return f"<BlockedIP(id={self.id}, ip={self.ip_address}, reason={self.reason})>"


class BlockedEmail(Base):
    """
    Email patterns blocked for abuse (disposable emails, known abusers).

    Pattern examples:
    - *@tempmail.com (disposable provider)
    - *@guerrillamail.* (wildcard domain)
    - abuser@* (specific user)
    """
    __tablename__ = "blocked_emails"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email_pattern = Column(String(255), nullable=False, unique=True, index=True)
    reason = Column(String(255), nullable=False)
    blocked_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    blocked_by = Column(String(50), nullable=False, default='system')

    def __repr__(self):
        return f"<BlockedEmail(id={self.id}, pattern={self.email_pattern}, reason={self.reason})>"


class AuditLog(Base):
    """
    Comprehensive audit trail for security-sensitive operations.

    Logs all significant actions including:
    - Authentication attempts (success/failure)
    - Moderation actions (ban, mute, kick, warn)
    - Configuration changes
    - API key operations
    - Data access patterns

    Used for:
    - Dashboard audit log timeline UI
    - SOC 2 compliance
    - GDPR audit trail
    - Security monitoring
    """
    __tablename__ = "audit_logs"

    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Timestamp
    timestamp = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), index=True)

    # Actor (who performed the action)
    actor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_email = Column(String(255), nullable=True)
    actor_type = Column(String(50), nullable=False)  # user, system, api_key, plugin

    # Target (what was affected)
    target_type = Column(String(50), nullable=True)  # player, server, config, api_key
    target_id = Column(String(255), nullable=True)
    target_name = Column(String(255), nullable=True)

    # Action details
    action = Column(String(100), nullable=False, index=True)  # ban, mute, config_change, login
    category = Column(String(50), nullable=False, index=True)  # moderation, authentication, config
    description = Column(Text, nullable=True)

    # Context
    server_id = Column(Integer, ForeignKey("servers.id", ondelete="SET NULL"), nullable=True)
    customer_id = Column(String(50), nullable=True, index=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)

    # Change tracking (JSONB)
    old_value = Column(JSONB, nullable=True)
    new_value = Column(JSONB, nullable=True)
    metadata_json = Column("metadata", JSONB, nullable=True)

    # Success tracking
    success = Column(Boolean, nullable=False, server_default='true')
    error_message = Column(Text, nullable=True)

    # Relationships
    actor = relationship("User", foreign_keys=[actor_id])
    server = relationship("Server", foreign_keys=[server_id])

    # Constraints and Indexes
    __table_args__ = (
        Index('idx_audit_logs_customer_timestamp', 'customer_id', 'timestamp'),
        Index('idx_audit_logs_actor_timestamp', 'actor_id', 'timestamp'),
        Index('idx_audit_logs_target_type_id', 'target_type', 'target_id'),
    )

    def __repr__(self):
        return f"<AuditLog(id={self.id}, action='{self.action}', actor='{self.actor_email}', target='{self.target_type}:{self.target_id}')>"


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_all_models():
    """Return all model classes"""
    return [
        User, Subscription, UserUsageTracking, RefreshToken, TokenBlacklist,
        Customer, ApiKey, CustomerConfig, UsageTracking,
        ModerationLog, PlayerHistory, AdminUser, ManualReview,
        RagEmbedding, Ban, PlayerNote, PlayerTag,
        Server, ServerConfig, UrlWhitelist, ProcessedWebhookEvent,
        RegistrationAttempt, BlockedIP, BlockedEmail, AuditLog
    ]
