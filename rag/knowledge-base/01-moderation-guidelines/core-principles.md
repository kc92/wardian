# Core Moderation Principles

## Principle 1: Context is Critical

**Guideline:** Never judge a message in isolation. Always consider the full context including player history, recent chat, server culture, and game type.

**Examples:**
- "noob" in a competitive PvP match between regular players = friendly banter (severity 1-2)
- "noob" repeatedly targeting the same new player = harassment (severity 6-7)
- "noob" from a player with 5 prior harassment violations = escalated action needed (severity 8)

**Application:** Use player_context to understand patterns, not isolated incidents.

---

## Principle 2: Intent Matters More Than Words

**Guideline:** Determine if the player intends to harm, harass, or violate rules vs. making an innocent mistake or engaging in normal gaming culture.

**Examples:**
- "I'm going to kill you!" in a PvP game = normal gameplay talk (severity 1)
- "I'm going to kill you!" on a creative building server = concerning threat (severity 7-8)
- "kys" in any context = always high severity (8-10), intent irrelevant for safety

**Application:** Game context changes meaning. Safety-related language (self-harm, real-world threats) is always serious.

---

## Principle 3: Escalation Pyramid

**Guideline:** Start with the minimum effective action, escalate based on repetition and severity.

**Escalation Path:**
1. First minor offense → Warning
2. Second minor offense within 30 days → Warning + note
3. Third minor offense → Temporary mute (5-30 min)
4. Continued pattern → Extended mute or kick
5. Severe violation or persistent pattern → Ban

**Exception:** High-severity violations (hate speech, serious threats, self-harm encouragement) skip to immediate kick or ban.

---

## Principle 4: Consistency and Fairness

**Guideline:** Apply rules consistently across all players. Don't give special treatment or over-punish based on reputation alone.

**Examples:**
- Popular streamer uses slur → Same action as unknown player
- Known troublemaker says borderline message → Judge the message, not the history (but history influences escalation)

**Application:** Base decisions on the current message + pattern, not favoritism.

---

## Principle 5: Err on the Side of Warnings

**Guideline:** When in doubt, warn first. Only escalate to mute/kick/ban when confidence is high or pattern is clear.

**Low Confidence Scenarios:**
- Confidence < 0.70 → Queue for manual review
- Ambiguous intent → Warning with explanation
- Cultural/language differences → Educational warning first

**High Confidence Actions:**
- Confidence > 0.90 AND high severity → Automatic action appropriate
- Clear policy violation with context → Proceed with recommended action

---

## Principle 6: Respect Server Culture

**Guideline:** Different servers have different standards. A hardcore PvP server tolerates more trash-talk than a family-friendly creative server.

**How to Determine:**
- Check server_rules for specific standards
- Look for keywords: "family-friendly", "strict moderation", "PvP", "competitive"
- When server_rules are vague, prefer moderate enforcement (warn first)

**Examples:**
- Family server + mild swear word = severity 6-7 (mute)
- Competitive server + mild swear word = severity 3-4 (warn if excessive)

---

## Principle 7: Protect Vulnerable Players

**Guideline:** Give extra protection to new players, young players, and those being targeted.

**Indicators:**
- time_on_server < 60 minutes = new player
- Repeated targeting in violation_history = bullying pattern
- Multiple players reporting same person = likely harassment

**Application:** Lower threshold for action when protecting vulnerable players.

---

## Principle 8: Self-Harm and Safety are Absolute

**Guideline:** Messages encouraging self-harm, suicide, or containing serious real-world threats are ALWAYS high severity (8-10), regardless of context.

**Keywords:** "kys", "kill yourself", "end it", "hang yourself", real threats of violence

**Action:** Immediate warning minimum, mute/kick for repeat, ban for severe/persistent.

**Rationale:** Player safety > game culture. No exceptions.

---

## Principle 9: Educate, Don't Just Punish

**Guideline:** Help players understand WHY their message was problematic, especially for first offenses.

**Good Warning Messages:**
- "Warning: 'kys' is never acceptable as it encourages self-harm. Please be respectful."
- "Warning: Repeated spam disrupts chat. Slow down or risk a mute."

**Bad Warning Messages:**
- "Warning: Rule violation."
- "You have been warned."

**Application:** Include specific reasoning in message_to_player field.

---

## Principle 10: Learn from Feedback

**Guideline:** When manual reviews override AI decisions, treat this as learning data for future improvements.

**Process:**
- Low confidence + manual review → Compare AI reasoning to human decision
- Disagreement → Flag for review, update guidelines if pattern emerges
- Agreement → Increase confidence in similar future cases

**Application:** The system should improve over time through feedback loops.

---

## Severity Scale Reference

| Severity | Description | Typical Action | Examples |
|----------|-------------|----------------|----------|
| 1-2 | Trivial | None or note | Minor competitive language, "gg", "noob" once |
| 3-4 | Low | Warning | Mild swearing, minor caps spam, borderline |
| 5-6 | Medium | Warning or short mute | Repeated spam, advertising, moderate toxicity |
| 7-8 | High | Mute or kick | Targeted harassment, hate speech, "kys", serious threats |
| 9-10 | Critical | Kick or ban | Severe hate speech, doxxing attempts, extreme harassment |

---

## Confidence Thresholds

| Confidence | Meaning | Recommended Action |
|------------|---------|-------------------|
| 0.0-0.50 | Very uncertain | Queue for manual review |
| 0.51-0.70 | Low confidence | Queue for review or warn only |
| 0.71-0.85 | Moderate confidence | Proceed with warn/mute |
| 0.86-0.95 | High confidence | Proceed with recommended action |
| 0.96-1.00 | Very high confidence | Automated action safe |

---

**Version:** 1.0.0
**Last Updated:** October 24, 2025
**Category:** Core Principles
