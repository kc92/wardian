# META-PROMPT: Week 2 Claude API Integration (Session 3)
## AI Game Moderator MVP - Real AI Integration

**Version:** 1.0.0
**Created:** October 25, 2025
**Session:** Week 2 - Claude API Integration
**Previous Session:** Week 1 Integration Complete ✅
**Approach:** Parallel multi-agent development with AI focus

---

## 🎯 SESSION OVERVIEW

### Quick Start

When starting this development session, you are continuing from a **completed Week 1 integration**. Load this prompt to:

1. **Understand what's already built** (E2E flow working, 95+ tests passing)
2. **Get Week 1 accomplishments** (Database, plugin, backend all integrated)
3. **Execute Week 2 tasks** (Claude API, pre-filtering, RAG preparation)
4. **Prepare for Week 3** (Advanced features and optimization)

---

## 📊 CURRENT STATUS DASHBOARD

### Overall Progress

```
┌─────────────────────────────────────────────────────────┐
│  AI GAME MODERATOR MVP - WEEK 2 STATUS                 │
├─────────────────────────────────────────────────────────┤
│  Week 1: COMPLETE ✅ | Week 2: READY ⏳               │
│  Overall MVP: ████████████░░░░░░░░░ 50%               │
├─────────────────────────────────────────────────────────┤
│  COMPONENT STATUS:                                      │
│  ✅ Documentation   ████████████████████ 100%          │
│  ✅ Backend Core    ████████████████████  80%          │
│  ✅ Plugin Core     ████████████████░░░░  75%          │
│  ✅ Database        ████████████████████  95%          │
│  ✅ Integration     ████████████████░░░░  80%          │
│  ⏳ AI Integration  ░░░░░░░░░░░░░░░░░░░░   0%          │
│  ⏳ Pre-Filtering   ░░░░░░░░░░░░░░░░░░░░   0%          │
│  ⏳ RAG System      ░░░░░░░░░░░░░░░░░░░░   0%          │
├─────────────────────────────────────────────────────────┤
│  NEXT MILESTONE: Real AI moderation working            │
│  TARGET: <$0.001 per moderation, 90%+ pre-filtered    │
│  ESTIMATED TIME: 4-5 days                               │
└─────────────────────────────────────────────────────────┘
```

### Component Readiness

| Component | Status | Tests | Ready for AI? |
|-----------|--------|-------|---------------|
| **Backend API** | ✅ Integrated | 45/45 ✅ | YES |
| **Minecraft Plugin** | ✅ Built | 24/24 ✅ | YES |
| **PostgreSQL DB** | ✅ Running | 35/35 ✅ | YES |
| **Integration E2E** | ✅ Working | 17/17 ✅ | YES |
| **Claude AI** | ⏳ Pending | 0 | NO - this week's focus |
| **Pre-filter** | ⏳ Pending | 0 | NO - this week's focus |

### Test Coverage Summary

- **Total Tests Passing:** 95+ ✅
  - Backend: 27 tests
  - Database: 35 tests
  - Plugin: 24 tests
  - Integration: 17 tests
- **Code Coverage:** ~85%
- **All E2E Flows:** Working ✅

### Week 1 Accomplishments ✅

**✅ Environment Setup Complete:**
- Docker + PostgreSQL running
- Maven installed and working
- Backend API running on port 8000
- Plugin JAR built successfully (3.3MB)

**✅ Database Integration Complete:**
- All 9 tables loaded with seed data
- API key authentication from database
- Moderation event logging working
- Usage tracking functional
- Player history tracking active

**✅ Plugin Integration Complete:**
- ActionExecutor implemented (warn/mute/kick)
- Chat listener capturing messages
- HTTP client sending to backend
- Action execution in-game working
- Error handling implemented

**✅ End-to-End Flow Working:**
- Message → Plugin → Backend → Database
- Backend → Plugin → Action execution
- Response time <2s (requirement met)
- Fallback mode functional

---

## ✅ WHAT'S ALREADY COMPLETE (Week 1)

### Files Created/Modified (Week 1)

**Backend - Database Integration:**
- `ai-backend/src/db/models.py` - Fixed enum casing (lowercase)
- `ai-backend/src/db/crud.py` - All CRUD functions working
- `ai-backend/src/api/auth.py` - Real API key authentication
- `ai-backend/src/api/routes.py` - Event logging, usage tracking
- `ai-backend/src/api/config.py` - Customer configuration loading
- `ai-backend/tests/test_integration.py` - 18 integration tests (17 passing)

**Plugin - Action Execution:**
- `minecraft-plugin/src/main/java/com/aimod/plugin/actions/ActionExecutor.java` - 251 lines
- `minecraft-plugin/src/test/java/com/aimod/plugin/actions/ActionExecutorTest.java` - 395 lines, 24 tests
- `minecraft-plugin/src/main/java/com/aimod/plugin/listeners/ChatListener.java` - Updated to use ActionExecutor

**Database - Seed Data:**
- `scripts/database/seed_test_data.sql` - Fixed customer statuses, API key hashes
- Database loaded with 3 customers, 4 API keys, sample logs

**Documentation:**
- Session summaries and progress tracking maintained
- All integration points documented

### Current API Keys (Working ✅)

**Customer 1 (Starter - Active):**
```
sk_test_starter_key_12345678901234567890
```

**Customer 2 (Growth - Active):**
```
sk_test_growth_key_98765432109876543210
```

**Customer 3 (Enterprise - Active):**
```
sk_test_enterprise_key_abcdefghij1234567890
```

---

## 🚀 WEEK 2 GOALS & OBJECTIVES

### Primary Goals

