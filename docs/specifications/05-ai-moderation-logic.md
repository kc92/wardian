# AI & Moderation Logic Specification
## AI Game Moderator SAAS Platform

---

**Document Version:** 1.0.0
**Status:** Draft
**Created:** October 24, 2025

---

## 1. Executive Summary

This document defines the AI-powered moderation logic, including pre-filtering strategies, Claude API integration, prompt engineering, policy enforcement, and the RAG knowledge system.

---

## 2. Moderation Pipeline

### 2.1 Complete Flow

```mermaid
flowchart TD
    Start([Chat Message]) --> PreFilter{Pre-Filter<br/>Check}

    PreFilter -->|Clear Violation| LocalAction[Execute Action<br/>Skip AI]
    PreFilter -->|Unclear| BuildContext[Build Context]

    BuildContext --> RAG[Retrieve RAG<br/>Knowledge]
    RAG --> BuildPrompt[Build Claude<br/>Prompt]
    BuildPrompt --> CallClaude[Call Claude API]
    CallClaude --> ParseResponse[Parse Response]

    LocalAction --> Log[Log Event]
    ParseResponse --> PolicyEngine{Policy<br/>Engine}

    PolicyEngine --> Confidence{Confidence<br/>≥ Threshold?}
    Confidence -->|No| Queue[Queue for<br/>Manual Review]
    Confidence -->|Yes| AutoLevel{Automation<br/>Level Check}

    Queue --> Log
    AutoLevel --> FinalAction[Determine<br/>Final Action]
    FinalAction --> Log

    Log --> TrackUsage[Track Usage]
    TrackUsage --> End([End])

    style PreFilter fill:#ffe1e1
    style CallClaude fill:#f0e1ff
    style PolicyEngine fill:#fff4e1
    style Log fill:#e1ffe1
```

---

## 3. Pre-Filter Engine

### 3.1 Purpose

Filter 90-95% of messages locally to minimize LLM API costs while maintaining accuracy.

### 3.2 Pre-Filter Rules

```python
class PreFilter:
    def check(self, message: str, player_context: dict) -> FilterResult:
        # Rule 1: Spam Detection
        if self.is_spam(message):
            return FilterResult(
                action="mute",
                category="spam",
                severity=6,
                confidence=1.0,
                reasoning="Repeated characters or flooding detected",
                skip_llm=True
            )

        # Rule 2: ALL CAPS
        if self.is_all_caps(message) and len(message) > 10:
            return FilterResult(
                action="warn",
                category="spam",
                severity=3,
                confidence=0.95,
                reasoning="Excessive caps usage",
                skip_llm=True
            )

        # Rule 3: URL/Link Detection
        if self.contains_url(message) and not self.is_whitelisted_url(message):
            return FilterResult(
                action="warn",
                category="advertising",
                severity=5,
                confidence=0.9,
                reasoning="Unauthorized link detected",
                skip_llm=True
            )

        # Rule 4: Known High-Severity Patterns
        for pattern, data in self.severity_patterns.items():
            if pattern.search(message.lower()):
                # Flag for AI analysis (context matters)
                return FilterResult(
                    action=None,  # Let AI decide
                    category=data["category"],
                    severity=data["severity"],
                    confidence=0.0,
                    pre_flagged=True,
                    skip_llm=False  # Send to AI for context analysis
                )

        # Rule 5: Rate Limiting
        if self.is_rate_limited(player_context):
            return FilterResult(
                action="mute",
                category="spam",
                severity=7,
                confidence=1.0,
                reasoning=f"Exceeded {self.max_messages} messages in {self.time_window}s",
                skip_llm=True
            )

        # No clear violation - send to AI
        return FilterResult(skip_llm=False)

    def is_spam(self, message: str) -> bool:
        # Repeated characters: "aaaaaaaaaa"
        if re.search(r'(.)\1{9,}', message):
            return True

        # Repeated words: "spam spam spam"
        words = message.lower().split()
        if len(words) >= 3:
            if len(set(words)) / len(words) < 0.5:  # < 50% unique words
                return True

        return False

    def is_all_caps(self, message: str) -> bool:
        letters = [c for c in message if c.isalpha()]
        if len(letters) == 0:
            return False
        caps_percent = sum(1 for c in letters if c.isupper()) / len(letters)
        return caps_percent > 0.8  # 80%+ caps

    def contains_url(self, message: str) -> bool:
        url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
            r'|(?:[\w-]+\.)+[a-z]{2,}(?:/\S*)?'
        )
        return bool(url_pattern.search(message))
```

