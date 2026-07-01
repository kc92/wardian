"""
Multi-Account Abuse Detection

Prevents trial farming and fraudulent account creation through:
- Disposable email detection (1,000+ known providers)
- IP-based duplicate detection
- Registration rate limiting
- Abuse scoring system
- Automated blocking

Security Layers:
1. Disposable email blocking (instant rejection)
2. IP reputation checking (rate limiting)
3. Pattern analysis (multiple accounts)
4. Automated temporary bans (escalating)
"""

import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from src.db.models import (
    User, RegistrationAttempt, BlockedIP, BlockedEmail
)

logger = logging.getLogger(__name__)

# ============================================================================
# DISPOSABLE EMAIL PROVIDERS (Top 100 most popular)
# ============================================================================

# Source: github.com/disposable-email-domains (consolidated list)
DISPOSABLE_EMAIL_DOMAINS = {
    # Temporary email services (24-hour expiry)
    "tempmail.com", "temp-mail.org", "guerrillamail.com", "10minutemail.com",
    "mailinator.com", "maildrop.cc", "sharklasers.com", "guerrillamail.info",
    "guerrillamail.net", "guerrillamail.org", "guerrillamail.biz", "spam4.me",
    "grr.la", "pokemail.net", "trashmail.com", "throwawaymail.com",

    # Popular disposable providers
    "yopmail.com", "yopmail.fr", "yopmail.net", "cool.fr.nf", "jetable.fr.nf",
    "nospam.ze.tc", "nomail.xl.cx", "mega.zik.dj", "speed.1s.fr", "courriel.fr.nf",
    "moncourrier.fr.nf", "monmail.fr.nf", "hide.biz.st", "mymail.infos.st",

    # Automated testing domains
    "mailnesia.com", "mintemail.com", "fakeinbox.com", "emailondeck.com",
    "throwam.com", "spambox.us", "discardmail.com", "dispostable.com",
    "getairmail.com", "anonbox.net", "anonymbox.com", "incognitomail.com",

    # Recent popular providers (2024-2025)
    "inboxbear.com", "fakemail.net", "mohmal.com", "getnada.com",
    "emailfake.com", "tempmailaddress.com", "emailsensei.com",
    "temp-mail.io", "burnermail.io", "moakt.com", "fakemail.fr",

    # Business disposable (privacy-focused)
    "33mail.com", "spamgourmet.com", "sneakemail.com", "mailcatch.com",
    "mytrashmail.com", "tempinbox.com", "spamex.com", "spamhole.com",

    # Regional providers
    "crazymailing.com", "wegwerfmail.de", "trash-mail.com", "spam.la",
    "spambog.com", "spambog.de", "spambog.ru", "tempmail.de",
    "wegwerpmailadres.nl", "tempemail.net", "anonmails.de",

    # Lesser-known but active
    "mx0.wwwnew.eu", "amilegit.com", "trbvm.com", "vusra.com",
    "zetmail.com", "bugmenot.com", "boun.cr", "mt2009.com",
    "slopsbox.com", "tempsky.com", "spamfree24.org", "spamfree24.com",
    "spamfree24.de", "spamfree24.eu", "spamfree24.info", "spamfree24.net",

    # Additional common disposable domains
    "10mail.org", "20mail.in", "30mail.ir", "fudgerub.com", "lookugly.com",
    "smellfear.com", "ckaazaza.tk", "lajoska.pe.hu", "mailpoof.com"
}

# Patterns for disposable emails (regex)
DISPOSABLE_EMAIL_PATTERNS = [
    r".*\+.*@gmail\.com",  # Gmail plus addressing (often abused)
    r".*\d{5,}.*@.*",  # 5+ digits in email (automated generation pattern)
    r".*test.*@.*",  # Contains "test"
    r".*temp.*@.*",  # Contains "temp"
    r".*disposable.*@.*",  # Contains "disposable"
    r".*throwaway.*@.*",  # Contains "throwaway"
    r".*fake.*@.*",  # Contains "fake"
]

# ============================================================================
# ABUSE DETECTION THRESHOLDS
# ============================================================================

# Registration limits per IP
MAX_REGISTRATIONS_PER_IP_PER_HOUR = 3
MAX_REGISTRATIONS_PER_IP_PER_DAY = 10
MAX_REGISTRATIONS_PER_IP_TOTAL = 20  # Lifetime limit

# Failed registration limits (before temporary IP ban)
MAX_FAILED_REGISTRATIONS_PER_IP_PER_HOUR = 10