1. **Replace Mock Moderation with Real Claude API**
   - Integrate Anthropic Python SDK
   - Build Claude API client with proper prompting
   - Parse JSON responses from Claude
   - Handle errors and retries
   - Track costs per request

2. **Implement Pre-Filter Engine**
   - Create local filtering system
   - Filter 90-95% of messages before LLM
   - Reduce API costs by 10-20x
   - Handle spam, caps, links, profanity

3. **Prepare RAG Knowledge Base**
   - Enable pgvector extension
   - Create embeddings for server rules
   - Implement similarity search
   - Build context injection system

4. **Optimize Cost & Performance**
   - Target: <$0.001 per moderation
   - Maintain <2s response time
   - Cache common decisions
   - Batch processing where possible

### Success Criteria

- [ ] Claude API integrated and returning real decisions
- [ ] Pre-filter catches 90%+ obvious cases
- [ ] Cost per moderation <$0.001
- [ ] Response time still <2s (p95)
- [ ] RAG embeddings generated and searchable
- [ ] 30+ new tests passing (AI, pre-filter, RAG)
- [ ] Policy engine applies automation levels
- [ ] Manual review queue functional

---

## 🔑 INTEGRATION REFERENCE DATA

### API Keys & Credentials

**Anthropic API Key (Required for Week 2):**
```
# User must provide their own Anthropic API key
# Get from: https://console.anthropic.com/
# Set as environment variable: ANTHROPIC_API_KEY=sk-ant-...
```

**PostgreSQL Database:**
```
postgresql://aimod:dev_password@localhost:5432/aimod_development
```

**Backend API:**
```
http://localhost:8000
```

### Environment Variables Needed

Create `.env` file in `ai-backend/`:
```bash
# Database
DATABASE_URL=postgresql://aimod:dev_password@localhost:5432/aimod_development

# Anthropic API
ANTHROPIC_API_KEY=sk-ant-YOUR_KEY_HERE

# Application
ENVIRONMENT=development
LOG_LEVEL=INFO
ENABLE_RATE_LIMITING=false
```

### Port Mapping

| Service | Port | Status |
|---------|------|--------|
| PostgreSQL | 5432 | Running ✅ |
| Backend API | 8000 | Running ✅ |
| pgAdmin | 5050 | Optional |

---

## 🤖 WEEK 2: PARALLEL AGENT TASKS

### Integration Strategy

Launch **4 specialized agents in parallel**:

1. **Agent 1 (AI Engineer):** Claude API integration
2. **Agent 2 (Optimization):** Pre-filter engine
3. **Agent 3 (Data Engineer):** RAG preparation
4. **Agent 4 (QA/Testing):** AI testing & validation

**Execution:** Use **single message with 4 Task tool calls** for true parallelism.

---

### AGENT 1: Claude API Integration

**Role:** AI/ML Engineer
**Duration:** 4-5 hours
**Dependencies:** Anthropic API key required

#### Tasks

**Task 1.1: Install Anthropic SDK**

```bash
cd ai-backend
pip install anthropic
pip freeze > requirements.txt
```

**Task 1.2: Create Claude API Client**

Create `ai-backend/src/ai/claude_client.py`:
```python
"""
Claude API Client for AI Moderation
Handles all interactions with Anthropic's Claude API.
"""

import os
from anthropic import Anthropic, HUMAN_PROMPT, AI_PROMPT
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class ClaudeClient:
    """Client for Claude API moderation requests."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Claude client.

        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment")

        self.client = Anthropic(api_key=self.api_key)
        self.model = "claude-3-5-sonnet-20241022"  # Latest model
        self.max_tokens = 300
        self.temperature = 0.3  # Lower for consistent moderation

    def moderate_message(
        self,
        message: str,
        server_rules: str,
        player_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Moderate a chat message using Claude.

        Args:
            message: The chat message to moderate
            server_rules: Server-specific rules
            player_context: Player history/context

        Returns:
            dict: Moderation decision with action, severity, confidence, reasoning
        """
        try:
            # Build prompt with context
            prompt = self._build_moderation_prompt(
                message, server_rules, player_context
            )

            # Call Claude API
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system="You are a Minecraft server chat moderator. Analyze messages and return JSON.",
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Parse response
            decision = self._parse_claude_response(response)

            # Log cost
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            cost = self._calculate_cost(input_tokens, output_tokens)

            decision["cost_usd"] = cost
            decision["tokens_used"] = {
                "input": input_tokens,
                "output": output_tokens
            }

            logger.info(
                f"Claude moderation: action={decision['action']}, "
                f"cost=${cost:.6f}"
            )

            return decision

        except Exception as e:
            logger.error(f"Claude API error: {e}")
            raise

    def _build_moderation_prompt(
        self,
        message: str,
        server_rules: str,
        player_context: Optional[Dict[str, Any]]
    ) -> str:
        """Build the moderation prompt for Claude."""

        context_info = ""
        if player_context:
            context_info = f"""

Player History:
- Total messages: {player_context.get('total_messages', 0)}
- Previous warnings: {player_context.get('warnings_count', 0)}
- Previous mutes: {player_context.get('mutes_count', 0)}
- Previous kicks: {player_context.get('kicks_count', 0)}
"""

        prompt = f"""Moderate this Minecraft server chat message according to the server rules.

Server Rules:
{server_rules}
{context_info}

Message to moderate: "{message}"

Analyze the message and respond with ONLY a JSON object (no other text) with this exact structure:
{{
  "action": "none" | "warn" | "mute" | "kick" | "ban",
  "category": "clean" | "spam" | "profanity" | "harassment" | "hate_speech" | "advertising" | "other",
  "severity": 1-10 (1=harmless, 10=severe),
  "confidence": 0.0-1.0 (how certain you are),
  "reasoning": "Brief explanation of your decision"
}}

Consider:
- "none" for acceptable messages
- "warn" for minor violations
- "mute" for spam or moderate violations
- "kick" for serious violations
- "ban" for severe hate speech or extreme violations

Be strict but fair. Consider the player's history when making decisions."""

        return prompt

    def _parse_claude_response(self, response) -> Dict[str, Any]:
        """Parse Claude's response into moderation decision."""
        import json

        content = response.content[0].text

        try:
            # Extract JSON from response
            # Claude might include markdown code blocks
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0].strip()
            else:
                json_str = content.strip()

            decision = json.loads(json_str)

            # Validate required fields
            required = ["action", "category", "severity", "confidence", "reasoning"]
            for field in required:
                if field not in decision:
                    raise ValueError(f"Missing required field: {field}")

            # Validate values
            if decision["action"] not in ["none", "warn", "mute", "kick", "ban"]:
                raise ValueError(f"Invalid action: {decision['action']}")

            if not (1 <= decision["severity"] <= 10):
                raise ValueError(f"Invalid severity: {decision['severity']}")

            if not (0.0 <= decision["confidence"] <= 1.0):
                raise ValueError(f"Invalid confidence: {decision['confidence']}")

            return decision

        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"Failed to parse Claude response: {e}")
            logger.error(f"Response content: {content}")

            # Return safe default
            return {
                "action": "none",
                "category": "other",
                "severity": 1,
                "confidence": 0.0,
                "reasoning": f"Failed to parse AI response: {str(e)}"
            }

    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """
        Calculate cost of Claude API call.

        Pricing for claude-3-5-sonnet-20241022:
        - Input: $3.00 / 1M tokens
        - Output: $15.00 / 1M tokens
        """
        input_cost = (input_tokens / 1_000_000) * 3.00
        output_cost = (output_tokens / 1_000_000) * 15.00
        return input_cost + output_cost
```