### 3.3 Severity Patterns

```python
severity_patterns = {
    # Self-harm (high severity)
    r'\bk+\s*y+\s*s+\b': {
        "category": "self_harm",
        "severity": 9,
        "action_suggestion": "warn"
    },
    r'\bkill\s+yourself\b': {
        "category": "self_harm",
        "severity": 10,
        "action_suggestion": "kick"
    },

    # Slurs (high severity - specific patterns redacted for documentation)
    r'\b(racial_slur_pattern)\b': {
        "category": "hate_speech",
        "severity": 10,
        "action_suggestion": "ban"
    },

    # Common toxicity (medium severity)
    r'\b(fuck|shit)\s+(you|off)\b': {
        "category": "toxicity",
        "severity": 6,
        "action_suggestion": "warn"
    },

    # Advertising (medium severity)
    r'\bdiscord\.gg\/\w+': {
        "category": "advertising",
        "severity": 5,
        "action_suggestion": "warn"
    },
}
```

---

## 4. Claude API Integration

### 4.1 Prompt Engineering

```python
def build_moderation_prompt(
    message: str,
    player_context: dict,
    server_rules: str,
    rag_knowledge: List[str]
) -> str:
    """
    Build a comprehensive prompt for Claude.
    """

    # Assemble RAG context
    rag_context = "\n".join([
        f"- {knowledge}" for knowledge in rag_knowledge
    ])

    # Build player history summary
    history_summary = f"""
Player History:
- Time on server: {player_context.get('time_on_server_minutes', 0)} minutes
- Total messages: {player_context.get('total_messages', 0)}
- Previous violations: {player_context.get('total_violations', 0)}
- Warnings: {player_context.get('warnings_count', 0)}
- Mutes: {player_context.get('mutes_count', 0)}
"""

    # Recent messages context
    recent_msgs = player_context.get('recent_messages', [])
    recent_context = "\n".join([
        f"  {i+1}. \"{msg['message']}\" ({msg['timestamp']})"
        for i, msg in enumerate(recent_msgs[-5:])  # Last 5 messages
    ])

    prompt = f"""You are an AI moderator for a game server. Your role is to analyze chat messages and determine if they violate server rules.

SERVER RULES:
{server_rules}

RELEVANT MODERATION GUIDELINES (from knowledge base):
{rag_context}

PLAYER INFORMATION:
- Player: {player_context.get('player_name', 'Unknown')}
- UUID: {player_context.get('player_uuid', 'Unknown')}

{history_summary}

RECENT MESSAGE HISTORY (last 5 messages from this player):
{recent_context}

CURRENT MESSAGE TO ANALYZE:
"{message}"

TASK:
Analyze the current message in context and determine:
1. Does this message violate any server rules?
2. What category of violation is it (if any)?
3. How severe is the violation (1-10 scale)?
4. What action should be taken?
5. How confident are you in this assessment?

IMPORTANT CONTEXT CONSIDERATIONS:
- In gaming, some competitive trash-talk is normal ("noob", "ez", "gg")
- Intent matters: is this banter between friends or genuine harassment?
- Player history: repeat offenders should face escalated actions
- Severity should match the offense: don't over-react to minor issues
- When in doubt, prefer warnings over harsher actions

RESPOND WITH ONLY VALID JSON (no markdown, no extra text):
{{
  "violation": true or false,
  "category": "toxicity" | "spam" | "harassment" | "hate_speech" | "self_harm" | "advertising" | "explicit" | "threat" | null,
  "severity": 1-10,
  "action": "none" | "warn" | "mute" | "kick" | "ban",
  "confidence": 0.0-1.0,
  "reasoning": "Brief explanation (one sentence)"
}}"""

    return prompt
```

### 4.2 Claude API Call

