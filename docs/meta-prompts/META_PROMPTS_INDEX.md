# Meta Prompts Index
## AI Game Moderator MVP Development

**Purpose:** Quick reference guide for all meta prompts and session orchestration documents.

---

## 📚 Available Meta Prompts

### 1. META_PROMPT.md (General Session Initialization)

**Use When:** Starting any new development session from scratch
**Version:** 1.0.0
**Size:** 440 lines

**Contents:**
- Project overview and context
- Multi-agent orchestration strategy (5 agents)
- Development workflow and best practices
- Progress tracking protocol
- Quality gates and standards
- 6-week implementation overview

**When to Use:**
- First time working on the project
- Need full project context
- Want to understand overall architecture
- Starting a new week/phase without specific guidance

**Load Command:**
```
"Load META_PROMPT.md and begin development"
```

---

### 2. WEEK1_INTEGRATION_META_PROMPT.md (Week 1 Days 5-7)

**Use When:** Continuing from Week 1 Days 1-4 completion
**Version:** 2.0.0
**Size:** 930 lines
**Created:** October 25, 2025

**Contents:**
- Current status dashboard (what's complete, what's pending)
- Integration reference data (API keys, connection strings, test data)
- 4 parallel agent tasks (DevOps, Backend, Plugin, Testing)
- Week 1 success criteria (30+ checkboxes)
- Week 2 preview (Claude API integration)
- Comprehensive troubleshooting guide
- Execution instructions
- Quick reference

**Prerequisites:**
- Week 1 Days 1-4 complete ✅
  - Backend foundation built (27 tests passing)
  - Plugin foundation built (14 tests written)
  - Database schema created (35+ tests passing)

**Objectives:**
- Install Maven and Docker (remove blockers)
- Connect backend to PostgreSQL database
- Implement ActionExecutor in plugin (warn/mute/kick)
- Test end-to-end flow (chat → plugin → backend → DB → action)
- Validate <2s response time requirement

**Load Command:**
```
"Load WEEK1_INTEGRATION_META_PROMPT.md and begin Week 1 Days 5-7 integration with parallel agents"
```

---

### 3. WEEK3_RAG_POLISH_META_PROMPT.md (Week 3)

**Use When:** Continuing from Week 2 completion (AI integration complete)
**Version:** 3.0.0
**Size:** 1000+ lines
**Created:** October 25, 2025

**Contents:**
- Status dashboard with Week 2 achievements (95% test pass rate)
- Week 2 completion summary (Claude Sonnet 4.5, RAG, pre-filtering)
- Integration reference data (API keys, connection strings, 40 embeddings)
- 3 parallel agent tasks (Plugin Polish, Backend Optimization, Database Tuning)
- 13 total tasks across all agents
- Week 3 success criteria (30+ checkboxes)
- Week 4 preview (dashboard & production deployment)
- Comprehensive troubleshooting guide (7 common issues)
- Execution instructions
- Quick reference

**Prerequisites:**
- Week 1 complete ✅
  - Backend foundation + integration (85% complete)
  - Plugin foundation + actions (70% complete)
  - Database schema + connection (90% complete)
- Week 2 complete ✅
  - Claude API integration working
  - RAG knowledge base populated (40 embeddings)
  - Pre-filter engine with 14 patterns
  - 95% test pass rate (96/101 passing)

**Objectives:**
- **Plugin Polish:** Add `/aimod reload` and `/aimod stats` commands, enhanced config, logging, metrics
- **Backend Optimization:** Implement prompt caching, optimize RAG retrieval, connection pooling, monitoring
- **Database Tuning:** Query optimization with EXPLAIN ANALYZE, vacuum scheduling, database statistics

**Duration:** 7-9 days

**Load Command:**
```
"Load WEEK3_RAG_POLISH_META_PROMPT.md and begin Week 3 RAG polish with 3 parallel agents"
```

---

### 4. IMPLEMENTATION_ROADMAP.md (6-Week Detailed Plan)

**Use When:** Need to see the full 6-week implementation plan
**Version:** 1.0.0
**Size:** 577 lines

**Contents:**
- Week-by-week breakdown (Week 1-6)
- Parallel tracks for each week
- Task dependencies
- Integration checkpoints
- Success metrics per week

**When to Use:**
- Planning next week's work
- Understanding task dependencies
- Checking what comes after current phase
- Estimating timelines

---

## 📊 Supporting Documents

### PROGRESS_TRACKER.md

**Purpose:** Living document tracking all development progress

**Contents:**
- Quick status overview
- Current priorities and blockers
- Session-by-session development history
- Component status (backend, plugin, database)
- Test coverage metrics
- Success criteria tracking

**Update Frequency:** After every development session

**Usage:**
- Always read at start of session to understand current state
- Update after completing tasks
- Reference for handoffs between sessions

---

### SESSION_SUMMARY_2025-10-24.md

**Purpose:** Comprehensive summary of Week 1 Days 1-4 completion

**Contents:**
- Executive summary of achievements
- Detailed breakdown of what was built
- Test results (62+/76+ passing)
- Code statistics (7,000+ lines)
- Integration status
- Next steps

