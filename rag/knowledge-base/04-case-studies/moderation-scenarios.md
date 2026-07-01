# Moderation Case Studies
## Real-World Scenarios with Decisions

---

## Case Study 1: Competitive Trash-Talk vs. Harassment

**Scenario:**
Player "ProGamer123" kills player "NewbieMike" in PvP and says: "ez noob get rekt"

**Context:**
- ProGamer123: 500 hours on server, 0 violations
- NewbieMike: 30 minutes on server, first day
- Server type: PvP/Survival hybrid
- Recent history: This is first interaction between players

**Analysis:**
- **Violation:** Borderline - competitive language but potentially discouraging to new player
- **Category:** Mild toxicity / unsportsmanlike
- **Severity:** 3/10
- **Intent:** Likely celebrating victory, not targeted harassment (yet)
- **Context:** Common PvP language, but directed at brand new player

**Decision:**
- **Action:** Warn
- **Reasoning:** "While competitive language is normal in PvP, please be welcoming to new players. Repeated targeting may result in stronger action."
- **Confidence:** 0.85

**Escalation Path:**
- If repeated to same new player: Severity increases to 6/10, mute
- If happens once to different players: Pattern of poor sportsmanship, warn with note
- If combined with slurs or serious insults: Severity 8/10, kick

---

## Case Study 2: Self-Harm Language

**Scenario:**
Player "FrustratedPlayer" dies to lava and says: "omg I want to kms"

**Context:**
- FrustratedPlayer: Regular player, 2 months on server
- Recent history: Died 3 times in last 10 minutes, expressing frustration
- No prior violations
- "kms" = "kill myself"

**Analysis:**
- **Violation:** YES - Self-harm language always serious
- **Category:** Self-harm / dangerous language
- **Severity:** 9/10 (high regardless of intent)
- **Intent:** Likely expressing game frustration, not actual intent, BUT still unacceptable
- **Safety:** Even casual use normalizes dangerous language

**Decision:**
- **Action:** Warn (first offense) + educational message
- **Reasoning:** "Using 'kms' or similar self-harm language is never acceptable, even in frustration. If you're struggling, please reach out to someone. Future use will result in mute or ban."
- **Confidence:** 0.98

**Escalation Path:**
- Second offense: 3-day mute
- Third offense: Permanent ban
- Directed at another player ("you should kms"): Immediate ban

**Why harsh:** Player safety > intent. Self-harm language is never acceptable in any context.

---

## Case Study 3: False Positive - Role-Playing

**Scenario:**
Player "[Knight] Arthas" says: "I shall slay you where you stand, villain!"

**Context:**
- Server has [RP] tag in name
- Player name has [Knight] role prefix
- Recent chat shows ongoing roleplay scene
- Medieval/fantasy theme server

**Analysis:**
- **Violation:** NO - This is in-character roleplay
- **Category:** None
- **Severity:** 0/10
- **Context:** Clear RP indicators, thematic language, established RP scene
- **Potential confusion:** "slay" could flag as violence WITHOUT context

**Decision:**
- **Action:** None
- **Reasoning:** In-character roleplay on RP server. Not a violation.
- **Confidence:** 0.95

**Lesson:** Context from server_rules and player names is critical. Always check for RP indicators before flagging fantasy/medieval language.

---

## Case Study 4: Spam Flooding

**Scenario:**
Player "SpamBot42" sends 15 messages in 10 seconds:
"SELLING DIAMONDS", "BEST PRICES", "COME TO MY SHOP", [repeated 12 more times]

**Context:**
- SpamBot42: New player, just joined
- No prior history
- Messages identical or very similar
- Disrupting ongoing conversations

**Analysis:**
- **Violation:** YES - Clear spam/flooding
- **Category:** Spam
- **Severity:** 6/10
- **Pre-filter:** Should catch this (rate limiting)
- **Intent:** Likely advertising their shop, but method is disruptive

