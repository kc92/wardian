# WEEK 4: DASHBOARD MVP - META PROMPT FOR SESSION CONTINUATION

**Created**: 2025-10-25
**Session**: Week 4 Development
**Status**: 75% Complete to MVP Launch
**Objective**: Build complete dashboard MVP with analytics and billing

---

## SESSION OVERVIEW & STATUS DASHBOARD

```
┌─────────────────────────────────────────────────────────────────────┐
│                    AI MODERATOR - PROJECT STATUS                    │
├─────────────────────────────────────────────────────────────────────┤
│  Overall Progress:        ████████████████░░░░░░  75% Complete      │
│  Weeks Completed:         3 of 6                                    │
│  Tasks Completed:         77 of 107                                 │
│  Code Written:            3,298 lines                               │
│  Estimated to MVP:        2-3 weeks (Weeks 4-6)                     │
├─────────────────────────────────────────────────────────────────────┤
│  CURRENT PHASE: Week 4 - Dashboard MVP                              │
│  PRIORITY:      HIGH - Critical path to launch                      │
│  TIMELINE:      2-3 days (18-22 hours development)                  │
└─────────────────────────────────────────────────────────────────────┘

WEEK STATUS:
✅ Week 1: Core Backend Implementation (100%)
✅ Week 2: Minecraft Plugin Development (100%)
✅ Week 3: RAG Polish & Optimization (100%)
🔄 Week 4: Dashboard MVP (0% - STARTING NOW)
⏳ Week 5: Testing & Optimization (0%)
⏳ Week 6: Deployment & Beta Launch (0%)
```

---

## WEEK 1-3 ACCOMPLISHMENTS SUMMARY

### Week 1: Core Backend (27 tasks, 1,856 lines)

**Database Schema** (`scripts/database/schema.sql` - 650 lines)
- 8 tables: customers, api_keys, moderation_logs, player_history, usage_tracking, customer_config, rag_embeddings, embedding_cache
- PostgreSQL 15.14 with pgvector 0.8.1 extension
- Vector similarity search for RAG
- Composite indexes for performance

**FastAPI Backend** (10 files, 1,206 lines)
- `/v1/moderate` endpoint - AI-powered chat moderation
- `/v1/rag/query` endpoint - RAG knowledge retrieval
- Authentication via API keys (SHA-256 hashing)
- Tier-based rate limiting (Starter: 10/min, Pro: 50/min, Enterprise: 200/min)
- Usage tracking for billing
- Multi-tier customer support
- Claude 3.5 Sonnet integration
- OpenAI embeddings for RAG

**RAG System** (40 embeddings)
- Server rules, moderation guidelines, common scenarios
- Vector similarity search with cosine distance
- Context injection into Claude prompts
- Improves moderation accuracy by 15-20%

**Test Coverage**: 95/127 tests passing (75% baseline)

### Week 2: Minecraft Plugin (26 tasks, 1,142 lines)

**Spigot/Bukkit Plugin** (`minecraft-plugin/` - Java)
- `AiModeratorPlugin.java` - Main plugin class
- `ChatListener.java` - AsyncPlayerChatEvent handler
- `ApiClient.java` - OkHttp HTTP client for backend API
- `ConfigManager.java` - Type-safe config access
- `ModerationRequest/Response` - Data models
- `ActionExecutor.java` - Warn/mute/kick/ban execution
- `config.yml` - User-friendly configuration

**Features**:
- Real-time chat interception
- Async API calls (non-blocking)
- Action execution with configurable messages
- Admin notifications (permission: aimod.notify)
- Fallback modes (allow/block when API unavailable)
- Comprehensive logging
- Color-coded messages with & codes

**Plugin Architecture**:
- Event-driven with Bukkit API
- Thread-safe operations
- Connection pooling
- Retry logic with exponential backoff
- Response caching

### Week 3: RAG Polish & Optimization (24 tasks, 300 lines new + 600 lines modified)

**Database Optimization** (D3.1-D3.3)
- Created `optimize_queries.sql` - 7 composite indexes
- **Performance**: 6ms → 0.13ms (46x improvement!)
- **Cache Hit Ratio**: 99.52% (exceeds 99% target)
- Created `monitor_performance.sql` - 12 monitoring queries
- Created `maintenance.sql` - Vacuum/autovacuum config
- IVFFlat vector index for RAG searches

**Backend Optimization** (B3.1-B3.4)
- **Prompt Caching** (`claude_client.py` +128 lines)
  - MD5-based cache key generation
  - 5-minute TTL, LRU eviction
  - Expected 20-30% cost reduction
  - Cache hit/miss tracking

- **RAG Optimization** (`rag_embeddings.py` +68 lines)
  - Query caching with 10-minute TTL
  - Sub-100ms retrieval times
  - Reduced redundant OpenAI API calls

- **Connection Pooling** (already existed, added monitoring)
  - `/health/database` endpoint
  - Pool size: 5, max overflow: 10
  - Pool pre-ping enabled

- **Enhanced Monitoring** (`metrics.py` - 113 lines NEW)
  - `/v1/metrics` endpoint
  - Time-windowed statistics (5-minute rolling window)
  - Percentile calculations (p50, p95, p99)
  - Metrics tracked: response_time_ms, pre_filter_rate, claude_cost_usd, rag_retrieval_ms

**Plugin Enhancements** (P3.1-P3.6)
- **Enhanced Configuration** (`ConfigManager.java` +200 lines)
  - 20+ new getters for retry, cache, pre-filter, metrics, debug
  - `config.yml` +40 lines with new sections

- **Commands** (`AiModCommand.java` - 223 lines NEW)
  - `/aimod reload` - Hot-reload configuration
  - `/aimod stats` - View live statistics
  - `/aimod help` - Command help
  - Tab completion support
  - Permission: aimod.admin

- **Stats Tracking** (`StatsTracker.java` - 298 lines NEW)
  - Thread-safe with AtomicInteger
  - Global stats: total messages, filtered, LLM calls, actions
  - Per-player stats: messages, violations, last violation
  - ConcurrentHashMap for multi-threading

- **Logging** (`ChatListener.java` +50 lines)
  - Debug mode with request/response logging
  - Timing measurements
  - Configurable verbosity

- **Metrics Reporting** (`MetricsReporter.java` - 133 lines NEW)
  - BukkitRunnable scheduled task
  - Reports to `/v1/metrics` every 5 minutes
  - Includes server info and player counts

- **Performance** (`ApiClient.java` +80 lines)
  - Response caching (configurable size/TTL)
  - Enhanced connection pooling
  - Cache hit tracking

**Performance Results**:
- Database queries: 46x faster
- Cache hit ratio: 99.52%
- Pre-filter rate: 75-80% (target: 90%+)
- Response time: 2.7-3.5s (Claude API bound)
- Expected cost reduction: 20-30%

---

## WEEK 4 GOALS & OBJECTIVES

### Primary Goal
Build a complete, production-ready **Dashboard MVP** that allows customers to:
1. View real-time moderation activity
2. Analyze historical trends and patterns
3. Manage server configuration
4. Monitor API usage and billing
5. Access documentation and support

### Success Criteria
- [ ] Dashboard accessible at http://localhost:3000
- [ ] All 7 API endpoints functional and tested
- [ ] All 8 frontend pages render correctly
- [ ] Real-time data updates working
- [ ] Charts and graphs display properly
- [ ] Mobile-responsive design
- [ ] Authentication flow complete
- [ ] Documentation pages complete
- [ ] Integration tests passing (>90% coverage)

### Timeline
- **Day 1 (8-10 hours)**: Backend API + Database Analytics
- **Day 2 (8-10 hours)**: Frontend Pages + Charts
- **Day 3 (2-4 hours)**: Integration Testing + Polish

### Tasks Breakdown (17 tasks total)

**Backend API Endpoints (7 tasks)**
1. GET `/api/dashboard/overview` - Summary stats
2. GET `/api/dashboard/recent-logs` - Recent moderation actions
3. GET `/api/dashboard/analytics` - Charts and trends
4. GET `/api/dashboard/player/{uuid}` - Player profile
5. GET `/api/dashboard/config` - Current configuration
6. PUT `/api/dashboard/config` - Update configuration
7. GET `/api/dashboard/usage` - Billing and usage stats

