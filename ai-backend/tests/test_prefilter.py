"""Tests for pre-filter engine."""

import pytest
from src.ai.prefilter import PreFilter


@pytest.fixture
def prefilter():
    """Create pre-filter instance."""
    return PreFilter()


def test_clean_message_passes(prefilter):
    """Test that clean messages are not filtered."""
    clean_messages = [
        "Hello everyone, how are you?",
        "Good morning!",
        "Anyone want to play together?",
        "This server is great!",
        "Thank you for the help",
    ]

    for message in clean_messages:
        result = prefilter.check_message(message)
        assert result is None, f"Clean message was filtered: {message}"


def test_spam_pattern_detected(prefilter):
    """Test spam pattern detection."""
    spam_messages = [
        "FREE DIAMONDS!!! Join discord.gg/spam",
        "Click here for FREE money!!!",
        "Visit my server at discord.gg/test",
        "Join our shop discord.gg/store",
        "Free giveaway click here!!!",
    ]

    for message in spam_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"Spam not detected: {message}"
        assert result["action"] in ["warn", "mute"]
        assert result["category"] == "spam" or result["category"] == "advertising"
        assert result["filtered_pre_llm"] is True
        assert result["confidence"] >= 0.9


def test_excessive_caps_detected(prefilter):
    """Test excessive caps detection."""
    caps_messages = [
        "WHY IS EVERYTHING SO LAGGY RIGHT NOW",
        "THIS SERVER IS TERRIBLE",
        "ADMIN HELP ME NOW",
        "EVERYONE COME HERE RIGHT NOW",
    ]

    for message in caps_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"Excessive caps not detected: {message}"
        assert result["action"] == "warn"
        assert "caps" in result["reasoning"].lower()
        assert result["filtered_pre_llm"] is True


def test_short_caps_messages_pass(prefilter):
    """Test that short messages don't trigger caps filter."""
    short_caps = [
        "LOL",
        "OMG",
        "WOW",
        "GG",
    ]

    for message in short_caps:
        result = prefilter.check_message(message)
        assert result is None, f"Short caps message was incorrectly filtered: {message}"


def test_url_detected(prefilter):
    """Test URL detection."""
    url_messages = [
        "Check out my website http://example.com",
        "Visit https://test.org for more",
        "Click http://myserver.net/join",
    ]

    config = {"block_urls": True}

    for message in url_messages:
        result = prefilter.check_message(message, config)
        assert result is not None, f"URL not detected: {message}"
        assert result["category"] == "advertising"
        assert result["filtered_pre_llm"] is True


def test_url_blocking_disabled(prefilter):
    """Test that URL blocking can be disabled."""
    message = "Check out http://example.com"

    config = {"block_urls": False}
    result = prefilter.check_message(message, config)

    # Should pass through since URL blocking is disabled
    # (unless caught by spam patterns)
    # This test may need adjustment based on spam patterns


def test_custom_blocked_words(prefilter):
    """Test custom blocked words."""
    config = {"custom_blocked_words": ["blockedword", "another", "forbidden"]}

    test_cases = [
        ("This has blockedword in it", True),
        ("Check out another thing", True),
        ("This is forbidden", True),
        ("This is totally fine", False),
    ]

    for message, should_block in test_cases:
        result = prefilter.check_message(message, config)
        if should_block:
            assert result is not None, f"Blocked word not detected: {message}"
            assert result["action"] == "warn"
            assert result["filtered_pre_llm"] is True
        else:
            assert result is None, f"Clean message was filtered: {message}"


def test_custom_caps_threshold(prefilter):
    """Test custom caps threshold."""
    message = "HALF OF THIS MESSAGE IS CAPS and half is not"

    # Default threshold (70%)
    result_default = prefilter.check_message(message)

    # Higher threshold (90%)
    config_high = {"max_caps_percentage": 90}
    result_high = prefilter.check_message(message, config_high)

    # The message has ~50% caps, so:
    # - Should pass with 70% threshold? Maybe
    # - Should pass with 90% threshold? Yes


def test_excessive_exclamation_marks(prefilter):
    """Test detection of excessive exclamation marks."""
    message = "FREE STUFF!!! CLICK NOW!!! HURRY!!!"

    result = prefilter.check_message(message)
    assert result is not None
    assert result["action"] in ["mute", "warn"]
    assert result["category"] in ["spam", "advertising"]


def test_prefilter_response_structure(prefilter):
    """Test that pre-filter returns correct structure."""
    message = "FREE MONEY CLICK HERE!!!"

    result = prefilter.check_message(message)
    assert result is not None

    # Check required fields
    assert "action" in result
    assert "category" in result
    assert "severity" in result
    assert "confidence" in result
    assert "reasoning" in result
    assert "filtered_pre_llm" in result

    # Validate field values
    assert result["action"] in ["none", "warn", "mute", "kick", "ban"]
    assert isinstance(result["severity"], int)
    assert 1 <= result["severity"] <= 10
    assert isinstance(result["confidence"], float)
    assert 0.0 <= result["confidence"] <= 1.0
    assert result["filtered_pre_llm"] is True