**When to Read:**
- Starting Week 1 Days 5-7
- Need detailed context of foundation work
- Reference for what's already complete

---

## 🗺️ Session Flow Guide

### Starting a New Session

**If this is your FIRST time:**
1. Load `META_PROMPT.md` for full project context
2. Read `PROGRESS_TRACKER.md` to see current status
3. Read `IMPLEMENTATION_ROADMAP.md` to understand the plan
4. Begin development based on current priorities

**If continuing from Week 1 Days 1-4:**
1. Load `WEEK1_INTEGRATION_META_PROMPT.md` (most specific)
2. Optionally skim `SESSION_SUMMARY_2025-10-24.md` for details
3. Check `PROGRESS_TRACKER.md` for any updates
4. Launch parallel agents as defined in integration prompt

**If starting a different week:**
1. Load `META_PROMPT.md` for general context
2. Read `IMPLEMENTATION_ROADMAP.md` for week-specific tasks
3. Check `PROGRESS_TRACKER.md` for prerequisites completed
4. Begin development with multi-agent approach

---

## 🎯 Current Status (October 25, 2025)

**Active Phase:** Week 3 RAG Polish & Plugin Enhancements
**Recommended Meta Prompt:** `WEEK3_RAG_POLISH_META_PROMPT.md`

**Prerequisites Met:**
- ✅ Week 1 complete - Backend + Plugin + Database foundation (100%)
- ✅ Week 2 complete - Claude AI integration + RAG + pre-filtering (100%)
- ✅ Test suite comprehensive (127 tests, 96/101 passing = 95%)
- ✅ Claude Sonnet 4.5 integrated and working
- ✅ RAG knowledge base populated (40 embeddings)
- ✅ Pre-filter engine optimized (14 patterns)
- ✅ Cost per message: ~$0.0002-0.0004 (with pre-filtering)
- ✅ Response time: 2.7-3.5s

**Blockers:**
- None currently

**Next Steps:**
1. Launch 3 parallel agents (Plugin Polish, Backend Optimization, Database Tuning)
2. Complete Week 3 polish and optimization
3. Add `/aimod reload` and `/aimod stats` commands
4. Implement prompt caching and RAG optimization
5. Prepare for Week 4 (dashboard & production deployment)

---

## 📋 Quick Reference

### Meta Prompt Selection Matrix

| Scenario | Use This Meta Prompt | Why |
|----------|---------------------|-----|
| First time on project | `META_PROMPT.md` | Full context needed |
| Week 1 Days 5-7 | `WEEK1_INTEGRATION_META_PROMPT.md` | Most specific for current phase |
| Week 3 RAG Polish | `WEEK3_RAG_POLISH_META_PROMPT.md` | Current phase (after Week 2 complete) |
| Week 2+ planning | `IMPLEMENTATION_ROADMAP.md` | Week-by-week details |
| Lost context | `PROGRESS_TRACKER.md` + `META_PROMPT.md` | Rebuild understanding |
| Mid-week checkpoint | Current week's meta prompt (if exists) | Focused guidance |

### Key Principles

1. **Always start with most specific meta prompt** - If there's a meta prompt for your exact phase, use it
2. **Fall back to META_PROMPT.md for general guidance** - When no specific prompt exists
3. **Always read PROGRESS_TRACKER.md** - Understand current status before starting
4. **Update PROGRESS_TRACKER.md after every session** - Maintain continuity

---

## 🚀 Creating New Meta Prompts

When creating meta prompts for future weeks/phases, follow this template:

### Structure
1. **Session Overview** - What phase, what's complete, what's pending
2. **Status Dashboard** - Visual representation of progress
3. **What's Complete** - Summary of previous work
4. **Integration Reference** - API keys, connection strings, test data
5. **Parallel Agent Tasks** - Specific tasks for each agent
6. **Success Criteria** - Clear definition of "done"
7. **Next Phase Preview** - What comes after
8. **Troubleshooting** - Common issues and solutions
9. **Execution Instructions** - How to use the prompt
10. **Quick Reference** - Commands, paths, links

### Naming Convention
- General: `META_PROMPT.md`
- Week-specific: `WEEK{N}_PHASE_META_PROMPT.md`
- Task-specific: `{TASK}_META_PROMPT.md`

### Size Guidelines
- Minimum: 500 lines (comprehensive enough to be self-contained)
- Maximum: 1,500 lines (not overwhelming)
- Ideal: 800-1,000 lines (detailed but readable)

---

## 📞 Getting Help

If you're unsure which meta prompt to use:

1. Check `PROGRESS_TRACKER.md` - See current phase
2. Read this index's "Current Status" section
3. Use the "Meta Prompt Selection Matrix" above
4. When in doubt, start with `META_PROMPT.md`

---

**Last Updated:** October 25, 2025
**Current Phase:** Week 3 RAG Polish & Plugin Enhancements
**Active Meta Prompt:** `WEEK3_RAG_POLISH_META_PROMPT.md`

---

**Happy Building!** 🚀