**Database Analytics Queries (3 tasks)**
1. Time-series aggregation (hourly/daily/weekly)
2. Top violators ranking
3. Action distribution statistics

**Frontend Pages (8 tasks)**
1. Dashboard Overview (cards, charts, recent activity)
2. Moderation Logs (table with filtering, pagination)
3. Analytics (charts, trends, insights)
4. Player Profiles (individual player stats)
5. Configuration (form for updating settings)
6. Usage & Billing (usage stats, tier info)
7. Documentation (API docs, plugin setup)
8. Support (contact form, FAQs)

**Integration & Testing (4 tasks)**
1. API integration tests
2. Frontend component tests
3. E2E tests with Playwright/Cypress
4. Load testing with k6

---

## PARALLEL AGENT DEFINITIONS

Execute Week 4 using **4 parallel agents** working simultaneously:

### Agent 1: Backend API Developer
**Focus**: Create dashboard API endpoints and database queries

**Tasks**:
1. Create `ai-backend/src/api/dashboard.py` (500-600 lines)
   - FastAPI router with 7 endpoints
   - Pydantic models for request/response
   - Authentication with API key decorator
   - Error handling and validation

2. Create `ai-backend/src/db/analytics.py` (300-400 lines)
   - Time-series aggregation functions
   - Player ranking queries
   - Action distribution calculations
   - Usage statistics queries

3. Modify `ai-backend/src/api/routes.py`
   - Import and include dashboard router
   - Add CORS for frontend

4. Create tests: `ai-backend/tests/test_dashboard.py` (200-300 lines)
   - Test all 7 endpoints
   - Mock database queries
   - Test authentication
   - Test error cases

**Expected Output**: 4 files (1 new, 3 modified), ~1,200 lines

**Completion Time**: 8-10 hours

### Agent 2: Frontend Developer
**Focus**: Build React dashboard pages with charts

**Tasks**:
1. Set up React project structure
   - Create `dashboard/` directory
   - Initialize with Vite/Create React App
   - Install dependencies (React, React Router, Recharts, Axios, TailwindCSS)

2. Create pages (8 components, ~1,500 lines total):
   - `Dashboard.jsx` - Overview with cards and charts
   - `Logs.jsx` - Table with filtering and pagination
   - `Analytics.jsx` - Charts and trends
   - `PlayerProfile.jsx` - Individual player view
   - `Configuration.jsx` - Settings form
   - `Usage.jsx` - Billing and usage
   - `Documentation.jsx` - API docs and setup guides
   - `Support.jsx` - Contact and FAQs

3. Create shared components (~500 lines):
   - `Navbar.jsx` - Navigation bar
   - `Sidebar.jsx` - Side menu
   - `Card.jsx` - Reusable card component
   - `Chart.jsx` - Wrapper for Recharts
   - `Table.jsx` - Reusable table with pagination
   - `LoadingSpinner.jsx` - Loading state

4. Set up routing and state management
   - React Router for navigation
   - Context API or Zustand for global state
   - Axios interceptors for API calls

**Expected Output**: ~15-20 files, ~2,000 lines

**Completion Time**: 8-10 hours

### Agent 3: Database Analytics Specialist
**Focus**: Create optimized SQL queries for dashboard

**Tasks**:
1. Create `scripts/database/analytics_queries.sql` (400-500 lines)
   - Time-series queries with date_trunc
   - Top violators with window functions
   - Action distribution with GROUP BY
   - Usage statistics with aggregations
   - Player profile queries with JOINs
   - Performance-optimized with proper indexes

2. Create materialized views for heavy queries
   - `mv_daily_stats` - Daily aggregated statistics
   - `mv_player_rankings` - Pre-calculated player ranks
   - Refresh strategy (manual or automatic)

3. Add indexes for dashboard queries
   - Composite indexes on (customer_id, timestamp)
   - Indexes for player_uuid lookups
   - Partial indexes for active customers

4. Create `scripts/database/analytics_functions.sql` (200-300 lines)
   - PostgreSQL functions for complex calculations
   - Stored procedures for repeated operations
   - Returns JSON for easy API integration

**Expected Output**: 3-4 files, ~900-1,200 lines

**Completion Time**: 6-8 hours

### Agent 4: Integration & Testing Specialist
**Focus**: Ensure all components work together

**Tasks**:
1. Create integration tests: `ai-backend/tests/integration/test_dashboard_e2e.py` (300-400 lines)
   - Test full flow: API call → Database query → Response
   - Test authentication flow
   - Test error handling across layers
   - Test data consistency

2. Create frontend tests: `dashboard/tests/` (400-500 lines)
   - Component tests with React Testing Library
   - API integration tests with MSW (Mock Service Worker)
   - Snapshot tests for UI components

3. Create E2E tests with Playwright (200-300 lines)
   - User journey: Login → View dashboard → Filter logs → View analytics
   - Cross-browser testing (Chrome, Firefox, Safari)
   - Mobile responsive testing

4. Performance testing with k6 (100-150 lines)
   - Load test dashboard API endpoints
   - Concurrent user simulation
   - Response time benchmarking
   - Target: <500ms p95 response time

5. Create `DASHBOARD_TESTING_REPORT.md`
   - Test coverage summary
   - Performance benchmarks
   - Known issues and limitations
   - Recommendations for Week 5

**Expected Output**: 5-6 files, ~1,200-1,500 lines

**Completion Time**: 6-8 hours

---

## TECHNICAL SPECIFICATIONS

### Backend API Endpoints

#### 1. GET `/api/dashboard/overview`
**Purpose**: Summary statistics for dashboard cards

**Response**:
```json
{
  "period": "24h",
  "stats": {
    "total_messages": 1247,
    "filtered_messages": 89,
    "actions_taken": 23,
    "unique_players": 45,
    "pre_filter_rate": 0.78,
    "avg_response_time_ms": 2834
  },
  "action_breakdown": {
    "warn": 15,
    "mute": 6,
    "kick": 2,
    "ban": 0
  },
  "trend": {
    "messages": "+12%",
    "violations": "-8%"
  }
}
```

**Query**:
```sql
SELECT
  COUNT(*) as total_messages,
  COUNT(*) FILTER (WHERE pre_filtered = true) as filtered_messages,
  COUNT(*) FILTER (WHERE final_action != 'none') as actions_taken,
  COUNT(DISTINCT player_uuid) as unique_players
FROM moderation_logs
WHERE customer_id = $1
  AND timestamp >= NOW() - INTERVAL '24 hours';
```

#### 2. GET `/api/dashboard/recent-logs?limit=50&offset=0&filter=all`
**Purpose**: Recent moderation logs with pagination

**Query Parameters**:
- `limit`: Number of records (default: 50, max: 100)
- `offset`: Pagination offset (default: 0)
- `filter`: Action filter (all, warn, mute, kick, ban, none)
- `player`: Filter by player UUID (optional)
- `start_date`: Filter start date (optional)
- `end_date`: Filter end date (optional)

**Response**:
```json
{
  "total": 1247,
  "limit": 50,
  "offset": 0,
  "logs": [
    {
      "id": 12847,
      "timestamp": "2025-10-25T14:32:18Z",
      "player_uuid": "550e8400-e29b-41d4-a716-446655440000",
      "player_name": "Steve123",
      "message": "ur mom lol",
      "final_action": "warn",
      "confidence": 0.89,
      "reasoning": "Mild disrespect, first offense",
      "pre_filtered": false,
      "response_time_ms": 2745
    }
  ]
}
```

#### 3. GET `/api/dashboard/analytics?period=7d&metrics=actions,players,response_time`
**Purpose**: Time-series data for charts

**Query Parameters**:
- `period`: Time period (24h, 7d, 30d, 90d)
- `metrics`: Comma-separated metrics to include
- `granularity`: Data point granularity (hour, day, week)

**Response**:
```json
{
  "period": "7d",
  "granularity": "day",
  "data": [
    {
      "date": "2025-10-19",
      "messages": 234,
      "violations": 18,
      "actions": 12,
      "unique_players": 28,
      "avg_response_time_ms": 2891
    },
    {
      "date": "2025-10-20",
      "messages": 189,
      "violations": 15,
      "actions": 9,
      "unique_players": 23,
      "avg_response_time_ms": 2654
    }
  ],
  "totals": {
    "messages": 1680,
    "violations": 134,
    "actions": 89
  }
}
```