```python
import anthropic

class ClaudeClient:
    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)

    async def analyze_message(
        self,
        prompt: str
    ) -> dict:
        """
        Call Claude API with the moderation prompt.
        """

        response = self.client.messages.create(
            model="claude-3-5-haiku-20241022",
            max_tokens=500,
            temperature=0.3,  # Low temperature for consistent moderation
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )

        # Parse JSON response
        content = response.content[0].text

        try:
            result = json.loads(content)
            return result
        except json.JSONDecodeError:
            # Fallback: extract JSON from markdown if needed
            json_match = re.search(r'\{[^{}]*\}', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))
            else:
                raise ValueError("Could not parse Claude response as JSON")
```

### 4.3 Response Parsing & Validation

```python
def validate_and_normalize_response(raw_response: dict) -> ModerationDecision:
    """
    Validate Claude's response and normalize to our format.
    """

    # Validate required fields
    required_fields = ["violation", "severity", "action", "confidence", "reasoning"]
    for field in required_fields:
        if field not in raw_response:
            raise ValueError(f"Missing required field: {field}")

    # Validate enums
    valid_actions = ["none", "warn", "mute", "kick", "ban"]
    if raw_response["action"] not in valid_actions:
        raise ValueError(f"Invalid action: {raw_response['action']}")

    # Validate ranges
    if not (1 <= raw_response["severity"] <= 10):
        raise ValueError(f"Severity out of range: {raw_response['severity']}")

    if not (0.0 <= raw_response["confidence"] <= 1.0):
        raise ValueError(f"Confidence out of range: {raw_response['confidence']}")

    # Create normalized response
    return ModerationDecision(
        violation=bool(raw_response["violation"]),
        category=raw_response.get("category"),
        severity=int(raw_response["severity"]),
        action=raw_response["action"],
        confidence=float(raw_response["confidence"]),
        reasoning=str(raw_response["reasoning"])
    )
```

---

## 5. RAG Knowledge System

### 5.1 RAG Architecture

```python
class RAGRetriever:
    def __init__(self, db_connection, embeddings_model):
        self.db = db_connection
        self.embeddings = embeddings_model

    async def retrieve_relevant_knowledge(
        self,
        message: str,
        player_context: dict,
        top_k: int = 5
    ) -> List[str]:
        """
        Retrieve relevant moderation guidelines from RAG database.
        """

        # Generate embedding for the query
        query_text = f"{message} {player_context.get('category_hint', '')}"
        query_embedding = await self.embeddings.embed(query_text)

        # Vector similarity search
        results = await self.db.execute(f"""
            SELECT
                content_text,
                metadata,
                1 - (embedding <=> $1) AS similarity
            FROM rag_embeddings
            WHERE content_type IN ('guideline', 'scenario', 'game_knowledge')
              AND active = true
            ORDER BY embedding <=> $1
            LIMIT {top_k}
        """, query_embedding)

        # Extract text content
        knowledge_items = [row['content_text'] for row in results]

        return knowledge_items
```

### 5.2 Knowledge Base Content

**Moderation Guidelines:**
```
# Guideline: Self-Harm Language
Messages encouraging self-harm or suicide (e.g., "kys", "kill yourself") are always
high-severity violations (8-10). Even in gaming context, these require immediate action.
First offense: warn. Repeat offense within 30 days: mute or kick. Third offense: ban.
```

```
# Guideline: Competitive Trash-Talk vs. Harassment
Context is critical. In PvP games:
- One-time competitive comments ("noob", "ez", "gg") = severity 2-3 (warn if repeated)
- Targeted harassment across multiple messages = severity 6-7 (mute)
- Combining competitive language with slurs/serious insults = severity 8-9 (kick/ban)
```

**Game-Specific Knowledge:**
```
# Minecraft Context: Griefing Discussion
Players discussing "griefing" may not be violating rules - it depends on server type.
Anarchy servers: griefing allowed, discussion is normal.
Survival servers: griefing prohibited, discussing plans to grief = severity 6-7.
Creative servers: griefing discussion typically not serious threat.
Check server_rules for specific griefing policy.
```