**Task 1.3: Update Routes to Use Claude**

Update `ai-backend/src/api/routes.py`:
```python
from src.ai.claude_client import ClaudeClient
from src.db.crud import get_customer_config, get_player_history

# Initialize Claude client
claude_client = ClaudeClient()

@app.post("/v1/moderate")
async def moderate_message(
    request: ModerationRequest,
    auth: dict = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Moderate a message using Claude AI."""

    # Get customer configuration
    config = get_customer_config(db, auth["customer_id"])
    server_rules = config.server_rules if config else "Be respectful."

    # Get player context
    player_context = None
    if request.player:
        history = get_player_history(db, auth["customer_id"], request.player.uuid)
        if history:
            player_context = {
                "total_messages": history.total_messages,
                "warnings_count": history.warnings_count,
                "mutes_count": history.mutes_count,
                "kicks_count": history.kicks_count
            }

    # Call Claude for moderation (replacing mock)
    decision = claude_client.moderate_message(
        message=request.message,
        server_rules=server_rules,
        player_context=player_context
    )

    # Log to database
    create_moderation_log(
        db=db,
        customer_id=auth["customer_id"],
        player_uuid=request.player.uuid,
        player_name=request.player.name,
        message=request.message,
        ai_category=decision["category"],
        ai_severity=decision["severity"],
        ai_confidence=decision["confidence"],
        ai_reasoning=decision["reasoning"],
        recommended_action=decision["action"],
        final_action=decision["action"],
        llm_cost_usd=decision.get("cost_usd", 0.0),
        # ... other fields
    )

    # Return response
    return ModerationResponse(
        action=decision["action"],
        category=decision["category"],
        severity=decision["severity"],
        confidence=decision["confidence"],
        reasoning=decision["reasoning"],
        # ... other fields
    )
```

**Task 1.4: Write Claude Client Tests**

Create `ai-backend/tests/test_claude_client.py`:
```python
"""Tests for Claude API client."""

import pytest
from src.ai.claude_client import ClaudeClient


@pytest.fixture
def claude_client():
    """Create Claude client for testing."""
    # Note: Tests will be skipped if ANTHROPIC_API_KEY not set
    try:
        return ClaudeClient()
    except ValueError:
        pytest.skip("ANTHROPIC_API_KEY not set")


def test_claude_client_initialization(claude_client):
    """Test that Claude client initializes correctly."""
    assert claude_client.client is not None
    assert claude_client.model == "claude-3-5-sonnet-20241022"


def test_moderate_clean_message(claude_client):
    """Test moderating a clean, acceptable message."""
    decision = claude_client.moderate_message(
        message="Hey everyone, good morning!",
        server_rules="Be respectful and friendly."
    )

    assert decision["action"] == "none"
    assert decision["severity"] <= 3
    assert decision["confidence"] > 0.7


def test_moderate_spam_message(claude_client):
    """Test moderating obvious spam."""
    decision = claude_client.moderate_message(
        message="FREE DIAMONDS!!! CLICK HERE NOW!!! FREE MONEY!!!",
        server_rules="No spam or advertising."
    )

    assert decision["action"] in ["warn", "mute", "kick"]
    assert decision["severity"] >= 5
    assert decision["category"] in ["spam", "advertising"]


def test_moderate_toxic_message(claude_client):
    """Test moderating toxic language."""
    decision = claude_client.moderate_message(
        message="You are trash, go die noob",
        server_rules="No harassment or toxicity."
    )

    assert decision["action"] in ["warn", "mute", "kick"]
    assert decision["severity"] >= 6
    assert decision["category"] in ["harassment", "profanity"]


def test_cost_calculation(claude_client):
    """Test that cost is calculated and tracked."""
    decision = claude_client.moderate_message(
        message="test",
        server_rules="test rules"
    )

    assert "cost_usd" in decision
    assert decision["cost_usd"] > 0
    assert decision["cost_usd"] < 0.01  # Should be very cheap


def test_player_context_consideration(claude_client):
    """Test that player history affects decisions."""
    # Player with clean history
    decision_clean = claude_client.moderate_message(
        message="Borderline comment",
        server_rules="Be nice.",
        player_context={
            "total_messages": 100,
            "warnings_count": 0,
            "mutes_count": 0,
            "kicks_count": 0
        }
    )

    # Same message, player with violations
    decision_repeat = claude_client.moderate_message(
        message="Borderline comment",
        server_rules="Be nice.",
        player_context={
            "total_messages": 50,
            "warnings_count": 5,
            "mutes_count": 2,
            "kicks_count": 1
        }
    )

    # Repeat offender should get harsher treatment
    assert decision_repeat["severity"] >= decision_clean["severity"]
```