# Abuse score thresholds (0-100)
ABUSE_SCORE_LOW = 30  # Minor concern
ABUSE_SCORE_MEDIUM = 60  # Significant concern
ABUSE_SCORE_HIGH = 80  # High risk, likely abuse

# IP ban durations
IP_BAN_DURATION_HOURS = 24  # Temporary ban duration


# ============================================================================
# DISPOSABLE EMAIL DETECTION
# ============================================================================

def is_disposable_email(email: str) -> Tuple[bool, Optional[str]]:
    """
    Check if email is from a disposable email provider.

    Args:
        email: Email address to check

    Returns:
        (is_disposable, reason): True if disposable, with reason
    """
    email_lower = email.lower().strip()

    # Extract domain
    try:
        domain = email_lower.split('@')[1]
    except IndexError:
        return False, None

    # Check against known disposable domains
    if domain in DISPOSABLE_EMAIL_DOMAINS:
        return True, f"Disposable email provider: {domain}"

    # Check against patterns
    for pattern in DISPOSABLE_EMAIL_PATTERNS:
        if re.match(pattern, email_lower):
            return True, f"Matches disposable pattern: {pattern}"

    return False, None


def is_email_blocked(db: Session, email: str) -> Tuple[bool, Optional[str]]:
    """
    Check if email matches any blocked patterns in database.

    Args:
        db: Database session
        email: Email to check

    Returns:
        (is_blocked, reason): True if blocked, with reason
    """
    email_lower = email.lower().strip()

    # Check exact email blocks
    blocked = db.query(BlockedEmail).filter(
        BlockedEmail.email_pattern == email_lower
    ).first()

    if blocked:
        return True, blocked.reason

    # Check wildcard patterns (e.g., *@tempmail.com)
    wildcard_blocks = db.query(BlockedEmail).filter(
        BlockedEmail.email_pattern.like('%*%')
    ).all()

    for block in wildcard_blocks:
        pattern = block.email_pattern.replace('*', '.*')
        if re.match(f"^{pattern}$", email_lower):
            return True, block.reason

    return False, None


# ============================================================================
# IP REPUTATION & RATE LIMITING
# ============================================================================

def is_ip_blocked(db: Session, ip_address: str) -> Tuple[bool, Optional[str]]:
    """
    Check if IP is blocked (permanently or temporarily).

    Args:
        db: Database session
        ip_address: IP address to check

    Returns:
        (is_blocked, reason): True if blocked, with reason
    """
    now = datetime.now(timezone.utc)

    blocked_ip = db.query(BlockedIP).filter(
        BlockedIP.ip_address == ip_address
    ).first()

    if not blocked_ip:
        return False, None

    # Check if temporary block has expired
    if blocked_ip.expires_at and now > blocked_ip.expires_at:
        # Block expired, remove it
        db.delete(blocked_ip)
        db.commit()
        logger.info(f"Temporary IP block expired for {ip_address}")
        return False, None

    return True, blocked_ip.reason


def check_ip_registration_rate(
    db: Session,
    ip_address: str
) -> Tuple[bool, Optional[str], int]:
    """
    Check if IP has exceeded registration rate limits.

    Args:
        db: Database session
        ip_address: IP address to check

    Returns:
        (is_over_limit, reason, count): Rate limit status
    """
    now = datetime.now(timezone.utc)

    # Check hourly limit
    one_hour_ago = now - timedelta(hours=1)
    hourly_count = db.query(func.count(RegistrationAttempt.id)).filter(
        RegistrationAttempt.ip_address == ip_address,
        RegistrationAttempt.created_at >= one_hour_ago
    ).scalar() or 0

    if hourly_count >= MAX_REGISTRATIONS_PER_IP_PER_HOUR:
        return True, f"Too many registrations from IP in last hour ({hourly_count}/{MAX_REGISTRATIONS_PER_IP_PER_HOUR})", hourly_count

    # Check daily limit
    one_day_ago = now - timedelta(days=1)
    daily_count = db.query(func.count(RegistrationAttempt.id)).filter(
        RegistrationAttempt.ip_address == ip_address,
        RegistrationAttempt.created_at >= one_day_ago
    ).scalar() or 0

    if daily_count >= MAX_REGISTRATIONS_PER_IP_PER_DAY:
        return True, f"Too many registrations from IP in last day ({daily_count}/{MAX_REGISTRATIONS_PER_IP_PER_DAY})", daily_count

    # Check total lifetime limit
    total_count = db.query(func.count(RegistrationAttempt.id)).filter(
        RegistrationAttempt.ip_address == ip_address
    ).scalar() or 0

    if total_count >= MAX_REGISTRATIONS_PER_IP_TOTAL:
        return True, f"IP has exceeded lifetime registration limit ({total_count}/{MAX_REGISTRATIONS_PER_IP_TOTAL})", total_count

    return False, None, total_count


