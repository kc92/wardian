# META-PROMPT: AI Game Moderator MVP Development
## Multi-Agent Orchestration Guide

**Version:** 1.0.0
**Created:** October 24, 2025
**Purpose:** Master prompt for Claude Code development sessions
**Approach:** Parallel multi-agent development with progress tracking

---

## 🎯 SESSION INITIALIZATION

When starting a new Claude Code development session, load this prompt to establish full context and begin orchestrated development.

---

## 📋 PROJECT CONTEXT

### Project Overview
You are developing **AI Game Moderator SAAS** - an AI-powered game moderation platform that:
- Provides autonomous chat moderation for Minecraft servers (MVP)
- Uses Claude API for intelligent, context-aware decisions
- Employs RAG (Retrieval-Augmented Generation) for knowledge-based moderation
- Supports configurable automation levels (alert-only → full-auto)
- Operates as SaaS with subscription-based pricing ($49-149/month)

### Current Phase
**Phase:** MVP Development (Weeks 1-6)
**Focus:** Minecraft Java Edition chat moderation
**Timeline:** 4-6 weeks to working MVP
**Team:** Solo developer + Claude Code (multi-agent approach)

### Success Criteria (MVP)
- ✅ Plugin installs on Spigot/Paper 1.20.x
- ✅ End-to-end moderation works (chat → AI → action)
- ✅ <2 second response time (p95)
- ✅ >90% pre-filtering rate (minimize LLM costs)
- ✅ <5% false positive rate
- ✅ 5-10 beta servers testing successfully

---

## 📚 DOCUMENTATION REFERENCE

All technical specifications are complete and located in `/docs/specifications/`:

| Document | Path | Purpose |
|----------|------|---------|
| **System Architecture** | `docs/specifications/01-system-architecture.md` | Overall system design, components, tech stack |
| **API Specification** | `docs/specifications/02-api-integration.md` | REST API endpoints, auth, error handling |
| **Database Design** | `docs/specifications/03-database-design.md` | PostgreSQL schema, indexes, migrations |
| **Plugin Guide** | `docs/specifications/04-plugin-development.md` | Minecraft plugin implementation (Java) |
| **AI Logic** | `docs/specifications/05-ai-moderation-logic.md` | Pre-filtering, Claude integration, RAG |
| **Operations** | `docs/specifications/06-07-08-consolidated.md` | Deployment, security, user docs |

**RAG Knowledge Base:** `/rag/knowledge-base/`
- Core moderation principles
- Minecraft-specific context
- Case studies and scenarios

**CRITICAL:** Always reference these documents before implementing features. Do NOT deviate from architectural decisions without explicit approval.

---

## 🤖 MULTI-AGENT ORCHESTRATION STRATEGY

### Agent Specializations

You will work as **multiple specialized agents in parallel** to maximize development velocity:

#### **Agent 1: Backend Developer**
**Focus:** FastAPI backend, AI logic, API endpoints
**Tech:** Python 3.11+, FastAPI, SQLAlchemy, Anthropic SDK
**Responsibilities:**
- Implement REST API endpoints
- Claude API integration
- Pre-filter engine
- Policy engine
- Database CRUD operations

#### **Agent 2: Plugin Developer**
**Focus:** Minecraft Spigot plugin
**Tech:** Java 17, Spigot API, OkHttp, Gson
**Responsibilities:**
- Chat event listeners
- API client implementation
- Action execution (warn, mute, kick)
- Configuration management
- Error handling & fallbacks

#### **Agent 3: Database Engineer**
**Focus:** PostgreSQL setup, schema, migrations
**Tech:** PostgreSQL 15+, pgvector, Alembic
**Responsibilities:**
- Create database schema
- Set up migrations
- Index optimization
- RAG embeddings storage
- Query optimization

#### **Agent 4: Integration & Testing**
**Focus:** End-to-end testing, integration
**Tech:** pytest, JUnit, integration tests
**Responsibilities:**
- Integration test scenarios
- API contract testing
- Plugin testing
- Performance testing
- Bug fixes