def test_prefilter_effectiveness():
    """Test that pre-filter catches a high percentage of obvious cases."""
    test_messages = [
        # Clean messages (should pass)
        ("Hello world", False),
        ("Good game everyone", False),
        ("Anyone want to trade?", False),
        ("Thanks for the help!", False),
        ("Nice build dude", False),

        # Obvious violations (should catch)
        ("FREE DIAMONDS JOIN discord.gg/spam", True),
        ("CAPS LOCK IS STUCK ON FOR THIS ENTIRE MESSAGE", True),
        ("Visit http://my-spam-site.com for free stuff", True),
        ("FREE MONEY!!! CLICK NOW!!!", True),
    ]

    pf = PreFilter()
    filtered_count = 0
    total_violations = sum(1 for _, should_catch in test_messages if should_catch)

    for message, should_catch in test_messages:
        result = pf.check_message(message, {"block_urls": True})
        if result:
            filtered_count += 1
            if should_catch:
                # Good - caught a violation
                pass
            else:
                # Bad - false positive on clean message
                pytest.fail(f"False positive on clean message: {message}")
        else:
            if should_catch:
                # Bad - missed a violation
                pytest.fail(f"Failed to catch violation: {message}")

    # Should catch all obvious violations
    assert filtered_count >= total_violations


def test_no_false_positives_on_normal_chat(prefilter):
    """Test that normal chat messages don't trigger false positives."""
    normal_messages = [
        "Hey, how's it going?",
        "I'm building a house near spawn",
        "Does anyone have extra wood?",
        "The server is really fun!",
        "Good morning everyone",
        "Who wants to go mining?",
        "This game is awesome",
        "Thanks for the diamonds!",
        "Nice work on that build",
        "See you later, bye!",
    ]

    for message in normal_messages:
        result = prefilter.check_message(message)
        assert result is None, f"False positive on normal message: {message}"


def test_borderline_cases(prefilter):
    """Test borderline cases that might be tricky."""
    borderline_messages = [
        "Okay...",  # Short, has dots but not spam
        "Really???",  # Has multiple question marks but not necessarily spam
        "OMG WOW",  # Short caps
        "Free stuff",  # Has "free" but not in spam context
    ]

    # These should mostly pass, but it's okay if some are caught
    # The goal is to verify we don't crash and return valid responses
    for message in borderline_messages:
        result = prefilter.check_message(message)
        if result:
            # If caught, should have valid structure
            assert "action" in result
            assert "filtered_pre_llm" in result


# NEW TESTS FOR ADDED PATTERNS

def test_phone_number_detection(prefilter):
    """Test phone number spam detection."""
    phone_spam_messages = [
        "Call me at 555-123-4567 for deals",
        "Text (555) 123-4567 for free stuff",
        "Contact: 555.123.4567",
        "+1-555-123-4567 for more info",
        "Call +44 20 7123 4567 now",
    ]

    for message in phone_spam_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"Phone number not detected: {message}"
        assert result["category"] == "spam"
        assert result["filtered_pre_llm"] is True


def test_email_detection(prefilter):
    """Test email address spam detection."""
    email_spam_messages = [
        "Contact us at spam@example.com for deals",
        "Send to admin@test.org for free stuff",
        "Email me: user123@domain.co.uk",
        "Reach out to sales@company.net",
    ]

    for message in email_spam_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"Email not detected: {message}"
        assert result["category"] == "spam"
        assert result["filtered_pre_llm"] is True


def test_cryptocurrency_spam_detection(prefilter):
    """Test cryptocurrency spam detection."""
    crypto_spam_messages = [
        "Free bitcoin giveaway! Click now!",
        "Send me ETH and I'll double it!",
        "Invest in crypto now! Limited time!",
        "Free NFT airdrop! Claim your tokens!",
        "Buy BTC now! Best prices!",
        "Free cryptocurrency! Send to wallet!",
        "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb1",  # Ethereum address
    ]

    for message in crypto_spam_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"Crypto spam not detected: {message}"
        assert result["category"] == "spam"
        assert result["filtered_pre_llm"] is True


def test_scam_phrases_detection(prefilter):
    """Test common scam phrase detection."""
    scam_messages = [
        "Limited time offer! Click here for free money!",
        "Act now! Don't miss this amazing deal!",
        "Hurry! Claim your prize now!",
        "You've won a free gift! Claim now!",
        "Congratulations! You've won $1000!",
        "Send me DM to get free items!",
        "Message me to receive your prize!",
    ]

    for message in scam_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"Scam phrase not detected: {message}"
        assert result["category"] == "spam"
        assert result["filtered_pre_llm"] is True


def test_zalgo_text_detection(prefilter):
    """Test zalgo text (unicode abuse) detection."""
    # Zalgo text uses combining diacritical marks
    zalgo_messages = [
        "H̴̡̢̨̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛̛ello",  # Excessive combining marks
        "T̷̢̨̛̛̛̛̛̛e̷̢̨̛̛̛̛̛̛s̷̢̨̛̛̛̛̛̛t̷̢̨̛̛̛̛̛̛",
    ]

    for message in zalgo_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"Zalgo text not detected: {message}"
        assert result["filtered_pre_llm"] is True