**Scenario Examples:**
```
# Scenario: New player frustration
Message: "this game sucks I hate this server"
Analysis: New players often express frustration when learning. Unless combined with
threats or sustained harassment, this is low severity (2-3). Warning appropriate.
If player has been on server > 24 hours, severity increases to 4-5.
```

---

## 6. Policy Engine

### 6.1 Automation Levels

```python
class AutomationLevel(Enum):
    ALERT_ONLY = "alert_only"      # AI analyzes, never acts
    AUTO_WARN = "auto_warn"        # Can warn automatically
    AUTO_MUTE = "auto_mute"        # Can warn and mute
    AUTO_KICK = "auto_kick"        # Can warn, mute, kick
    FULL_AUTO = "full_auto"        # Can do anything including ban

def apply_automation_level(
    ai_action: str,
    automation_level: AutomationLevel,
    confidence: float
) -> str:
    """
    Determine final action based on automation level.
    """

    # Always respect automation level limits
    automation_allows = {
        AutomationLevel.ALERT_ONLY: [],
        AutomationLevel.AUTO_WARN: ["warn"],
        AutomationLevel.AUTO_MUTE: ["warn", "mute"],
        AutomationLevel.AUTO_KICK: ["warn", "mute", "kick"],
        AutomationLevel.FULL_AUTO: ["warn", "mute", "kick", "ban"]
    }

    allowed_actions = automation_allows[automation_level]

    # If AI action is allowed, proceed
    if ai_action in allowed_actions:
        return ai_action

    # If AI action requires higher permission, queue for review
    if automation_level == AutomationLevel.ALERT_ONLY:
        return "none"  # Just alert, no action

    # Downgrade to highest allowed action
    action_hierarchy = ["none", "warn", "mute", "kick", "ban"]
    ai_index = action_hierarchy.index(ai_action)

    for action in reversed(allowed_actions):
        if action_hierarchy.index(action) <= ai_index:
            return action

    return "none"  # Fallback
```

### 6.2 Confidence Thresholds

```python
def check_confidence_threshold(
    action: str,
    confidence: float,
    threshold_config: dict
) -> Tuple[bool, str]:
    """
    Determine if confidence is high enough for action.
    Returns (should_proceed, reason)
    """

    # Default thresholds
    thresholds = {
        "warn": 0.70,
        "mute": 0.75,
        "kick": 0.85,
        "ban": 0.95
    }

    # Override with customer config
    thresholds.update(threshold_config)

    required_confidence = thresholds.get(action, 0.70)

    if confidence >= required_confidence:
        return True, "Confidence sufficient"
    else:
        return False, f"Confidence {confidence:.2f} below threshold {required_confidence:.2f}"
```

### 6.3 Escalation Rules

```python
def apply_escalation(
    ai_action: str,
    player_history: dict,
    escalation_config: dict
) -> str:
    """
    Escalate action based on player violation history.
    """

    if not escalation_config.get("enabled", True):
        return ai_action

    violations = player_history.get("total_violations", 0)
    recent_violations = player_history.get("violations_last_30_days", 0)

    # Escalation rules
    if recent_violations >= 5 and ai_action == "warn":
        return "mute"  # Too many recent warnings, escalate to mute

    if violations >= 10 and ai_action == "mute":
        return "kick"  # Repeat offender, escalate to kick

    if player_history.get("bans_count", 0) > 0 and ai_action == "kick":
        return "ban"  # Previously banned, now ban permanently

    return ai_action
```

---

## 7. Decision Making Algorithm

### 7.1 Complete Decision Flow