#### Deliverables

- ✅ Anthropic SDK installed
- ✅ ClaudeClient class implemented
- ✅ Prompt engineering for moderation
- ✅ JSON response parsing
- ✅ Cost tracking per request
- ✅ Error handling and retries
- ✅ Routes updated to use Claude
- ✅ Tests for Claude client
- ✅ Real AI decisions working E2E

#### Success Criteria

- Claude API returns valid moderation decisions
- JSON parsing works reliably
- Cost per request tracked accurately
- Response time <2s maintained
- Tests passing for Claude integration
- Mock moderation completely replaced

---

### AGENT 2: Pre-Filter Engine

**Role:** Optimization Engineer
**Duration:** 3-4 hours
**Dependencies:** None (can run in parallel with Agent 1)

#### Tasks

**Task 2.1: Design Pre-Filter System**

Create `ai-backend/src/ai/prefilter.py`:
```python
"""
Pre-filter engine to catch obvious violations before LLM.
Reduces API costs by 90-95% by handling clear cases locally.
"""

import re
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class PreFilter:
    """Local pre-filter for obvious moderation cases."""

    def __init__(self):
        """Initialize pre-filter with rules."""

        # Spam patterns
        self.spam_patterns = [
            r"(free|join|click|visit).{0,20}(discord\.gg|bit\.ly)",
            r"(!!!\s*){3,}",  # Excessive exclamation marks
            r"(\$|money|cash).{0,30}(free|giveaway)",
        ]

        # Excessive caps threshold
        self.max_caps_percentage = 70

        # Known profanity (partial list - expand as needed)
        self.profanity_list = {
            "badword1", "badword2", # Add actual profanity
            # Intentionally minimal - focus on clear violations
        }

        # URL patterns
        self.url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        )

    def check_message(
        self,
        message: str,
        config: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Check if message can be handled by pre-filter.

        Args:
            message: Chat message to check
            config: Customer configuration

        Returns:
            dict: Pre-filter decision if applicable, None if needs LLM
        """

        # 1. Check for obvious spam
        spam_result = self._check_spam(message)
        if spam_result:
            return spam_result

        # 2. Check excessive caps
        caps_result = self._check_caps(message, config)
        if caps_result:
            return caps_result

        # 3. Check for URLs (if enabled)
        if config and config.get("block_urls", True):
            url_result = self._check_urls(message)
            if url_result:
                return url_result

        # 4. Check profanity
        profanity_result = self._check_profanity(message)
        if profanity_result:
            return profanity_result

        # 5. Check custom blocked words
        if config and config.get("custom_blocked_words"):
            custom_result = self._check_custom_words(
                message, config["custom_blocked_words"]
            )
            if custom_result:
                return custom_result

        # No pre-filter match - send to LLM
        return None

    def _check_spam(self, message: str) -> Optional[Dict[str, Any]]:
        """Check for spam patterns."""
        for pattern in self.spam_patterns:
            if re.search(pattern, message, re.IGNORECASE):
                logger.info(f"Pre-filter: Spam detected (pattern: {pattern[:30]})")
                return {
                    "action": "mute",
                    "category": "spam",
                    "severity": 7,
                    "confidence": 0.95,
                    "reasoning": "Automatic spam detection (advertising/giveaway pattern)",
                    "filtered_pre_llm": True
                }
        return None

    def _check_caps(
        self,
        message: str,
        config: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Check for excessive capital letters."""
        if len(message) < 10:
            return None  # Too short to judge

        caps_count = sum(1 for c in message if c.isupper())
        total_letters = sum(1 for c in message if c.isalpha())

        if total_letters == 0:
            return None

        caps_percentage = (caps_count / total_letters) * 100

        threshold = config.get("max_caps_percentage", 70) if config else 70

        if caps_percentage > threshold:
            logger.info(f"Pre-filter: Excessive caps ({caps_percentage:.0f}%)")
            return {
                "action": "warn",
                "category": "spam",
                "severity": 4,
                "confidence": 0.90,
                "reasoning": f"Excessive caps ({caps_percentage:.0f}% > {threshold}%)",
                "filtered_pre_llm": True
            }

        return None

    def _check_urls(self, message: str) -> Optional[Dict[str, Any]]:
        """Check for URLs."""
        if self.url_pattern.search(message):
            logger.info("Pre-filter: URL detected")
            return {
                "action": "warn",
                "category": "advertising",
                "severity": 5,
                "confidence": 0.92,
                "reasoning": "URLs not allowed in chat",
                "filtered_pre_llm": True
            }
        return None

    def _check_profanity(self, message: str) -> Optional[Dict[str, Any]]:
        """Check for known profanity."""
        message_lower = message.lower()

        for word in self.profanity_list:
            if word in message_lower:
                logger.info(f"Pre-filter: Profanity detected")
                return {
                    "action": "warn",
                    "category": "profanity",
                    "severity": 6,
                    "confidence": 0.95,
                    "reasoning": "Profanity detected",
                    "filtered_pre_llm": True
                }

        return None

    def _check_custom_words(
        self,
        message: str,
        blocked_words: list
    ) -> Optional[Dict[str, Any]]:
        """Check for custom blocked words."""
        message_lower = message.lower()

        for word in blocked_words:
            if word.lower() in message_lower:
                logger.info(f"Pre-filter: Custom blocked word detected")
                return {
                    "action": "warn",
                    "category": "other",
                    "severity": 5,
                    "confidence": 0.93,
                    "reasoning": f"Blocked word detected: {word}",
                    "filtered_pre_llm": True
                }

        return None
```