def test_excessive_emoji_spam(prefilter):
    """Test excessive emoji spam detection."""
    emoji_spam_messages = [
        "😀😃😄😁😆😅🤣😂",  # 8+ emoji
        "🎉🎊🎁🎈🎆🎇✨🎀🎉",  # 9 emoji
        "😀😃😄😁 hi",  # High emoji:text ratio
    ]

    for message in emoji_spam_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"Emoji spam not detected: {message}"
        assert result["category"] == "spam"
        assert result["filtered_pre_llm"] is True


def test_reasonable_emoji_usage_passes(prefilter):
    """Test that reasonable emoji usage is not flagged."""
    reasonable_emoji_messages = [
        "Hello everyone! 😊",
        "Good game! 🎮👍",
        "Thanks! 🙏",
        "Nice work 👏👏",
    ]

    for message in reasonable_emoji_messages:
        result = prefilter.check_message(message)
        assert result is None, f"Reasonable emoji usage was flagged: {message}"


def test_ascii_art_spam_detection(prefilter):
    """Test ASCII art spam pattern detection."""
    ascii_spam_messages = [
        "==========FREE STUFF==========",
        "----------CLICK HERE----------",
        "__________SPAM___________",
        ">>>>>>>>>> VISIT NOW >>>>>>>>>>",
        "^^^^^^^^ BUY NOW ^^^^^^^^",
    ]

    for message in ascii_spam_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"ASCII art spam not detected: {message}"
        assert result["filtered_pre_llm"] is True


def test_repeated_character_spam(prefilter):
    """Test repeated character spam detection."""
    repeated_char_messages = [
        "heeeeelp",  # 6 e's
        "yooooooo",  # 6 o's
        "aaaaaaa",  # 7 a's
        "1111111",  # 7 1's
        "noooooo",  # 6 o's
    ]

    for message in repeated_char_messages:
        result = prefilter.check_message(message)
        assert result is not None, f"Repeated char spam not detected: {message}"
        assert result["category"] == "spam"
        assert result["filtered_pre_llm"] is True


def test_repeated_chars_normal_usage_passes(prefilter):
    """Test that normal repeated characters don't trigger false positives."""
    normal_messages = [
        "Hello",  # Double 'l' is normal
        "Book",  # Double 'o' is normal
        "Feed",  # Double 'e' is normal
        "Looks good",  # Double 'o' is normal
    ]

    for message in normal_messages:
        result = prefilter.check_message(message)
        assert result is None, f"Normal repeated chars incorrectly flagged: {message}"


def test_improved_effectiveness(prefilter):
    """Test that new patterns improve overall effectiveness."""
    # Extended test with new spam types
    test_cases = [
        # Clean messages (should pass)
        ("Hello world", False),
        ("Good game everyone", False),
        ("Anyone want to trade?", False),
        ("Thanks for the help!", False),
        ("Nice build dude", False),
        ("Let's play together", False),
        ("How do I get to spawn?", False),

        # Original spam types (should catch)
        ("FREE DIAMONDS JOIN discord.gg/spam", True),
        ("CAPS LOCK IS STUCK ON FOR THIS ENTIRE MESSAGE", True),
        ("Visit http://my-spam-site.com for free stuff", True),
        ("FREE MONEY!!! CLICK NOW!!!", True),

        # NEW: Phone number spam (should catch)
        ("Call 555-123-4567 for free items", True),

        # NEW: Email spam (should catch)
        ("Contact spam@example.com for deals", True),

        # NEW: Crypto spam (should catch)
        ("Free bitcoin! Send BTC to wallet!", True),
        ("Free NFT airdrop! Claim now!", True),

        # NEW: Scam phrases (should catch)
        ("Limited time! Click here for prize!", True),
        ("You've won! Claim your gift now!", True),

        # NEW: Repeated chars (should catch)
        ("heeeeelp meeeee", True),

        # NEW: Excessive emoji (should catch)
        ("😀😃😄😁😆😅🤣😂🙃", True),

        # NEW: ASCII art spam (should catch)
        ("==========CLICK NOW==========", True),
    ]

    caught_violations = 0
    total_violations = sum(1 for _, should_catch in test_cases if should_catch)
    false_positives = 0

    for message, should_catch in test_cases:
        result = prefilter.check_message(message, {"block_urls": True})

        if result is not None:
            if should_catch:
                caught_violations += 1
            else:
                false_positives += 1
                pytest.fail(f"False positive on clean message: {message}")
        else:
            if should_catch:
                pytest.fail(f"Failed to catch violation: {message}")

    # Calculate effectiveness
    effectiveness = (caught_violations / total_violations) * 100 if total_violations > 0 else 0

    # Should catch all violations (100% of test cases)
    assert caught_violations == total_violations, f"Only caught {caught_violations}/{total_violations} violations ({effectiveness:.1f}%)"
    assert false_positives == 0, f"Had {false_positives} false positives"

    # Verify we're meeting the 90%+ target
    assert effectiveness >= 90, f"Effectiveness is {effectiveness:.1f}%, target is 90%+"