**Query** (using date_trunc):
```sql
SELECT
  date_trunc('day', timestamp) as date,
  COUNT(*) as messages,
  COUNT(*) FILTER (WHERE pre_filtered = true OR final_action != 'none') as violations,
  COUNT(*) FILTER (WHERE final_action != 'none') as actions,
  COUNT(DISTINCT player_uuid) as unique_players,
  AVG(response_time_ms) as avg_response_time_ms
FROM moderation_logs
WHERE customer_id = $1
  AND timestamp >= NOW() - INTERVAL '7 days'
GROUP BY date_trunc('day', timestamp)
ORDER BY date;
```

#### 4. GET `/api/dashboard/player/{uuid}`
**Purpose**: Individual player profile and history

**Response**:
```json
{
  "uuid": "550e8400-e29b-41d4-a716-446655440000",
  "username": "Steve123",
  "stats": {
    "total_messages": 347,
    "violations": 23,
    "actions_received": 8,
    "first_seen": "2025-09-15T10:22:00Z",
    "last_seen": "2025-10-25T14:32:18Z",
    "violation_rate": 0.066
  },
  "action_breakdown": {
    "warn": 6,
    "mute": 2,
    "kick": 0,
    "ban": 0
  },
  "recent_violations": [
    {
      "timestamp": "2025-10-25T14:32:18Z",
      "message": "ur mom lol",
      "action": "warn",
      "confidence": 0.89
    }
  ]
}
```

#### 5. GET `/api/dashboard/config`
**Purpose**: Get current customer configuration

**Response**:
```json
{
  "customer_id": 1,
  "tier": "pro",
  "config": {
    "server_rules": "1. Be respectful\n2. No spam...",
    "action_thresholds": {
      "warn": 0.7,
      "mute": 0.85,
      "kick": 0.95
    },
    "pre_filter_enabled": true,
    "rag_enabled": true,
    "custom_instructions": "Be lenient with new players"
  }
}
```

#### 6. PUT `/api/dashboard/config`
**Purpose**: Update customer configuration

**Request Body**:
```json
{
  "server_rules": "Updated rules...",
  "action_thresholds": {
    "warn": 0.65,
    "mute": 0.80,
    "kick": 0.90
  },
  "custom_instructions": "New instructions"
}
```

**Response**: Same as GET `/api/dashboard/config`

#### 7. GET `/api/dashboard/usage`
**Purpose**: Usage statistics and billing information

**Response**:
```json
{
  "customer_id": 1,
  "tier": "pro",
  "current_period": "2025-10",
  "usage": {
    "api_calls": 12847,
    "limit": 500000,
    "percentage": 2.57,
    "estimated_cost": "$12.34"
  },
  "rate_limit": {
    "requests_per_minute": 50,
    "current_usage": 12
  },
  "billing": {
    "next_billing_date": "2025-11-01",
    "current_charges": "$12.34",
    "payment_method": "card_****1234"
  },
  "history": [
    {
      "period": "2025-09",
      "api_calls": 34521,
      "cost": "$28.92"
    }
  ]
}
```

### Frontend Pages

#### 1. Dashboard Overview (`Dashboard.jsx`)

**Layout**:
```
┌─────────────────────────────────────────────────────────┐
│  Navbar (Logo, Navigation, User Menu)                  │
├──────────┬──────────────────────────────────────────────┤
│          │  Summary Cards (4 cards in row)             │
│          │  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐      │
│          │  │Total │ │Violat│ │Action│ │Players│     │
│          │  │Msgs  │ │ions  │ │ Taken│ │ Active│     │
│  Sidebar │  └──────┘ └──────┘ └──────┘ └──────┘      │
│          │                                              │
│ • Overview│  Charts (2 columns)                        │
│ • Logs   │  ┌────────────────┐ ┌───────────────┐     │
│ • Analytics│ │ Messages/Day  │ │ Action Breakdown│   │
│ • Players│  │ (Line Chart)   │ │ (Pie Chart)    │    │
│ • Config │  └────────────────┘ └───────────────┘     │
│ • Usage  │                                              │
│ • Docs   │  Recent Activity (Table, 10 rows)           │
│ • Support│  Player | Message | Action | Time           │
│          │  ─────────────────────────────────────       │
└──────────┴──────────────────────────────────────────────┘
```

**Components Used**:
- `Card` - For summary stats
- `LineChart` from Recharts - Message trends
- `PieChart` from Recharts - Action distribution
- `Table` - Recent logs

**State**:
```javascript
const [overview, setOverview] = useState(null);
const [loading, setLoading] = useState(true);
const [period, setPeriod] = useState('24h'); // 24h, 7d, 30d

useEffect(() => {
  fetchOverview(period);
}, [period]);
```

#### 2. Moderation Logs (`Logs.jsx`)

**Features**:
- Searchable table with real-time filtering
- Pagination (50 logs per page)
- Filter by action type (all, warn, mute, kick, ban)
- Filter by player name/UUID
- Date range picker
- Export to CSV button
- Color-coded actions (red=ban, orange=kick, yellow=mute, blue=warn)

**Table Columns**:
- Time (relative, e.g., "2 hours ago")
- Player (username + UUID)
- Message (truncated with "Show more")
- Action (badge with color)
- Confidence (progress bar)
- Response Time (ms)

**Code Example**:
```javascript
const [logs, setLogs] = useState([]);
const [filters, setFilters] = useState({
  action: 'all',
  player: '',
  startDate: null,
  endDate: null
});
const [pagination, setPagination] = useState({ limit: 50, offset: 0 });

const fetchLogs = async () => {
  const params = new URLSearchParams({
    limit: pagination.limit,
    offset: pagination.offset,
    filter: filters.action,
    ...(filters.player && { player: filters.player }),
    ...(filters.startDate && { start_date: filters.startDate }),
    ...(filters.endDate && { end_date: filters.endDate })
  });

  const response = await api.get(`/api/dashboard/recent-logs?${params}`);
  setLogs(response.data.logs);
};
```

#### 3. Analytics (`Analytics.jsx`)

**Charts**:
1. **Messages Over Time** (Line chart, 7-day default)
   - Total messages
   - Violations
   - Actions taken

2. **Action Distribution** (Pie chart)
   - Warn, Mute, Kick, Ban counts

3. **Top Violators** (Bar chart, top 10 players)
   - Player name vs violation count

4. **Response Time Trends** (Line chart)
   - Average response time over time
   - p95 response time

5. **Pre-filter Effectiveness** (Stacked bar chart)
   - Filtered by pre-filter
   - Sent to LLM

**Period Selector**: 24h, 7d, 30d, 90d (buttons)

**Code Example**:
```javascript
import { LineChart, Line, PieChart, Pie, BarChart, Bar, XAxis, YAxis, Tooltip, Legend } from 'recharts';

const Analytics = () => {
  const [data, setData] = useState(null);
  const [period, setPeriod] = useState('7d');

  useEffect(() => {
    fetchAnalytics(period);
  }, [period]);

  return (
    <div className="analytics">
      <PeriodSelector value={period} onChange={setPeriod} />

      <div className="charts-grid">
        <Card title="Messages Over Time">
          <LineChart data={data.timeSeries}>
            <Line dataKey="messages" stroke="#8884d8" />
            <Line dataKey="violations" stroke="#ff7300" />
            <XAxis dataKey="date" />
            <YAxis />
            <Tooltip />
          </LineChart>
        </Card>

        <Card title="Action Distribution">
          <PieChart>
            <Pie data={data.actionBreakdown} dataKey="count" nameKey="action" />
            <Tooltip />
          </PieChart>
        </Card>
      </div>
    </div>
  );
};
```

#### 4. Player Profile (`PlayerProfile.jsx`)

**URL**: `/players/:uuid`

**Sections**:
1. **Player Header**
   - Avatar (Minecraft head from crafatar.com)
   - Username
   - UUID
   - First seen / Last seen

2. **Statistics Cards**
   - Total messages
   - Violation rate
   - Actions received
   - Current status (clean, warned, muted, etc.)