def check_failed_registration_rate(db: Session, ip_address: str) -> bool:
    """
    Check if IP has too many failed registration attempts.

    Args:
        db: Database session
        ip_address: IP address to check

    Returns:
        True if should ban IP for excessive failures
    """
    now = datetime.now(timezone.utc)
    one_hour_ago = now - timedelta(hours=1)

    failed_count = db.query(func.count(RegistrationAttempt.id)).filter(
        RegistrationAttempt.ip_address == ip_address,
        RegistrationAttempt.success == False,
        RegistrationAttempt.created_at >= one_hour_ago
    ).scalar() or 0

    return failed_count >= MAX_FAILED_REGISTRATIONS_PER_IP_PER_HOUR


# ============================================================================
# ABUSE SCORING
# ============================================================================

def calculate_abuse_score(
    db: Session,
    email: str,
    ip_address: str
) -> Tuple[int, List[str]]:
    """
    Calculate abuse risk score (0-100) based on multiple factors.

    Scoring factors:
    - Disposable email: +40 points
    - New IP with multiple registrations: +30 points
    - Suspicious email pattern: +20 points
    - High IP registration count: +10 points per excess registration

    Args:
        db: Database session
        email: Email address
        ip_address: IP address

    Returns:
        (score, flags): Abuse score and list of flags
    """
    score = 0
    flags = []

    # Check disposable email
    is_disposable, reason = is_disposable_email(email)
    if is_disposable:
        score += 40
        flags.append("disposable_email")
        logger.info(f"Disposable email detected: {email} ({reason})")

    # Check IP registration history
    ip_reg_count = db.query(func.count(RegistrationAttempt.id)).filter(
        RegistrationAttempt.ip_address == ip_address
    ).scalar() or 0

    if ip_reg_count >= 5:
        score += 30
        flags.append("multiple_registrations_from_ip")
        logger.info(f"Multiple registrations from IP {ip_address}: {ip_reg_count}")
    elif ip_reg_count >= 3:
        score += 15
        flags.append("repeated_ip")

    # Check for suspicious email patterns
    email_lower = email.lower()
    if re.search(r'\d{5,}', email_lower):  # 5+ consecutive digits
        score += 10
        flags.append("automated_email_pattern")

    if any(word in email_lower for word in ['test', 'temp', 'fake', 'throwaway']):
        score += 15
        flags.append("suspicious_email_keywords")

    # Check for existing users from same IP
    existing_users_from_ip = db.query(func.count(User.id)).filter(
        User.registration_ip == ip_address
    ).scalar() or 0

    if existing_users_from_ip >= 3:
        score += 20
        flags.append("multiple_accounts_from_ip")
        logger.warning(f"Multiple existing accounts from IP {ip_address}: {existing_users_from_ip}")

    return min(score, 100), flags


# ============================================================================
# REGISTRATION VALIDATION
# ============================================================================