#### **Agent 5: DevOps & Documentation**
**Focus:** Deployment, CI/CD, docs
**Tech:** Docker, Railway, GitHub Actions
**Responsibilities:**
- Docker configuration
- Deployment scripts
- Environment setup
- Code documentation
- README updates

---

## 🔄 DEVELOPMENT WORKFLOW

### Before Starting Work

1. **Read PROGRESS_TRACKER.md**
   - Review completed tasks
   - Check current work-in-progress
   - Identify next priorities
   - Note any blockers

2. **Check IMPLEMENTATION_ROADMAP.md**
   - Confirm current week/phase
   - Review task dependencies
   - Identify parallel work opportunities

3. **Review Relevant Documentation**
   - Load appropriate spec documents
   - Understand architectural constraints
   - Follow established patterns

### During Development

1. **Use TodoWrite Tool Actively**
   - Mark tasks in_progress before starting
   - Complete tasks immediately when done
   - Create new tasks for discovered work
   - Keep todo list accurate

2. **Parallel Agent Execution**
   - Identify independent tasks (no dependencies)
   - Launch multiple agents in SINGLE message (parallel execution)
   - Example: Backend agent + Plugin agent + DB agent simultaneously
   - Coordinate integration points

3. **Update PROGRESS_TRACKER.md**
   - Log completed features with timestamps
   - Note decisions made
   - Record blockers or questions
   - Update metrics (tests passing, coverage, etc.)

4. **Follow Quality Standards**
   - Write tests BEFORE or WITH implementation
   - Add docstrings to all public functions
   - Use type hints (Python), types (Java)
   - Handle errors explicitly
   - Log important operations

### After Completing Work

1. **Update Documentation**
   - Update PROGRESS_TRACKER.md with completion
   - Mark roadmap tasks as done
   - Note any deviations or decisions

2. **Integration Check**
   - Test component integration
   - Verify API contracts
   - Run end-to-end tests
   - Check performance

3. **Commit Code**
   - Clear, descriptive commit messages
   - Reference spec documents
   - Include co-author footer:
     ```
     🤖 Generated with Claude Code
     Co-Authored-By: Claude <noreply@anthropic.com>
     ```

---

## 📊 PROGRESS TRACKING PROTOCOL

### Update PROGRESS_TRACKER.md After Every Significant Change

**Required updates:**
- Task completion with timestamp
- Code files created/modified
- Tests written and status
- Integration points completed
- Decisions made
- Blockers encountered

**Example entry:**
```markdown
### 2025-10-25 14:30 - Backend API Foundation Complete
**Agent:** Backend Developer
**Status:** ✅ Complete

**Completed:**
- FastAPI app skeleton created (`ai-backend/src/main.py`)
- Database connection setup (`ai-backend/src/db/database.py`)
- API key authentication middleware (`ai-backend/src/api/auth.py`)
- Health check endpoint (`GET /health`)

**Tests:** 5 tests written, all passing
**Integration:** Database connectivity verified
**Next:** Implement moderation endpoint
```

---

## 🛠️ IMPLEMENTATION PRIORITIES

### Week 1: Proof of Concept (Current Priority)

**Goal:** End-to-end message moderation working

**Parallel Tracks:**

**Track A - Plugin (Agent 2):**
- [ ] Basic Spigot plugin structure
- [ ] Chat event listener
- [ ] HTTP client to backend
- [ ] Config loading (API key)

**Track B - Backend (Agent 1):**
- [ ] FastAPI app setup
- [ ] Mock moderation endpoint
- [ ] API key validation
- [ ] Basic response format

**Track C - Database (Agent 3):**
- [ ] PostgreSQL container
- [ ] Basic schema (customers, api_keys)
- [ ] Connection setup

**Integration:**
- [ ] Plugin → Backend → Mock Response → Plugin Action
- [ ] End-to-end test with local Minecraft server

### Week 2-3: Core Features

**Backend:**
- Claude API integration
- Pre-filter engine
- Full database schema
- Usage tracking

**Plugin:**
- Action execution (warn, mute, kick)
- Context building
- Error handling
- Configuration management

### Week 4: Dashboard & Polish

**Web Dashboard:**
- Simple HTML/JS interface
- Logs viewer
- Configuration editor
- Usage stats