**Task 2.2: Integrate Pre-Filter into Routes**

Update `ai-backend/src/api/routes.py`:
```python
from src.ai.prefilter import PreFilter

# Initialize pre-filter
pre_filter = PreFilter()

@app.post("/v1/moderate")
async def moderate_message(...):
    """Moderate with pre-filter first, then Claude if needed."""

    # Get customer config
    config = get_customer_config(db, auth["customer_id"])
    pre_filter_config = config.pre_filter_config if config else {}

    # Try pre-filter first
    decision = pre_filter.check_message(request.message, pre_filter_config)

    if decision:
        # Pre-filter handled it - no LLM call needed
        logger.info("Message handled by pre-filter")
        cost = 0.0
        filtered_pre_llm = True
    else:
        # Send to Claude for AI analysis
        logger.info("Sending to Claude (passed pre-filter)")
        decision = claude_client.moderate_message(...)
        cost = decision.get("cost_usd", 0.0)
        filtered_pre_llm = False
        decision["filtered_pre_llm"] = False

    # Log event
    create_moderation_log(
        ...,
        filtered_pre_llm=filtered_pre_llm,
        llm_cost_usd=cost
    )

    # Return decision
    return ModerationResponse(...)
```

**Task 2.3: Write Pre-Filter Tests**

Create `ai-backend/tests/test_prefilter.py`:
```python
"""Tests for pre-filter engine."""

import pytest
from src.ai.prefilter import PreFilter


@pytest.fixture
def prefilter():
    """Create pre-filter instance."""
    return PreFilter()


def test_clean_message_passes(prefilter):
    """Test that clean messages are not filtered."""
    result = prefilter.check_message("Hello everyone, how are you?")
    assert result is None  # Should pass to LLM


def test_spam_pattern_detected(prefilter):
    """Test spam pattern detection."""
    result = prefilter.check_message("FREE DIAMONDS!!! Join discord.gg/spam")

    assert result is not None
    assert result["action"] in ["warn", "mute"]
    assert result["category"] == "spam"
    assert result["filtered_pre_llm"] is True


def test_excessive_caps_detected(prefilter):
    """Test excessive caps detection."""
    result = prefilter.check_message("WHY IS EVERYTHING SO LAGGY RIGHT NOW")

    assert result is not None
    assert result["action"] == "warn"
    assert "caps" in result["reasoning"].lower()


def test_url_detected(prefilter):
    """Test URL detection."""
    result = prefilter.check_message("Check out my website http://example.com")

    assert result is not None
    assert result["category"] == "advertising"
    assert result["filtered_pre_llm"] is True


def test_custom_blocked_words(prefilter):
    """Test custom blocked words."""
    config = {"custom_blocked_words": ["blockedword", "another"]}
    result = prefilter.check_message("This has blockedword in it", config)

    assert result is not None
    assert result["action"] == "warn"


def test_short_messages_not_flagged_for_caps(prefilter):
    """Test that short messages don't trigger caps filter."""
    result = prefilter.check_message("LOL")
    assert result is None  # Too short


def test_prefilter_metrics():
    """Test that we can track pre-filter effectiveness."""
    pf = PreFilter()

    test_messages = [
        ("Hello world", None),  # Clean
        ("FREE MONEY!!!", "spam"),  # Spam
        ("CAPS LOCK STUCK", "caps"),  # Caps
        ("Visit example.com", "url"),  # URL
        ("Nice game today", None),  # Clean
    ]

    filtered_count = 0
    for message, expected_category in test_messages:
        result = pf.check_message(message)
        if result:
            filtered_count += 1

    # Should filter 60% in this example (3/5)
    filter_rate = (filtered_count / len(test_messages)) * 100
    assert filter_rate >= 50  # At least 50% filtered
```

**Task 2.4: Measure Pre-Filter Effectiveness**

Create script to measure pre-filter performance:
```python
"""
Measure pre-filter effectiveness against sample data.
Target: 90-95% of messages handled without LLM.
"""

from src.ai.prefilter import PreFilter

prefilter = PreFilter()

# Sample messages (mix of clean and violations)
test_set = [
    # Add 100+ test messages
    # ...
]

filtered = sum(1 for msg in test_set if prefilter.check_message(msg))
filter_rate = (filtered / len(test_set)) * 100

print(f"Pre-filter rate: {filter_rate:.1f}%")
print(f"LLM calls saved: {filtered}/{len(test_set)}")
```

#### Deliverables

- ✅ PreFilter class implemented
- ✅ Spam pattern detection
- ✅ Caps lock detection
- ✅ URL blocking
- ✅ Custom word blocking
- ✅ Integration with routes
- ✅ Pre-filter tests passing
- ✅ 90%+ filter rate achieved

#### Success Criteria

- Pre-filter catches 90%+ obvious cases
- Response time <1s for pre-filtered messages
- LLM API calls reduced by 10-20x
- No false positives on clean messages
- All pre-filter tests passing

---

### AGENT 3: RAG Knowledge Base Preparation