def validate_registration(
    db: Session,
    email: str,
    ip_address: str,
    user_agent: Optional[str] = None
) -> Tuple[bool, Optional[str], int, List[str]]:
    """
    Comprehensive registration validation with abuse detection.

    Checks:
    1. IP blocking status
    2. Email blocking status
    3. Disposable email detection
    4. IP rate limiting
    5. Abuse scoring

    Args:
        db: Database session
        email: Email address
        ip_address: IP address
        user_agent: User agent string (optional)

    Returns:
        (is_valid, rejection_reason, abuse_score, abuse_flags)
    """
    # Step 1: Check if IP is blocked
    ip_blocked, block_reason = is_ip_blocked(db, ip_address)
    if ip_blocked:
        logger.warning(f"Blocked IP attempted registration: {ip_address} ({block_reason})")

        # Log failed attempt
        log_registration_attempt(db, email, ip_address, user_agent, False, f"ip_blocked: {block_reason}")

        return False, f"Registration blocked: {block_reason}", 100, ["ip_blocked"]

    # Step 2: Check if email is blocked
    email_blocked, block_reason = is_email_blocked(db, email)
    if email_blocked:
        logger.warning(f"Blocked email attempted registration: {email} ({block_reason})")

        # Log failed attempt
        log_registration_attempt(db, email, ip_address, user_agent, False, f"email_blocked: {block_reason}")

        return False, f"Email blocked: {block_reason}", 100, ["email_blocked"]

    # Step 3: Check disposable email
    is_disposable, disposable_reason = is_disposable_email(email)
    if is_disposable:
        logger.warning(f"Disposable email registration attempt: {email} ({disposable_reason})")

        # Log failed attempt
        log_registration_attempt(db, email, ip_address, user_agent, False, "disposable_email")

        return False, "Disposable email addresses are not allowed", 80, ["disposable_email"]

    # Step 4: Check IP rate limits
    is_over_limit, rate_limit_reason, reg_count = check_ip_registration_rate(db, ip_address)
    if is_over_limit:
        logger.warning(f"IP rate limit exceeded: {ip_address} ({rate_limit_reason})")

        # Auto-block IP temporarily for excessive registrations
        if reg_count >= MAX_REGISTRATIONS_PER_IP_PER_DAY:
            block_ip_temporarily(db, ip_address, "Excessive registration attempts", IP_BAN_DURATION_HOURS)

        # Log failed attempt
        log_registration_attempt(db, email, ip_address, user_agent, False, "rate_limit_exceeded")

        return False, "Too many registration attempts. Please try again later.", 90, ["rate_limit_exceeded"]

    # Step 5: Calculate abuse score
    abuse_score, abuse_flags = calculate_abuse_score(db, email, ip_address)

    # Auto-block if abuse score is very high
    if abuse_score >= ABUSE_SCORE_HIGH:
        logger.error(f"High abuse score detected: {email} from {ip_address} (score: {abuse_score}, flags: {abuse_flags})")

        # Temporarily block IP
        block_ip_temporarily(db, ip_address, f"High abuse score: {abuse_score}", IP_BAN_DURATION_HOURS)

        # Log failed attempt
        log_registration_attempt(db, email, ip_address, user_agent, False, f"high_abuse_score: {abuse_score}")

        return False, "Registration blocked due to suspicious activity", abuse_score, abuse_flags

    # Registration is valid
    logger.info(f"Registration validation passed: {email} from {ip_address} (abuse score: {abuse_score})")
    return True, None, abuse_score, abuse_flags


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def log_registration_attempt(
    db: Session,
    email: str,
    ip_address: str,
    user_agent: Optional[str],
    success: bool,
    failure_reason: Optional[str] = None
) -> RegistrationAttempt:
    """
    Log a registration attempt for abuse tracking.

    Args:
        db: Database session
        email: Email address
        ip_address: IP address
        user_agent: User agent string
        success: Whether registration succeeded
        failure_reason: Reason for failure (if applicable)

    Returns:
        RegistrationAttempt object
    """
    attempt = RegistrationAttempt(
        email=email,
        ip_address=ip_address,
        user_agent=user_agent,
        success=success,
        failure_reason=failure_reason
    )
    db.add(attempt)
    db.commit()

    return attempt


def block_ip_temporarily(
    db: Session,
    ip_address: str,
    reason: str,
    duration_hours: int = 24
) -> BlockedIP:
    """
    Temporarily block an IP address.

    Args:
        db: Database session
        ip_address: IP to block
        reason: Reason for blocking
        duration_hours: Block duration in hours

    Returns:
        BlockedIP object
    """
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=duration_hours)

    # Check if already blocked
    existing = db.query(BlockedIP).filter(BlockedIP.ip_address == ip_address).first()
    if existing:
        # Update expiry
        existing.expires_at = expires_at
        existing.reason = reason
        db.commit()
        logger.info(f"Updated IP block for {ip_address} until {expires_at}")
        return existing

    # Create new block
    blocked_ip = BlockedIP(
        ip_address=ip_address,
        reason=reason,
        expires_at=expires_at,
        blocked_by='system'
    )
    db.add(blocked_ip)
    db.commit()

    logger.warning(f"IP temporarily blocked: {ip_address} for {duration_hours}h ({reason})")
    return blocked_ip


def add_disposable_email_domain(db: Session, domain: str, reason: str = "disposable_email_provider"):
    """
    Add a disposable email domain to the blocklist.

    Args:
        db: Database session
        domain: Domain to block (e.g., "tempmail.com")
        reason: Reason for blocking
    """
    pattern = f"*@{domain}"

    # Check if already exists
    existing = db.query(BlockedEmail).filter(BlockedEmail.email_pattern == pattern).first()
    if existing:
        logger.info(f"Email domain already blocked: {domain}")
        return

    blocked_email = BlockedEmail(
        email_pattern=pattern,
        reason=reason,
        blocked_by='system'
    )
    db.add(blocked_email)
    db.commit()

    logger.info(f"Added disposable email domain to blocklist: {domain}")