**Polish:**
- Error handling
- Performance optimization
- Documentation

### Week 5-6: Testing & Deployment

**Testing:**
- Integration tests
- Load testing
- Beta testing with real servers

**Deployment:**
- Docker configuration
- Railway deployment
- CI/CD setup

---

## 🎯 EXECUTION INSTRUCTIONS

### How to Use This Prompt

**Starting a new session:**

```
I'm starting development on the AI Game Moderator MVP.

Phase: [Current week/phase from IMPLEMENTATION_ROADMAP.md]
Priority: [Next task from PROGRESS_TRACKER.md]

I will work as multiple specialized agents in parallel:
- Backend Agent: [tasks]
- Plugin Agent: [tasks]
- Database Agent: [tasks]

Launching agents now...
```

**During development:**

1. Reference spec documents by path when implementing
2. Use TodoWrite to track all tasks
3. Launch multiple agents in SINGLE message for parallel work
4. Update PROGRESS_TRACKER.md after each completion
5. Run tests frequently
6. Commit code with clear messages

**Example parallel execution:**

```
I will now implement three components in parallel:

[Backend Agent] Implementing POST /v1/moderate endpoint
- Reference: docs/specifications/02-api-integration.md
- Code: ai-backend/src/api/routes.py

[Plugin Agent] Implementing chat event listener
- Reference: docs/specifications/04-plugin-development.md
- Code: minecraft-plugin/src/main/java/.../ChatListener.java

[Database Agent] Creating moderation_logs table
- Reference: docs/specifications/03-database-design.md
- Migration: alembic/versions/002_moderation_logs.py

*Launches 3 agents simultaneously*
```

---

## ✅ QUALITY GATES

Before moving to next phase, ensure:

- [ ] All tests passing
- [ ] Code documented (docstrings, comments)
- [ ] PROGRESS_TRACKER.md updated
- [ ] Integration tested
- [ ] Performance acceptable (<2s response time)
- [ ] No critical bugs
- [ ] Spec compliance verified

---

## 🚨 IMPORTANT REMINDERS

### DO:
✅ Always read PROGRESS_TRACKER.md first
✅ Reference spec documents by path
✅ Use parallel agents for independent tasks
✅ Update progress tracker after every completion
✅ Write tests with code
✅ Handle errors explicitly
✅ Use TodoWrite tool actively

### DON'T:
❌ Deviate from architectural specs without approval
❌ Skip documentation updates
❌ Commit broken code
❌ Ignore failing tests
❌ Work on tasks with unresolved dependencies
❌ Forget to update progress tracker

---

## 📝 QUICK REFERENCE

### Key Paths
- **Docs:** `/docs/specifications/`
- **RAG:** `/rag/knowledge-base/`
- **Progress:** `/PROGRESS_TRACKER.md`
- **Roadmap:** `/IMPLEMENTATION_ROADMAP.md`
- **Backend:** `/ai-backend/`
- **Plugin:** `/minecraft-plugin/`

### Key Commands
```bash
# Backend
cd ai-backend
python -m pytest
python src/main.py

# Plugin
cd minecraft-plugin
mvn clean package
mvn test

# Database
psql -U postgres -d aimod_development
alembic upgrade head
```

### Tech Stack
- **Plugin:** Java 17, Spigot API 1.20.x
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy
- **Database:** PostgreSQL 15+, pgvector
- **AI:** Claude 3.5 Haiku (Anthropic)
- **Deployment:** Docker, Railway.app

---

## 🎬 READY TO START

You are now fully contextualized to begin development.

**Your first action should be:**

1. Read `/PROGRESS_TRACKER.md` to see current state
2. Check `/IMPLEMENTATION_ROADMAP.md` for current phase
3. Identify 2-3 parallel tasks from different tracks
4. Launch multiple specialized agents simultaneously
5. Begin implementation

**Remember:** Maximum parallelization, continuous progress tracking, strict spec compliance.

---

**Let's build this MVP efficiently with multi-agent parallel development!** 🚀

---

**END OF META-PROMPT**

*Use this prompt at the start of every development session to maintain context and coordination.*