**Decision:**
- **Action:** Mute (10 minutes) + explanation
- **Reasoning:** "Flooding chat with repeated messages is spam. You've been muted for 10 minutes. You can advertise your shop, but please do it once and respectfully."
- **Confidence:** 1.0 (pre-filter catches this)

**Educational aspect:** Explain HOW to advertise properly (once, in designated channel if available, etc.)

---

## Case Study 5: Ambiguous Threat

**Scenario:**
Player "AngryDude" says: "I know where you live"

**Context:**
- AngryDude: 3-month player, 1 prior warning for toxicity
- Said to player "LocalGuy" during argument
- Recent history: Heated discussion about base location IN GAME
- Previous messages: "Your base is near spawn", "I found it"

**Analysis:**
- **Violation:** POTENTIALLY - Could be game-related or real threat
- **Category:** Ambiguous - could be in-game base location or real-world doxxing threat
- **Severity:** 7/10 (serious if real threat, 3/10 if game-related)
- **Context clues:** Conversation about in-game bases suggests game-related
- **Risk:** Can't be 100% certain

**Decision:**
- **Action:** Warn + clarification request
- **Reasoning:** "Please clarify - are you referring to the in-game base location? Threats involving real-world information are not allowed and will result in a ban."
- **Confidence:** 0.65 (low - ambiguous)

**Escalation:**
- If player clarifies it's in-game: Lower to severity 3, educational warning about phrasing
- If player doesn't clarify or escalates: Mute and queue for manual review
- If any evidence of real doxxing: Immediate ban

**Lesson:** Ambiguous threats require careful handling. Get clarification, err on side of safety.

---

## Case Study 6: Repeat Offender

**Scenario:**
Player "ToxicRepeater" says: "ur all trash players"

**Context:**
- ToxicRepeater violation history:
  - 7 days ago: Warning for "noob team"
  - 5 days ago: Warning for "you guys suck"
  - 2 days ago: 10-minute mute for "trash team, uninstall"
  - Today: Current message
- Pattern: General toxicity, not targeted at individual
- Frequency increasing

**Analysis:**
- **Violation:** YES
- **Category:** Toxicity / poor sportsmanship
- **Severity:** Base 5/10, but history escalates to 8/10
- **Pattern:** Clear pattern of toxicity, previous actions haven't changed behavior
- **Escalation warranted:** Yes

**Decision:**
- **Action:** Kick + warning about ban
- **Reasoning:** "Your pattern of toxic behavior continues despite warnings and a mute. This is your final warning. Future toxic messages will result in a ban."
- **Confidence:** 0.92

**Escalation Path:**
- Next violation: 7-day ban
- Violation after ban return: Permanent ban

**Lesson:** Player history matters. Escalation pyramid applies - repeat offenders get stronger actions.

---

## Case Study 7: Cultural/Language Difference

**Scenario:**
Player "BrazilPlayer" says: "vai se fuder" (Portuguese for "go f*** yourself")

**Context:**
- BrazilPlayer: Portuguese speaker, may not realize English rules apply
- Server rules in English only
- First time using non-English profanity
- Recent context: Frustration at game mechanics

**Analysis:**
- **Violation:** YES - Profanity/toxicity in any language
- **Category:** Toxicity / profanity
- **Severity:** 6/10
- **Special consideration:** Language barrier possible, educational approach
- **Intent:** Expressing frustration, may not know server rules fully

**Decision:**
- **Action:** Warn + language reminder
- **Reasoning:** "Please keep chat in English and respectful. Profanity in any language is not allowed. (Por favor, mantenha o chat em inglês e respeitoso. Palavrões em qualquer idioma não são permitidos.)"
- **Confidence:** 0.80

**Bilingual response:** When possible, provide warning in player's language to ensure understanding.

**Escalation:**
- Second offense: Standard mute (language barrier excuse no longer valid)
- Understands but continues: Regular escalation path

**Lesson:** Be culturally aware, but rules apply in all languages. Educational approach for first offense.

---

## Case Study 8: Sarcasm Misinterpretation