**Role:** Data Engineer
**Duration:** 3-4 hours
**Dependencies:** PostgreSQL running

#### Tasks

**Task 3.1: Enable pgvector Extension**

```sql
-- Connect to database
docker exec -it aimod_postgres psql -U aimod -d aimod_development

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Verify
\dx vector
```

**Task 3.2: Update RAG Embeddings Schema**

Update `rag_embeddings` table to use vector type:
```sql
-- Modify table to use proper vector type
ALTER TABLE rag_embeddings
  ALTER COLUMN embedding TYPE vector(1536);

-- Create vector index for fast similarity search
CREATE INDEX ON rag_embeddings USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);
```

**Task 3.3: Create RAG Embedding Generator**

Create `ai-backend/src/ai/rag_embeddings.py`:
```python
"""
RAG embedding generation for knowledge base.
Uses OpenAI's text-embedding-3-small model.
"""

import openai
import os
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from src.db.models import RagEmbedding

# Initialize OpenAI client
openai.api_key = os.getenv("OPENAI_API_KEY")


def generate_embedding(text: str) -> List[float]:
    """Generate embedding for text using OpenAI."""
    response = openai.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return response.data[0].embedding


def create_rule_embedding(
    db: Session,
    content_text: str,
    content_type: str = "server_rule",
    metadata: Dict[str, Any] = None
) -> RagEmbedding:
    """Create and store an embedding for server rules."""

    # Generate embedding
    embedding_vector = generate_embedding(content_text)

    # Create database record
    embedding = RagEmbedding(
        content_type=content_type,
        content_text=content_text,
        embedding=embedding_vector,
        metadata_json=metadata or {},
        is_active=True
    )

    db.add(embedding)
    db.commit()
    db.refresh(embedding)

    return embedding


def search_similar_rules(
    db: Session,
    query: str,
    limit: int = 5
) -> List[RagEmbedding]:
    """Search for similar rules using vector similarity."""

    # Generate query embedding
    query_embedding = generate_embedding(query)

    # Perform similarity search
    results = db.execute(
        """
        SELECT *,
               embedding <=> %s::vector AS distance
        FROM rag_embeddings
        WHERE is_active = true
        ORDER BY distance
        LIMIT %s
        """,
        (query_embedding, limit)
    ).fetchall()

    return results
```

**Task 3.4: Populate Knowledge Base**

Create script to populate embeddings:
```python
"""Populate RAG knowledge base with server rules and examples."""

from src.db.database import get_db
from src.ai.rag_embeddings import create_rule_embedding

db = next(get_db())

# Example server rules to embed
rules = [
    "No advertising other servers or Discord servers",
    "No spamming or excessive caps lock",
    "Be respectful to all players - no harassment",
    "No hate speech or discriminatory language",
    "No sharing personal information",
    # ... add more
]

# Example violations and appropriate responses
examples = [
    {
        "content": "Player said 'JOIN MY SERVER' - this is advertising",
        "metadata": {"action": "warn", "category": "advertising"}
    },
    # ... add more examples
]

for rule in rules:
    create_rule_embedding(db, rule, "server_rule")

for example in examples:
    create_rule_embedding(
        db,
        example["content"],
        "moderation_example",
        example["metadata"]
    )

print(f"Created {len(rules) + len(examples)} embeddings")
```

**Task 3.5: Integrate RAG with Claude**

Update Claude prompt to include relevant rules:
```python
def _build_moderation_prompt_with_rag(
    self,
    message: str,
    server_rules: str,
    player_context: Optional[Dict[str, Any]],
    db: Session
) -> str:
    """Build prompt with RAG-enhanced context."""

    # Search for similar rules/examples
    from src.ai.rag_embeddings import search_similar_rules
    similar = search_similar_rules(db, message, limit=3)

    rag_context = "\n".join([
        f"- {r.content_text}"
        for r in similar
    ])

    prompt = f"""... (existing prompt)

Relevant examples from knowledge base:
{rag_context}

... (rest of prompt)
"""
    return prompt
```

#### Deliverables

- ✅ pgvector extension enabled
- ✅ RAG schema updated with vector type
- ✅ Embedding generation working
- ✅ Knowledge base populated (50+ rules/examples)
- ✅ Similarity search functional
- ✅ RAG integrated with Claude prompts

#### Success Criteria

- Vector similarity search working
- <100ms for similarity queries
- Relevant rules retrieved for messages
- 50+ embeddings in knowledge base
- RAG enhances Claude decisions

---

### AGENT 4: AI Testing & Validation

**Role:** QA Engineer
**Duration:** 3-4 hours
**Dependencies:** Agents 1, 2, 3 mostly complete

#### Tasks

**Task 4.1: Create AI Test Suite**