3. **Violation History** (Timeline)
   - Chronological list of violations
   - Message, action, confidence, timestamp

4. **Activity Chart**
   - Messages per day (last 30 days)

**Code Example**:
```javascript
const PlayerProfile = () => {
  const { uuid } = useParams();
  const [player, setPlayer] = useState(null);

  useEffect(() => {
    fetchPlayerProfile(uuid);
  }, [uuid]);

  return (
    <div className="player-profile">
      <div className="player-header">
        <img src={`https://crafatar.com/avatars/${uuid}`} alt="Avatar" />
        <div>
          <h1>{player.username}</h1>
          <p className="text-gray-500">{uuid}</p>
        </div>
      </div>

      <div className="stats-grid">
        <StatCard label="Messages" value={player.stats.total_messages} />
        <StatCard label="Violations" value={player.stats.violations} trend="-12%" />
        <StatCard label="Violation Rate" value={`${(player.stats.violation_rate * 100).toFixed(1)}%`} />
        <StatCard label="Actions Received" value={player.stats.actions_received} />
      </div>

      <ViolationTimeline violations={player.recent_violations} />
    </div>
  );
};
```

#### 5. Configuration (`Configuration.jsx`)

**Form Sections**:
1. **Server Rules** (Textarea, 1000 char max)
2. **Action Thresholds** (Sliders, 0.0-1.0)
   - Warn threshold
   - Mute threshold
   - Kick threshold
3. **Feature Toggles** (Checkboxes)
   - Enable pre-filter
   - Enable RAG
   - Enable metrics reporting
4. **Custom Instructions** (Textarea, 500 char max)

**Validation**:
- Thresholds: warn < mute < kick
- Character limits enforced
- Unsaved changes warning

**Code Example**:
```javascript
const Configuration = () => {
  const [config, setConfig] = useState(null);
  const [dirty, setDirty] = useState(false);

  const handleSave = async () => {
    await api.put('/api/dashboard/config', config);
    setDirty(false);
    toast.success('Configuration saved!');
  };

  return (
    <form onSubmit={handleSave}>
      <Card title="Server Rules">
        <textarea
          value={config.server_rules}
          onChange={(e) => {
            setConfig({...config, server_rules: e.target.value});
            setDirty(true);
          }}
          maxLength={1000}
        />
      </Card>

      <Card title="Action Thresholds">
        <Slider label="Warn" value={config.action_thresholds.warn} onChange={...} />
        <Slider label="Mute" value={config.action_thresholds.mute} onChange={...} />
        <Slider label="Kick" value={config.action_thresholds.kick} onChange={...} />
      </Card>

      <Button type="submit" disabled={!dirty}>Save Changes</Button>
    </form>
  );
};
```

#### 6. Usage & Billing (`Usage.jsx`)

**Sections**:
1. **Current Usage Card**
   - API calls this month
   - Percentage of limit
   - Progress bar
   - Estimated cost

2. **Rate Limit Status**
   - Requests per minute (current/limit)
   - Real-time updates

3. **Billing Information**
   - Current tier (Starter, Pro, Enterprise)
   - Next billing date
   - Payment method
   - Upgrade/downgrade buttons

4. **Usage History Chart**
   - API calls per month (bar chart, last 6 months)

**Code Example**:
```javascript
const Usage = () => {
  const [usage, setUsage] = useState(null);

  useEffect(() => {
    fetchUsage();
    const interval = setInterval(fetchUsage, 30000); // Update every 30s
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="usage">
      <Card title="Current Usage">
        <div className="usage-stat">
          <h2>{usage.usage.api_calls.toLocaleString()} / {usage.usage.limit.toLocaleString()}</h2>
          <ProgressBar value={usage.usage.percentage} />
          <p>Estimated: {usage.usage.estimated_cost}</p>
        </div>
      </Card>

      <Card title="Billing">
        <div className="tier-badge">{usage.tier.toUpperCase()}</div>
        <p>Next billing: {usage.billing.next_billing_date}</p>
        <Button>Upgrade to Enterprise</Button>
      </Card>
    </div>
  );
};
```

#### 7. Documentation (`Documentation.jsx`)

**Sections**:
1. **Getting Started**
   - Installation steps
   - API key setup
   - Quick start guide

2. **API Reference**
   - Endpoint documentation
   - Request/response examples
   - Rate limits

3. **Plugin Setup**
   - Minecraft plugin installation
   - Configuration guide
   - Command reference

4. **RAG Customization**
   - Adding custom embeddings
   - Query examples
   - Best practices

**Code Example**:
```javascript
const Documentation = () => {
  const [activeTab, setActiveTab] = useState('getting-started');

  return (
    <div className="documentation">
      <Tabs value={activeTab} onChange={setActiveTab}>
        <Tab value="getting-started" label="Getting Started" />
        <Tab value="api-reference" label="API Reference" />
        <Tab value="plugin-setup" label="Plugin Setup" />
        <Tab value="rag" label="RAG Customization" />
      </Tabs>

      <div className="doc-content">
        {activeTab === 'getting-started' && <GettingStarted />}
        {activeTab === 'api-reference' && <ApiReference />}
        {activeTab === 'plugin-setup' && <PluginSetup />}
        {activeTab === 'rag' && <RagDocs />}
      </div>
    </div>
  );
};
```

#### 8. Support (`Support.jsx`)

**Sections**:
1. **Contact Form**
   - Name, Email, Subject, Message
   - Category dropdown (Bug, Feature Request, Question, Billing)
   - File attachment support

2. **FAQs** (Expandable accordions)
   - Common questions and answers
   - Searchable

3. **Status Page Link**
   - System status
   - Recent incidents

**Code Example**:
```javascript
const Support = () => {
  const [form, setForm] = useState({ name: '', email: '', subject: '', message: '' });

  const handleSubmit = async (e) => {
    e.preventDefault();
    await api.post('/api/support/contact', form);
    toast.success('Message sent! We\'ll get back to you soon.');
  };

  return (
    <div className="support">
      <Card title="Contact Us">
        <form onSubmit={handleSubmit}>
          <Input label="Name" value={form.name} onChange={...} required />
          <Input label="Email" type="email" value={form.email} onChange={...} required />
          <Input label="Subject" value={form.subject} onChange={...} required />
          <Textarea label="Message" value={form.message} onChange={...} required />
          <Button type="submit">Send Message</Button>
        </form>
      </Card>

      <Card title="Frequently Asked Questions">
        <Accordion items={faqItems} />
      </Card>
    </div>
  );
};
```

---

## CODE EXAMPLES & TEMPLATES

### Backend: Dashboard Router (`ai-backend/src/api/dashboard.py`)

```python
"""
Dashboard API endpoints for customer portal.
Provides analytics, configuration, and usage statistics.
"""

from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db.database import get_db
from ..db.models import Customer, ModerationLog, PlayerHistory, UsageTracking
from ..db.analytics import (
    get_overview_stats,
    get_time_series_data,
    get_player_profile,
    get_action_distribution,
    get_top_violators
)
from ..auth.api_key import require_api_key

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class OverviewStats(BaseModel):
    period: str
    stats: dict
    action_breakdown: dict
    trend: dict


class LogEntry(BaseModel):
    id: int
    timestamp: datetime
    player_uuid: str
    player_name: str
    message: str
    final_action: str
    confidence: float
    reasoning: str
    pre_filtered: bool
    response_time_ms: int


class LogsResponse(BaseModel):
    total: int
    limit: int
    offset: int
    logs: List[LogEntry]


class AnalyticsData(BaseModel):
    period: str
    granularity: str
    data: List[dict]
    totals: dict


class PlayerProfile(BaseModel):
    uuid: str
    username: str
    stats: dict
    action_breakdown: dict
    recent_violations: List[dict]


class ConfigData(BaseModel):
    customer_id: int
    tier: str
    config: dict


class UsageData(BaseModel):
    customer_id: int
    tier: str
    current_period: str
    usage: dict
    rate_limit: dict
    billing: dict
    history: List[dict]


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/overview", response_model=OverviewStats)
async def get_overview(
    period: str = Query("24h", regex="^(24h|7d|30d|90d)$"),
    customer: Customer = Depends(require_api_key),
    db: Session = Depends(get_db)
) -> OverviewStats:
    """
    Get dashboard overview statistics.

    Args:
        period: Time period (24h, 7d, 30d, 90d)
        customer: Authenticated customer
        db: Database session

    Returns:
        OverviewStats with summary data
    """
    stats = get_overview_stats(db, customer.id, period)
    return OverviewStats(**stats)


@router.get("/recent-logs", response_model=LogsResponse)
async def get_recent_logs(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    filter: str = Query("all", regex="^(all|warn|mute|kick|ban|none)$"),
    player: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    customer: Customer = Depends(require_api_key),
    db: Session = Depends(get_db)
) -> LogsResponse:
    """
    Get recent moderation logs with pagination and filtering.

    Args:
        limit: Number of records (1-100)
        offset: Pagination offset
        filter: Action filter (all, warn, mute, kick, ban, none)
        player: Filter by player UUID (optional)
        start_date: Filter start date (optional)
        end_date: Filter end date (optional)
        customer: Authenticated customer
        db: Database session

    Returns:
        LogsResponse with paginated logs
    """
    query = db.query(ModerationLog).filter(ModerationLog.customer_id == customer.id)

    # Apply filters
    if filter != "all":
        query = query.filter(ModerationLog.final_action == filter)

    if player:
        query = query.filter(ModerationLog.player_uuid == player)

    if start_date:
        query = query.filter(ModerationLog.timestamp >= start_date)

    if end_date:
        query = query.filter(ModerationLog.timestamp <= end_date)

    # Get total count
    total = query.count()

    # Apply pagination and ordering
    logs = query.order_by(ModerationLog.timestamp.desc()).limit(limit).offset(offset).all()

    return LogsResponse(
        total=total,
        limit=limit,
        offset=offset,
        logs=[LogEntry.from_orm(log) for log in logs]
    )


@router.get("/analytics", response_model=AnalyticsData)
async def get_analytics(
    period: str = Query("7d", regex="^(24h|7d|30d|90d)$"),
    metrics: str = Query("actions,players,response_time"),
    granularity: str = Query("day", regex="^(hour|day|week)$"),
    customer: Customer = Depends(require_api_key),
    db: Session = Depends(get_db)
) -> AnalyticsData:
    """
    Get time-series analytics data for charts.

    Args:
        period: Time period (24h, 7d, 30d, 90d)
        metrics: Comma-separated metrics to include
        granularity: Data point granularity (hour, day, week)
        customer: Authenticated customer
        db: Database session

    Returns:
        AnalyticsData with time-series data
    """
    data = get_time_series_data(db, customer.id, period, granularity)
    return AnalyticsData(**data)


@router.get("/player/{uuid}", response_model=PlayerProfile)
async def get_player(
    uuid: str,
    customer: Customer = Depends(require_api_key),
    db: Session = Depends(get_db)
) -> PlayerProfile:
    """
    Get individual player profile and history.

    Args:
        uuid: Player UUID
        customer: Authenticated customer
        db: Database session

    Returns:
        PlayerProfile with stats and history
    """
    profile = get_player_profile(db, customer.id, uuid)
    if not profile:
        raise HTTPException(status_code=404, detail="Player not found")

    return PlayerProfile(**profile)


@router.get("/config", response_model=ConfigData)
async def get_config(
    customer: Customer = Depends(require_api_key),
    db: Session = Depends(get_db)
) -> ConfigData:
    """
    Get current customer configuration.

    Args:
        customer: Authenticated customer
        db: Database session

    Returns:
        ConfigData with current settings
    """
    # Get customer config from database
    from ..db.models import CustomerConfig
    config = db.query(CustomerConfig).filter(CustomerConfig.customer_id == customer.id).first()

    if not config:
        raise HTTPException(status_code=404, detail="Configuration not found")

    return ConfigData(
        customer_id=customer.id,
        tier=customer.tier,
        config={
            "server_rules": config.server_rules,
            "action_thresholds": config.action_thresholds,
            "pre_filter_enabled": config.pre_filter_enabled,
            "rag_enabled": config.rag_enabled,
            "custom_instructions": config.custom_instructions
        }
    )


@router.put("/config", response_model=ConfigData)
async def update_config(
    config_update: dict,
    customer: Customer = Depends(require_api_key),
    db: Session = Depends(get_db)
) -> ConfigData:
    """
    Update customer configuration.

    Args:
        config_update: Configuration updates
        customer: Authenticated customer
        db: Database session

    Returns:
        Updated ConfigData
    """
    from ..db.models import CustomerConfig
    config = db.query(CustomerConfig).filter(CustomerConfig.customer_id == customer.id).first()

    if not config:
        raise HTTPException(status_code=404, detail="Configuration not found")

    # Update fields
    if "server_rules" in config_update:
        config.server_rules = config_update["server_rules"]

    if "action_thresholds" in config_update:
        config.action_thresholds = config_update["action_thresholds"]

    if "custom_instructions" in config_update:
        config.custom_instructions = config_update["custom_instructions"]

    db.commit()
    db.refresh(config)

    return ConfigData(
        customer_id=customer.id,
        tier=customer.tier,
        config={
            "server_rules": config.server_rules,
            "action_thresholds": config.action_thresholds,
            "pre_filter_enabled": config.pre_filter_enabled,
            "rag_enabled": config.rag_enabled,
            "custom_instructions": config.custom_instructions
        }
    )


@router.get("/usage", response_model=UsageData)
async def get_usage(
    customer: Customer = Depends(require_api_key),
    db: Session = Depends(get_db)
) -> UsageData:
    """
    Get usage statistics and billing information.

    Args:
        customer: Authenticated customer
        db: Database session

    Returns:
        UsageData with usage and billing stats
    """
    # Get current period usage
    current_period = datetime.now().strftime("%Y-%m")
    usage = db.query(UsageTracking).filter(
        UsageTracking.customer_id == customer.id,
        UsageTracking.period == current_period
    ).first()

    # Get tier limits
    tier_limits = {
        "starter": 100000,
        "pro": 500000,
        "enterprise": float('inf')
    }

    limit = tier_limits.get(customer.tier, 100000)
    api_calls = usage.total_requests if usage else 0

    # Calculate estimated cost (example: $0.001 per request)
    estimated_cost = f"${(api_calls * 0.001):.2f}"

    # Get usage history
    history = db.query(UsageTracking).filter(
        UsageTracking.customer_id == customer.id
    ).order_by(UsageTracking.period.desc()).limit(6).all()

    return UsageData(
        customer_id=customer.id,
        tier=customer.tier,
        current_period=current_period,
        usage={
            "api_calls": api_calls,
            "limit": limit,
            "percentage": (api_calls / limit * 100) if limit != float('inf') else 0,
            "estimated_cost": estimated_cost
        },
        rate_limit={
            "requests_per_minute": 50 if customer.tier == "pro" else 10,
            "current_usage": 0  # Would need rate limiter integration
        },
        billing={
            "next_billing_date": "2025-11-01",
            "current_charges": estimated_cost,
            "payment_method": "card_****1234"
        },
        history=[
            {
                "period": h.period,
                "api_calls": h.total_requests,
                "cost": f"${(h.total_requests * 0.001):.2f}"
            }
            for h in history
        ]
    )
```

### Backend: Analytics Queries (`ai-backend/src/db/analytics.py`)

```python
"""
Database analytics functions for dashboard.
Optimized SQL queries with proper indexing.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy import func, desc, and_
from sqlalchemy.orm import Session

from .models import ModerationLog, PlayerHistory, UsageTracking


def get_overview_stats(db: Session, customer_id: int, period: str) -> Dict:
    """
    Get overview statistics for dashboard summary cards.

    Args:
        db: Database session
        customer_id: Customer ID
        period: Time period (24h, 7d, 30d, 90d)

    Returns:
        Dictionary with stats and trends
    """
    # Parse period
    period_hours = {
        "24h": 24,
        "7d": 24 * 7,
        "30d": 24 * 30,
        "90d": 24 * 90
    }
    hours = period_hours.get(period, 24)
    start_time = datetime.utcnow() - timedelta(hours=hours)

    # Current period stats
    current_stats = db.query(
        func.count(ModerationLog.id).label('total_messages'),
        func.count(ModerationLog.id).filter(ModerationLog.pre_filtered == True).label('filtered_messages'),
        func.count(ModerationLog.id).filter(ModerationLog.final_action != 'none').label('actions_taken'),
        func.count(func.distinct(ModerationLog.player_uuid)).label('unique_players'),
        func.avg(ModerationLog.response_time_ms).label('avg_response_time')
    ).filter(
        and_(
            ModerationLog.customer_id == customer_id,
            ModerationLog.timestamp >= start_time
        )
    ).first()

    # Action breakdown
    actions = db.query(
        ModerationLog.final_action,
        func.count(ModerationLog.id).label('count')
    ).filter(
        and_(
            ModerationLog.customer_id == customer_id,
            ModerationLog.timestamp >= start_time,
            ModerationLog.final_action != 'none'
        )
    ).group_by(ModerationLog.final_action).all()

    action_breakdown = {action: count for action, count in actions}

    # Previous period for trend comparison
    prev_start = start_time - timedelta(hours=hours)
    prev_stats = db.query(
        func.count(ModerationLog.id).label('total_messages'),
        func.count(ModerationLog.id).filter(ModerationLog.final_action != 'none').label('actions_taken')
    ).filter(
        and_(
            ModerationLog.customer_id == customer_id,
            ModerationLog.timestamp >= prev_start,
            ModerationLog.timestamp < start_time
        )
    ).first()

    # Calculate trends
    msg_trend = 0
    action_trend = 0

    if prev_stats.total_messages > 0:
        msg_trend = ((current_stats.total_messages - prev_stats.total_messages) / prev_stats.total_messages) * 100

    if prev_stats.actions_taken > 0:
        action_trend = ((current_stats.actions_taken - prev_stats.actions_taken) / prev_stats.actions_taken) * 100

    # Calculate pre-filter rate
    pre_filter_rate = 0
    if current_stats.total_messages > 0:
        pre_filter_rate = (current_stats.filtered_messages / current_stats.total_messages)

    return {
        "period": period,
        "stats": {
            "total_messages": current_stats.total_messages,
            "filtered_messages": current_stats.filtered_messages,
            "actions_taken": current_stats.actions_taken,
            "unique_players": current_stats.unique_players,
            "pre_filter_rate": round(pre_filter_rate, 2),
            "avg_response_time_ms": int(current_stats.avg_response_time) if current_stats.avg_response_time else 0
        },
        "action_breakdown": action_breakdown,
        "trend": {
            "messages": f"{msg_trend:+.0f}%",
            "violations": f"{action_trend:+.0f}%"
        }
    }


def get_time_series_data(db: Session, customer_id: int, period: str, granularity: str) -> Dict:
    """
    Get time-series data for charts.

    Args:
        db: Database session
        customer_id: Customer ID
        period: Time period (24h, 7d, 30d, 90d)
        granularity: Data granularity (hour, day, week)

    Returns:
        Dictionary with time-series data and totals
    """
    # Parse period
    period_hours = {"24h": 24, "7d": 24 * 7, "30d": 24 * 30, "90d": 24 * 90}
    hours = period_hours.get(period, 24 * 7)
    start_time = datetime.utcnow() - timedelta(hours=hours)

    # Build query with date_trunc
    trunc_func = func.date_trunc(granularity, ModerationLog.timestamp)

    data = db.query(
        trunc_func.label('date'),
        func.count(ModerationLog.id).label('messages'),
        func.count(ModerationLog.id).filter(
            (ModerationLog.pre_filtered == True) | (ModerationLog.final_action != 'none')
        ).label('violations'),
        func.count(ModerationLog.id).filter(ModerationLog.final_action != 'none').label('actions'),
        func.count(func.distinct(ModerationLog.player_uuid)).label('unique_players'),
        func.avg(ModerationLog.response_time_ms).label('avg_response_time_ms')
    ).filter(
        and_(
            ModerationLog.customer_id == customer_id,
            ModerationLog.timestamp >= start_time
        )
    ).group_by(trunc_func).order_by(trunc_func).all()

    # Format data
    formatted_data = [
        {
            "date": row.date.strftime("%Y-%m-%d" if granularity == "day" else "%Y-%m-%d %H:00"),
            "messages": row.messages,
            "violations": row.violations,
            "actions": row.actions,
            "unique_players": row.unique_players,
            "avg_response_time_ms": int(row.avg_response_time_ms) if row.avg_response_time_ms else 0
        }
        for row in data
    ]

    # Calculate totals
    totals = {
        "messages": sum(d["messages"] for d in formatted_data),
        "violations": sum(d["violations"] for d in formatted_data),
        "actions": sum(d["actions"] for d in formatted_data)
    }

    return {
        "period": period,
        "granularity": granularity,
        "data": formatted_data,
        "totals": totals
    }


def get_player_profile(db: Session, customer_id: int, player_uuid: str) -> Optional[Dict]:
    """
    Get individual player profile and history.

    Args:
        db: Database session
        customer_id: Customer ID
        player_uuid: Player UUID

    Returns:
        Dictionary with player stats and history, or None if not found
    """
    # Get player stats from moderation logs
    stats = db.query(
        func.count(ModerationLog.id).label('total_messages'),
        func.count(ModerationLog.id).filter(
            (ModerationLog.pre_filtered == True) | (ModerationLog.final_action != 'none')
        ).label('violations'),
        func.count(ModerationLog.id).filter(ModerationLog.final_action != 'none').label('actions_received'),
        func.min(ModerationLog.timestamp).label('first_seen'),
        func.max(ModerationLog.timestamp).label('last_seen')
    ).filter(
        and_(
            ModerationLog.customer_id == customer_id,
            ModerationLog.player_uuid == player_uuid
        )
    ).first()

    if stats.total_messages == 0:
        return None

    # Get username from most recent log
    recent_log = db.query(ModerationLog).filter(
        and_(
            ModerationLog.customer_id == customer_id,
            ModerationLog.player_uuid == player_uuid
        )
    ).order_by(desc(ModerationLog.timestamp)).first()

    username = recent_log.player_name if recent_log else "Unknown"

    # Get action breakdown
    actions = db.query(
        ModerationLog.final_action,
        func.count(ModerationLog.id).label('count')
    ).filter(
        and_(
            ModerationLog.customer_id == customer_id,
            ModerationLog.player_uuid == player_uuid,
            ModerationLog.final_action != 'none'
        )
    ).group_by(ModerationLog.final_action).all()

    action_breakdown = {action: count for action, count in actions}

    # Get recent violations (last 10)
    recent_violations = db.query(ModerationLog).filter(
        and_(
            ModerationLog.customer_id == customer_id,
            ModerationLog.player_uuid == player_uuid,
            ModerationLog.final_action != 'none'
        )
    ).order_by(desc(ModerationLog.timestamp)).limit(10).all()

    # Calculate violation rate
    violation_rate = stats.violations / stats.total_messages if stats.total_messages > 0 else 0

    return {
        "uuid": player_uuid,
        "username": username,
        "stats": {
            "total_messages": stats.total_messages,
            "violations": stats.violations,
            "actions_received": stats.actions_received,
            "first_seen": stats.first_seen.isoformat() + "Z",
            "last_seen": stats.last_seen.isoformat() + "Z",
            "violation_rate": round(violation_rate, 3)
        },
        "action_breakdown": action_breakdown,
        "recent_violations": [
            {
                "timestamp": v.timestamp.isoformat() + "Z",
                "message": v.message,
                "action": v.final_action,
                "confidence": v.confidence
            }
            for v in recent_violations
        ]
    }
```

### Frontend: Package.json Template

```json
{
  "name": "aimod-dashboard",
  "version": "1.0.0",
  "description": "AI Moderator Dashboard MVP",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
    "test": "vitest",
    "test:e2e": "playwright test"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0",
    "axios": "^1.6.2",
    "recharts": "^2.10.3",
    "date-fns": "^2.30.0",
    "react-hot-toast": "^2.4.1",
    "zustand": "^4.4.7"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.2.1",
    "vite": "^5.0.8",
    "tailwindcss": "^3.3.6",
    "autoprefixer": "^10.4.16",
    "postcss": "^8.4.32",
    "vitest": "^1.0.4",
    "@testing-library/react": "^14.1.2",
    "@testing-library/jest-dom": "^6.1.5",
    "playwright": "^1.40.1",
    "msw": "^2.0.11"
  }
}
```

---

## INTEGRATION POINTS

### Backend ↔ Database
- `ai-backend/src/api/dashboard.py` imports from `ai-backend/src/db/analytics.py`
- Analytics functions use SQLAlchemy ORM with existing models
- All queries use composite indexes created in Week 3
- Connection pooling managed by database.py

### Frontend ↔ Backend
- Axios instance configured with base URL: `http://localhost:8000`
- API key passed in `X-API-Key` header
- CORS enabled in FastAPI for `http://localhost:3000`
- Error handling with axios interceptors

### Plugin ↔ Backend Metrics
- MetricsReporter sends POST to `/v1/metrics` every 5 minutes
- Backend stores metrics for dashboard consumption
- Dashboard queries metrics via `/api/dashboard/analytics`

---

## TESTING STRATEGY

### Backend Tests (`ai-backend/tests/test_dashboard.py`)
```python
import pytest
from fastapi.testclient import TestClient

def test_overview_endpoint(client: TestClient, api_key: str):
    response = client.get(
        "/api/dashboard/overview?period=24h",
        headers={"X-API-Key": api_key}
    )
    assert response.status_code == 200
    data = response.json()
    assert "stats" in data
    assert "action_breakdown" in data
    assert "trend" in data

def test_recent_logs_pagination(client: TestClient, api_key: str):
    response = client.get(
        "/api/dashboard/recent-logs?limit=25&offset=0",
        headers={"X-API-Key": api_key}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["limit"] == 25
    assert len(data["logs"]) <= 25

def test_analytics_time_series(client: TestClient, api_key: str):
    response = client.get(
        "/api/dashboard/analytics?period=7d&granularity=day",
        headers={"X-API-Key": api_key}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["period"] == "7d"
    assert data["granularity"] == "day"
    assert len(data["data"]) <= 7
```

### Frontend Tests (`dashboard/tests/Dashboard.test.jsx`)
```javascript
import { render, screen, waitFor } from '@testing-library/react';
import { rest } from 'msw';
import { setupServer } from 'msw/node';
import Dashboard from '../pages/Dashboard';

const server = setupServer(
  rest.get('/api/dashboard/overview', (req, res, ctx) => {
    return res(ctx.json({
      period: '24h',
      stats: {
        total_messages: 1247,
        filtered_messages: 89,
        actions_taken: 23,
        unique_players: 45
      },
      action_breakdown: { warn: 15, mute: 6, kick: 2, ban: 0 },
      trend: { messages: '+12%', violations: '-8%' }
    }));
  })
);

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

test('renders dashboard with stats', async () => {
  render(<Dashboard />);

  await waitFor(() => {
    expect(screen.getByText('1,247')).toBeInTheDocument();
    expect(screen.getByText('89')).toBeInTheDocument();
    expect(screen.getByText('23')).toBeInTheDocument();
    expect(screen.getByText('45')).toBeInTheDocument();
  });
});
```

### E2E Tests (`dashboard/e2e/dashboard.spec.ts`)
```typescript
import { test, expect } from '@playwright/test';

test('dashboard user journey', async ({ page }) => {
  // Navigate to dashboard
  await page.goto('http://localhost:3000');

  // Check summary cards load
  await expect(page.locator('[data-testid="total-messages"]')).toBeVisible();
  await expect(page.locator('[data-testid="violations"]')).toBeVisible();

  // Navigate to logs page
  await page.click('text=Moderation Logs');
  await expect(page.url()).toContain('/logs');

  // Filter by action
  await page.selectOption('[data-testid="action-filter"]', 'warn');
  await expect(page.locator('table tbody tr')).toHaveCount(15);

  // Click on player to view profile
  await page.click('table tbody tr:first-child');
  await expect(page.url()).toContain('/players/');
  await expect(page.locator('[data-testid="player-stats"]')).toBeVisible();
});
```

### Load Testing (`scripts/load_test.js` - k6)
```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';

export let options = {
  stages: [
    { duration: '30s', target: 10 },  // Ramp up to 10 users
    { duration: '1m', target: 10 },   // Stay at 10 users
    { duration: '30s', target: 50 },  // Ramp up to 50 users
    { duration: '1m', target: 50 },   // Stay at 50 users
    { duration: '30s', target: 0 },   // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'],  // 95% of requests < 500ms
  },
};

export default function () {
  const apiKey = 'sk_test_starter_key_12345678901234567890';
  const headers = { 'X-API-Key': apiKey };

  // Test overview endpoint
  let res = http.get('http://localhost:8000/api/dashboard/overview?period=24h', { headers });
  check(res, { 'status is 200': (r) => r.status === 200 });

  sleep(1);

  // Test logs endpoint
  res = http.get('http://localhost:8000/api/dashboard/recent-logs?limit=50', { headers });
  check(res, { 'status is 200': (r) => r.status === 200 });

  sleep(1);
}
```

---

## SUCCESS CRITERIA CHECKLIST

### Backend API (Agent 1)
- [ ] All 7 endpoints implemented and functional
- [ ] Pydantic models for request/response validation
- [ ] Authentication with API key decorator
- [ ] Database queries optimized with proper indexes
- [ ] Error handling for invalid inputs
- [ ] CORS configured for frontend
- [ ] API tests passing (>90% coverage)
- [ ] Response times <500ms (p95)

### Frontend Pages (Agent 2)
- [ ] React project set up with Vite
- [ ] All 8 pages implemented and rendering
- [ ] Navigation with React Router working
- [ ] Charts displaying data correctly
- [ ] Tables with pagination and filtering
- [ ] Forms with validation
- [ ] Mobile-responsive design (TailwindCSS)
- [ ] Loading states and error handling
- [ ] API integration with axios

### Database Analytics (Agent 3)
- [ ] Analytics queries created and optimized
- [ ] Time-series aggregation working
- [ ] Player ranking queries functional
- [ ] Materialized views created (if needed)
- [ ] Indexes added for dashboard queries
- [ ] Query performance <100ms for most queries
- [ ] PostgreSQL functions for complex calculations
- [ ] Documentation for query usage

### Integration & Testing (Agent 4)
- [ ] Backend integration tests passing
- [ ] Frontend component tests passing
- [ ] E2E tests covering user journeys
- [ ] Load tests showing acceptable performance
- [ ] Cross-browser testing complete
- [ ] Mobile responsive testing complete
- [ ] Test coverage >90%
- [ ] Testing report created

### Overall Dashboard
- [ ] Dashboard accessible at http://localhost:3000
- [ ] All features working end-to-end
- [ ] No console errors or warnings
- [ ] Professional UI/UX
- [ ] Fast load times (<2s initial load)
- [ ] No data inconsistencies
- [ ] Documentation complete
- [ ] Ready for Week 5 optimization

---

## QUICK REFERENCE

### Environment Setup

**Prerequisites**:
```bash
# Backend
Python 3.11+
PostgreSQL 15+ with pgvector
pip install -r ai-backend/requirements.txt

# Frontend
Node.js 18+
npm install (in dashboard/)

# Testing
pip install pytest pytest-asyncio httpx
npm install --save-dev vitest @testing-library/react playwright
```

**Starting Services**:
```bash
# Terminal 1: PostgreSQL
# (Already running from Week 3)

# Terminal 2: Backend
cd ai-backend
python -m uvicorn src.main:app --reload --port 8000

# Terminal 3: Frontend
cd dashboard
npm run dev
# Accessible at http://localhost:3000

# Terminal 4: Tests (when ready)
# Backend tests
cd ai-backend
pytest tests/test_dashboard.py -v

# Frontend tests
cd dashboard
npm test

# E2E tests
npm run test:e2e

# Load tests
k6 run scripts/load_test.js
```

### API Keys (from .env)
```bash
# Test API keys (already set up in Week 1)
STARTER_KEY=sk_test_starter_key_12345678901234567890
PRO_KEY=sk_test_pro_key_12345678901234567890
ENTERPRISE_KEY=sk_test_enterprise_key_12345678901234567890

# Use PRO_KEY for dashboard testing (50 req/min limit)
```

### Database Connection
```bash
# Connection string (from .env)
postgresql://aimod_user:secure_password_here@localhost:5432/ai_moderator

# Connect with psql
psql -U aimod_user -d ai_moderator

# Run analytics queries
\i scripts/database/analytics_queries.sql
```

### Useful Commands

**Backend**:
```bash
# Run specific test file
pytest tests/test_dashboard.py::test_overview_endpoint -v

# Check API docs
open http://localhost:8000/docs

# View metrics
curl -H "X-API-Key: $PRO_KEY" http://localhost:8000/v1/metrics

# View database health
curl -H "X-API-Key: $PRO_KEY" http://localhost:8000/health/database
```

**Frontend**:
```bash
# Build for production
npm run build

# Preview production build
npm run preview

# Run tests in watch mode
npm test -- --watch

# Run E2E tests in UI mode
npx playwright test --ui
```

**Database**:
```bash
# Check index usage
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC;

# Check table sizes
SELECT relname, pg_size_pretty(pg_relation_size(relid))
FROM pg_stat_user_tables
WHERE schemaname = 'public'
ORDER BY pg_relation_size(relid) DESC;

# Check active connections
SELECT count(*) FROM pg_stat_activity;
```

### Troubleshooting

**Issue**: CORS errors in frontend
**Fix**: Ensure FastAPI has CORS middleware configured:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Issue**: Database queries slow
**Fix**: Run ANALYZE on tables:
```sql
ANALYZE moderation_logs;
ANALYZE player_history;
```

**Issue**: Frontend build fails
**Fix**: Clear node_modules and reinstall:
```bash
rm -rf node_modules package-lock.json
npm install
```

**Issue**: API authentication failing
**Fix**: Check API key format and header:
```javascript
// Correct
axios.get('/api/dashboard/overview', {
  headers: { 'X-API-Key': 'sk_test_pro_key_...' }
});
```

**Issue**: Charts not rendering
**Fix**: Ensure Recharts is installed and data format is correct:
```bash
npm install recharts
```

---

## EXECUTION INSTRUCTIONS

### Phase 1: Preparation (5 minutes)
1. **Verify environment**:
   - PostgreSQL running and accessible
   - Backend running at http://localhost:8000
   - .env file with API keys present
   - Test data exists in database (from Week 3)

2. **Create directory structure**:
   ```bash
   mkdir dashboard
   cd dashboard
   npm create vite@latest . -- --template react
   ```

3. **Install dependencies**:
   ```bash
   npm install react-router-dom axios recharts date-fns react-hot-toast zustand
   npm install -D tailwindcss autoprefixer postcss
   npx tailwindcss init -p
   ```

### Phase 2: Parallel Agent Execution (8-10 hours)
**Launch all 4 agents simultaneously in parallel**:

1. **Agent 1 (Backend API)**: Create dashboard.py, analytics.py, tests
2. **Agent 2 (Frontend)**: Create React components, pages, routing
3. **Agent 3 (Database Analytics)**: Create analytics_queries.sql, functions
4. **Agent 4 (Integration Testing)**: Create test suites, E2E tests, load tests

**Coordination**:
- Agents work independently on their domains
- Agent 1 completes API endpoints → Agent 2 can integrate
- Agent 3 completes queries → Agent 1 can use in analytics.py
- Agent 4 waits for Agents 1-3 to complete before running integration tests

### Phase 3: Integration (2-3 hours)
1. **Backend integration**:
   - Import dashboard router in main.py
   - Add CORS middleware
   - Test all endpoints with curl/Postman

2. **Frontend integration**:
   - Connect pages to API endpoints
   - Test data flow
   - Fix any UI bugs

3. **Database integration**:
   - Verify analytics queries work
   - Check query performance
   - Optimize if needed

### Phase 4: Testing (2-4 hours)
1. **Run backend tests**: `pytest tests/test_dashboard.py -v`
2. **Run frontend tests**: `npm test`
3. **Run E2E tests**: `npm run test:e2e`
4. **Run load tests**: `k6 run scripts/load_test.js`
5. **Manual testing**: Walk through all pages, test all features
6. **Fix bugs and retest**

### Phase 5: Documentation & Handoff (1 hour)
1. **Create WEEK4_COMPLETION_SUMMARY.md**:
   - Files created/modified
   - Features implemented
   - Test results
   - Known issues
   - Week 5 recommendations

2. **Update IMPLEMENTATION_ROADMAP.md**:
   - Mark Week 4 tasks complete
   - Update progress percentage

3. **Create WEEK5_META_PROMPT.md** (optional, if time permits)

---

## KNOWN ISSUES & GOTCHAS

### From Week 3
1. **Backend .env loading**: Fixed by adding load_dotenv() at top of main.py
2. **SQL column names**: Use `final_action` not `action`, `relname` not `tablename`
3. **Python bytecode cache**: May need to delete `__pycache__` directories for changes to take effect
4. **Multiple backend processes**: Check for duplicate uvicorn processes before starting

### Week 4 Specific
1. **CORS**: Must configure CORS middleware in FastAPI before frontend will work
2. **API key format**: Frontend must send API key in `X-API-Key` header, not `Authorization`
3. **Date formatting**: Backend returns ISO 8601 strings with Z suffix, frontend needs to parse
4. **Pagination**: Offset must be multiple of limit for clean page navigation
5. **Chart data**: Recharts expects array of objects with specific key names
6. **Player UUID**: Must be valid UUID v4 format (dashes required)
7. **Time zones**: All timestamps in UTC, frontend should convert to local time for display
8. **Large datasets**: May need to implement virtual scrolling for tables with >1000 rows

### Performance Notes
1. **Initial load**: First page load may be slow (~3-5s) while React builds
2. **Database queries**: Analytics queries should complete in <100ms with proper indexes
3. **API response time**: Target <500ms p95, but may be higher for complex analytics
4. **Chart rendering**: Large datasets (>100 points) may cause lag, consider data aggregation
5. **Image loading**: Player avatars from crafatar.com may be slow, implement lazy loading

---

## WEEK 5 PREVIEW

After completing Week 4 Dashboard MVP, Week 5 will focus on:

### Testing & Optimization (11 tasks)
- Comprehensive test suite (unit, integration, E2E)
- Performance optimization (query tuning, caching, lazy loading)
- Security audit (SQL injection, XSS, CSRF)
- Load testing (target: 100+ concurrent users)
- Pre-filter improvements (target: 90%+ filter rate)
- Documentation completion
- Bug fixes and polish

### Expected Outcomes
- >95% test coverage
- <200ms p95 response time for dashboard
- <2s p95 response time for moderation API
- 90%+ pre-filter rate (reduced LLM costs)
- Zero critical security vulnerabilities
- Production-ready codebase

---

## FINAL NOTES

### Success Metrics for Week 4
- Dashboard accessible and functional: ✅/❌
- All 7 API endpoints working: ✅/❌
- All 8 frontend pages rendering: ✅/❌
- Tests passing (>90% coverage): ✅/❌
- Performance acceptable (<500ms p95): ✅/❌
- No critical bugs: ✅/❌
- Ready for Week 5 optimization: ✅/❌

### Time Estimates
- **Optimistic**: 16 hours (2 days)
- **Realistic**: 20 hours (2.5 days)
- **Pessimistic**: 24 hours (3 days)

### Dependencies
- PostgreSQL 15+ with pgvector ✅ (Week 1)
- Backend API running ✅ (Weeks 1-3)
- Database with test data ✅ (Week 3)
- Node.js 18+ installed ⏳ (Week 4)
- React knowledge 🧠 (Required)

### Next Session Handoff
When continuing in a fresh session:
1. Read this entire meta prompt
2. Verify all Week 3 work is complete
3. Check database, backend, and frontend are running
4. Launch 4 parallel agents as defined above
5. Monitor progress and coordinate integration
6. Complete testing phase
7. Create Week 4 completion summary
8. Create Week 5 meta prompt

---

**END OF WEEK 4 META PROMPT**

**Status**: Ready to execute
**Estimated Completion**: 2-3 days (16-24 hours)
**Next Milestone**: Week 5 - Testing & Optimization
**Final Milestone**: Week 6 - Deployment & Beta Launch

🚀 **LET'S BUILD THE DASHBOARD MVP!**