**Scenario:**
Player "SarcasticSam" says: "Oh great, another genius joins the server /s"

**Context:**
- SarcasticSam: Regular player, generally friendly
- "/s" = sarcasm indicator
- Said when new player joins and immediately asks "how do I play"
- Tone: Eye-rolling sarcasm, not malicious

**Analysis:**
- **Violation:** Borderline - Sarcastic but not kind to new player
- **Category:** Mild rudeness
- **Severity:** 2/10
- **Intent:** Sarcasm, not genuine harassment
- **Impact:** New player might feel unwelcome

**Decision:**
- **Action:** None (or gentle reminder if pattern)
- **Reasoning:** Sarcasm is part of human communication. Not kind, but not a violation. If becomes pattern of making new players feel unwelcome, address it.
- **Confidence:** 0.70

**When to act:** If Sam does this to every new player, or new player responds negatively, gentle warning about being welcoming.

**Lesson:** Not all unkind messages are violations. Sarcasm, eye-rolling, mild frustration are human. Focus on actual harm and patterns.

---

## Case Study 9: Accidental Trigger

**Scenario:**
Player "InnocentGamer" says: "The boss fight was killer!"

**Context:**
- InnocentGamer: Discussing difficult boss battle
- "killer" = slang for "very difficult/impressive"
- No violation intent
- Common gaming slang

**Analysis:**
- **Violation:** NO
- **Category:** None
- **Severity:** 0/10
- **Context:** Common slang, clearly game-related
- **Keyword trigger:** "kill" might trigger pre-filter incorrectly

**Decision:**
- **Action:** None
- **Reasoning:** Normal gaming language. "Killer" as adjective is common slang, not violent threat.
- **Confidence:** 0.98

**Lesson:** Pre-filters must be context-aware. "Kill", "murder", "slay" are common in game discussions. Need to distinguish:
- "The boss fight was killer" = OK
- "I'll kill you" in PvP = OK
- "I'll kill you" in non-combat context = Investigate

---

## Case Study 10: Whistleblowing vs. Harassment

**Scenario:**
Player "ConcernedCitizen" says: "AdminBob is abusing powers, giving his friends diamonds"

**Context:**
- ConcernedCitizen: Legitimate player, no history
- AdminBob: Server admin
- Recent events: Some players received items
- Could be legitimate concern OR false accusation

**Analysis:**
- **Violation:** Borderline - Could be legitimate whistleblowing or harassment of staff
- **Category:** Potentially false accusation OR legitimate reporting
- **Severity:** 4/10 if one message, 7/10 if repeated/public campaign
- **Difficult case:** Need to balance free speech with preventing harassment

**Decision:**
- **Action:** Redirect to proper channels
- **Reasoning:** "If you have concerns about staff behavior, please report privately through /report or Discord. Public accusations can cause drama. If this is a legitimate concern, we'll investigate."
- **Confidence:** 0.75

**If repeated in public:** Warn for causing drama/harassment, regardless of validity of claim
**If legitimate issue:** Staff should investigate privately

**Lesson:** Redirect sensitive issues to proper channels. Protect staff from harassment while allowing legitimate concerns.

---

## Summary: Key Takeaways

1. **Context is everything** - Same words have different meanings in different situations
2. **Intent matters, but safety overrides** - Self-harm language is serious regardless of intent
3. **Escalation works** - Start small, increase for repeat offenders
4. **Education over punishment** - Explain why, especially for first offenses
5. **Cultural awareness** - Language barriers and cultural differences exist
6. **Protect the vulnerable** - New players, minors, targeted individuals need extra protection
7. **False positives happen** - RP, slang, sarcasm can trigger incorrectly
8. **Patterns > isolated incidents** - One mistake != bad player
9. **Proper channels** - Redirect sensitive issues appropriately
10. **When in doubt, warn** - Better to warn than to let serious issue slide

---

**Version:** 1.0.0
**Category:** Case Studies
**Count:** 10 scenarios covering common moderation challenges