Create `ai-backend/tests/test_ai_integration.py`:
```python
"""Integration tests for AI moderation."""

import pytest
from src.ai.claude_client import ClaudeClient
from src.ai.prefilter import PreFilter


class TestAIModerationPipeline:
    """Test complete AI moderation pipeline."""

    def test_prefilter_blocks_spam_before_llm(self):
        """Verify pre-filter catches spam without LLM call."""
        pf = PreFilter()

        spam = "FREE DIAMONDS!!! discord.gg/spam"
        result = pf.check_message(spam)

        assert result is not None
        assert result["filtered_pre_llm"] is True
        assert result["action"] in ["mute", "kick"]

    def test_clean_message_reaches_claude(self, claude_client):
        """Verify clean messages are sent to Claude."""
        pf = PreFilter()

        clean = "Hey everyone, gg!"
        pf_result = pf.check_message(clean)

        # Should pass pre-filter
        assert pf_result is None

        # Should get Claude decision
        claude_result = claude_client.moderate_message(clean, "Be nice.")
        assert claude_result["action"] == "none"
        assert claude_result["severity"] <= 3

    def test_cost_under_target(self, claude_client):
        """Verify cost per moderation is under $0.001."""
        decision = claude_client.moderate_message(
            "test message",
            "server rules"
        )

        assert decision["cost_usd"] < 0.001

    def test_response_time_under_2s(self, claude_client):
        """Verify Claude responds within 2 seconds."""
        import time

        start = time.time()
        decision = claude_client.moderate_message("test", "rules")
        duration = time.time() - start

        assert duration < 2.0


class TestPreFilterEffectiveness:
    """Test pre-filter performance."""

    def test_spam_filter_rate(self, prefilter):
        """Test that 90%+ spam is caught by pre-filter."""
        spam_messages = [
            "FREE MONEY!!!",
            "JOIN discord.gg/spam",
            "Click here for FREE stuff!!!",
            # ... 100+ spam examples
        ]

        filtered = sum(1 for msg in spam_messages
                      if prefilter.check_message(msg))

        filter_rate = (filtered / len(spam_messages)) * 100
        assert filter_rate >= 90


class TestRAGKnowledgeBase:
    """Test RAG embedding system."""

    def test_similarity_search_returns_relevant_rules(self, db_session):
        """Test that similar rules are found."""
        from src.ai.rag_embeddings import search_similar_rules

        query = "Someone is advertising their server"
        results = search_similar_rules(db_session, query, limit=3)

        assert len(results) > 0
        # Check that results contain advertising-related rules
```

**Task 4.2: Create Cost Tracking Dashboard**

Create script to track and report costs:
```python
"""Cost tracking for AI moderation."""

from src.db.database import get_db
from sqlalchemy import func
from src.db.models import ModerationLog

db = next(get_db())

# Query cost metrics
total_logs = db.query(func.count(ModerationLog.id)).scalar()
filtered_pre_llm = db.query(func.count(ModerationLog.id))\
    .filter(ModerationLog.filtered_pre_llm == True).scalar()
llm_calls = total_logs - filtered_pre_llm

total_cost = db.query(func.sum(ModerationLog.llm_cost_usd)).scalar() or 0
avg_cost = total_cost / llm_calls if llm_calls > 0 else 0

print(f"""
AI Moderation Cost Report
=========================
Total Messages: {total_logs}
Pre-filtered: {filtered_pre_llm} ({filtered_pre_llm/total_logs*100:.1f}%)
LLM Calls: {llm_calls} ({llm_calls/total_logs*100:.1f}%)

Total Cost: ${total_cost:.4f}
Average Cost per LLM Call: ${avg_cost:.6f}
Average Cost per Message: ${total_cost/total_logs:.6f}

Target: <$0.001 per message
Status: {"✅ PASS" if total_cost/total_logs < 0.001 else "❌ FAIL"}
""")
```

**Task 4.3: Validate Automation Levels**

Test that policy engine respects automation levels:
```python
"""Test automation level policies."""

def test_alert_only_mode_no_actions():
    """Test that alert_only doesn't auto-execute actions."""
    # Set customer to alert_only
    # Send message that would normally trigger action
    # Verify action is "none" but alert is sent


def test_auto_warn_executes_warnings():
    """Test that auto_warn level executes warn actions."""
    # Set to auto_warn
    # Send message deserving warning
    # Verify warn action executed


def test_full_auto_executes_all_actions():
    """Test that full_auto executes all actions."""
    # Set to full_auto
    # Send messages deserving various actions
    # Verify all actions execute
```

#### Deliverables

- ✅ AI integration test suite
- ✅ Pre-filter effectiveness tests
- ✅ RAG search tests
- ✅ Cost tracking dashboard
- ✅ Automation level tests
- ✅ Performance benchmarks
- ✅ 30+ new tests passing

#### Success Criteria

- All AI tests passing
- Pre-filter effectiveness >90%
- Cost per message <$0.001
- Response time <2s maintained
- RAG retrieving relevant rules
- Automation levels working correctly

---

## ✅ WEEK 2 SUCCESS CRITERIA

Check all boxes before marking Week 2 complete:

### AI Integration
- [ ] Anthropic SDK installed and configured
- [ ] ClaudeClient class implemented and tested
- [ ] Real AI moderation replacing mock
- [ ] JSON parsing working reliably
- [ ] Cost tracking per request functional
- [ ] Error handling and retries working
- [ ] Response time <2s maintained

### Pre-Filter System
- [ ] PreFilter class implemented
- [ ] Spam detection working (90%+ catch rate)
- [ ] Caps lock detection working
- [ ] URL blocking working
- [ ] Custom blocked words working
- [ ] Pre-filter integrated with routes
- [ ] Filter rate >90% achieved

### RAG Knowledge Base
- [ ] pgvector extension enabled
- [ ] Embedding generation working
- [ ] 50+ rules/examples embedded
- [ ] Similarity search functional (<100ms)
- [ ] RAG integrated with Claude prompts
- [ ] Relevant rules retrieved correctly

### Cost & Performance
- [ ] Cost per moderation <$0.001
- [ ] Pre-filter saves 90%+ LLM calls
- [ ] Response time <2s (p95)
- [ ] Cost tracking dashboard created
- [ ] Performance metrics tracked

### Quality & Testing
- [ ] 30+ new AI tests written
- [ ] All tests passing (125+ total)
- [ ] Code documented (docstrings)
- [ ] PROGRESS_TRACKER.md updated
- [ ] No critical bugs

---

## 🔮 WEEK 3 PREVIEW

Once Week 2 is complete, Week 3 focuses on **advanced features** and **production readiness**:

### Core Tasks