```python
async def make_moderation_decision(
    message: str,
    player_context: dict,
    customer_config: dict
) -> ModerationResponse:
    """
    Complete moderation decision algorithm.
    """

    # Step 1: Pre-filter
    pre_filter_result = pre_filter.check(message, player_context)

    if pre_filter_result.skip_llm:
        # Pre-filter caught it
        return ModerationResponse(
            action=pre_filter_result.action,
            category=pre_filter_result.category,
            severity=pre_filter_result.severity,
            confidence=pre_filter_result.confidence,
            reasoning=pre_filter_result.reasoning,
            filtered_pre_llm=True
        )

    # Step 2: Retrieve RAG knowledge
    rag_knowledge = await rag_retriever.retrieve_relevant_knowledge(
        message,
        player_context
    )

    # Step 3: Build prompt
    prompt = build_moderation_prompt(
        message=message,
        player_context=player_context,
        server_rules=customer_config["server_rules"],
        rag_knowledge=rag_knowledge
    )

    # Step 4: Call Claude
    start_time = time.time()
    claude_response = await claude_client.analyze_message(prompt)
    llm_time = (time.time() - start_time) * 1000  # ms

    # Step 5: Validate response
    ai_decision = validate_and_normalize_response(claude_response)

    # Step 6: Check confidence threshold
    confidence_ok, confidence_reason = check_confidence_threshold(
        ai_decision.action,
        ai_decision.confidence,
        customer_config.get("confidence_thresholds", {})
    )

    if not confidence_ok:
        # Queue for manual review
        return ModerationResponse(
            action="none",
            category=ai_decision.category,
            severity=ai_decision.severity,
            confidence=ai_decision.confidence,
            reasoning=f"Low confidence ({confidence_reason}). Queued for review.",
            manual_review_required=True,
            filtered_pre_llm=False
        )

    # Step 7: Apply escalation
    escalated_action = apply_escalation(
        ai_decision.action,
        player_context,
        customer_config.get("escalation", {})
    )

    # Step 8: Apply automation level
    final_action = apply_automation_level(
        escalated_action,
        customer_config["automation_level"],
        ai_decision.confidence
    )

    # Step 9: Build response
    return ModerationResponse(
        action=final_action,
        category=ai_decision.category,
        severity=ai_decision.severity,
        confidence=ai_decision.confidence,
        reasoning=ai_decision.reasoning,
        filtered_pre_llm=False,
        processing_time_ms=llm_time
    )
```

---

## 8. Performance Optimization

### 8.1 Caching Strategy

```python
class ModerationCache:
    def __init__(self, redis_client):
        self.redis = redis_client
        self.ttl = 300  # 5 minutes

    async def get_cached_response(self, message: str) -> Optional[ModerationResponse]:
        """Get cached response for identical message."""
        cache_key = f"moderation:{sha256(message.encode()).hexdigest()}"

        cached = await self.redis.get(cache_key)
        if cached:
            return ModerationResponse.from_json(cached)

        return None

    async def cache_response(self, message: str, response: ModerationResponse):
        """Cache moderation response."""
        cache_key = f"moderation:{sha256(message.encode()).hexdigest()}"

        await self.redis.setex(
            cache_key,
            self.ttl,
            response.to_json()
        )
```

### 8.2 Batching (Future Optimization)

```python
async def batch_moderate(messages: List[dict]) -> List[ModerationResponse]:
    """
    Batch multiple messages for more efficient processing.
    """

    # Group similar messages
    groups = group_similar_messages(messages)

    responses = []

    for group in groups:
        # Process representative message
        representative = group[0]
        response = await make_moderation_decision(representative)

        # Apply response to all similar messages
        for msg in group:
            responses.append(response)

    return responses
```

---

## 9. Metrics & Monitoring

### 9.1 Key Metrics

- **Pre-filter rate:** % of messages filtered without LLM
- **Average response time:** Time from request to decision
- **LLM cost per message:** Claude API cost per moderation
- **False positive rate:** % of actions overturned on review
- **Confidence distribution:** Histogram of AI confidence scores
- **Action distribution:** Breakdown of warn/mute/kick/ban

### 9.2 Quality Assurance

```python
async def evaluate_decision_quality(
    log_id: int,
    manual_review_action: str,
    ai_action: str
) -> dict:
    """
    Compare AI decision to manual review for quality metrics.
    """

    agreement = (manual_review_action == ai_action)

    # Log disagreement for model improvement
    if not agreement:
        await log_disagreement(
            log_id=log_id,
            ai_action=ai_action,
            human_action=manual_review_action
        )

    return {
        "agreement": agreement,
        "false_positive": ai_action != "none" and manual_review_action == "none",
        "false_negative": ai_action == "none" and manual_review_action != "none"
    }
```

---

**END OF DOCUMENT**

This AI moderation logic specification provides a comprehensive, production-ready system for intelligent, context-aware game moderation with built-in safety mechanisms and continuous learning.