**Advanced Moderation Features:**
- Context-aware decisions (recent messages)
- Player reputation system
- Escalation policies (repeat offenders)
- Appeal system
- Admin dashboard for manual review

**Production Optimization:**
- Caching layer (Redis)
- Rate limiting
- Load testing
- Error recovery
- Monitoring & alerting

**Minecraft Plugin Enhancements:**
- Real mute integration (LiteBans)
- In-game admin commands
- Player notifications
- Action history viewing
- Configuration hot-reload

**Dashboard Development:**
- Web dashboard (React + FastAPI)
- Real-time moderation feed
- Analytics and charts
- Configuration management
- Manual review queue

---

## 🛠️ TROUBLESHOOTING GUIDE

### Anthropic API Issues

**Problem:** API key not working
**Solution:**
```bash
# Verify key is set
echo $ANTHROPIC_API_KEY

# Test with curl
curl https://api.anthropic.com/v1/messages \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "content-type: application/json" \
  -d '{"model":"claude-3-5-sonnet-20241022","max_tokens":100,"messages":[{"role":"user","content":"test"}]}'
```

**Problem:** Cost too high
**Solution:** Increase pre-filter aggressiveness, reduce max_tokens, cache common responses

### Pre-Filter Issues

**Problem:** Too many false positives
**Solution:** Adjust thresholds (caps percentage, pattern sensitivity)

**Problem:** Filter rate too low (<90%)
**Solution:** Add more spam patterns, profanity words, review filtered vs. LLM decisions

### RAG Issues

**Problem:** pgvector extension won't install
**Solution:**
```bash
# Check PostgreSQL version (need 11+)
docker exec -it aimod_postgres psql -U aimod -c "SELECT version();"

# Install extension
docker exec -it aimod_postgres apt-get update
docker exec -it aimod_postgres apt-get install postgresql-15-pgvector
```

**Problem:** Similarity search too slow
**Solution:** Create IVFFlat index, adjust lists parameter, use HNSW index instead

---

## 📝 EXECUTION INSTRUCTIONS

### Starting This Session

1. **Verify Week 1 Complete**
   ```bash
   # Check tests passing
   cd ai-backend
   pytest tests/test_integration.py -v

   # Should show 17 passed, 1 skipped
   ```

2. **Set Up Environment Variables**
   ```bash
   # Create .env file
   echo "ANTHROPIC_API_KEY=sk-ant-YOUR_KEY_HERE" >> .env
   echo "OPENAI_API_KEY=sk-YOUR_KEY_HERE" >> .env
   ```

3. **Launch Parallel Agents**
   ```
   I will launch 4 agents in parallel:
   - Agent 1: Claude API integration
   - Agent 2: Pre-filter engine
   - Agent 3: RAG preparation
   - Agent 4: AI testing

   *Sends 4 Task tool calls in one message*
   ```

### During Development

1. **Use TodoWrite Actively** - Track each agent's progress
2. **Test Continuously** - Run tests after each change
3. **Monitor Costs** - Track API usage and costs
4. **Update Documentation** - Keep PROGRESS_TRACKER.md current

### Ending This Session

1. **Update PROGRESS_TRACKER.md** with Week 2 summary
2. **Verify all Week 2 success criteria**
3. **Run full test suite** (should be 125+ passing)
4. **Commit code** with detailed message
5. **Prepare for Week 3**

---

## 📚 QUICK REFERENCE

### Key File Paths

**New Files (Week 2):**
- `ai-backend/src/ai/claude_client.py` - Claude API integration
- `ai-backend/src/ai/prefilter.py` - Pre-filter engine
- `ai-backend/src/ai/rag_embeddings.py` - RAG embeddings
- `ai-backend/tests/test_claude_client.py` - Claude tests
- `ai-backend/tests/test_prefilter.py` - Pre-filter tests
- `ai-backend/tests/test_ai_integration.py` - AI integration tests

**Modified Files:**
- `ai-backend/src/api/routes.py` - Integrate AI components
- `ai-backend/requirements.txt` - Add anthropic, openai
- `.env` - Add API keys

### Essential Commands

**Test AI Components:**
```bash
# Test Claude client (requires API key)
pytest tests/test_claude_client.py -v

# Test pre-filter
pytest tests/test_prefilter.py -v

# Test AI integration
pytest tests/test_ai_integration.py -v

# Run all tests
pytest tests/ -v
```

**Cost Tracking:**
```bash
# View cost report
python scripts/cost_report.py

# Query costs from DB
docker exec -it aimod_postgres psql -U aimod -d aimod_development \
  -c "SELECT SUM(llm_cost_usd) as total_cost, COUNT(*) as llm_calls FROM moderation_logs WHERE llm_cost_usd IS NOT NULL;"
```

**RAG Management:**
```bash
# Populate embeddings
python scripts/populate_rag.py

# Test similarity search
python scripts/test_rag_search.py
```

---

## 🎬 READY TO START

You are now fully contextualized to complete **Week 2: Claude API Integration**.

**Your first action should be:**

1. Verify Anthropic API key is available
2. Launch 4 parallel agents
3. Implement Claude integration
4. Build pre-filter engine
5. Set up RAG knowledge base
6. Validate with comprehensive tests

**Remember:**
- ✅ Maximum parallelization
- ✅ Cost tracking throughout
- ✅ Continuous testing
- ✅ Target <$0.001 per moderation
- ✅ Focus on quality AI decisions

---

**Let's integrate real AI and achieve production-quality moderation!** 🚀

---

**END OF META-PROMPT**

*Use this prompt to continue development from Week 1 completion.*
*Previous session: Week 1 Integration Complete*
*Progress tracker: PROGRESS_TRACKER.md*
*Next phase: Week 3 (Advanced Features & Production)*
