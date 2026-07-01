# Moderation Logs Archival System

## Overview

The archival system automatically moves old moderation logs to a separate archive table to keep the main `moderation_logs` table performant. This is critical for long-term operation as the moderation logs table can grow to millions of records.

## Architecture

### Tables

1. **`moderation_logs`** (Main Table)
   - Stores recent moderation events (default: last 90 days)
   - Optimized for fast queries and real-time operations
   - Frequently accessed by API endpoints

2. **`moderation_logs_archive`** (Archive Table)
   - Stores historical moderation events (older than 90 days)
   - Cold storage optimized for compliance and analytics
   - Fewer indexes for reduced storage overhead

### Retention Strategy

- **Main Table Retention**: 90 days (configurable)
- **Archive Retention**: 1 year (configurable)
- **Permanent Deletion**: After 1 year in archive (optional)

## Usage

### 1. View Statistics

```bash
python scripts/archive_logs.py --stats
```

Output:
```
ARCHIVE STATISTICS
Main Table (moderation_logs):
  Records older than 30 days: 150,000
  Records older than 60 days: 75,000
  Records older than 90 days: 45,000

Archive Table (moderation_logs_archive):
  Total archived records: 500,000
  Oldest record: 2024-01-15T00:00:00
  Newest record: 2024-08-10T23:59:59
  Estimated size: 1000.00 MB
```

### 2. Dry Run (Test Without Archiving)

```bash
python scripts/archive_logs.py --dry-run
```

This shows what would be archived without actually moving any data.

### 3. Archive Old Logs (Production)

```bash
# Archive logs older than 90 days (default)
python scripts/archive_logs.py

# Archive logs older than 60 days
python scripts/archive_logs.py --retention-days 60

# Archive specific customer's logs
python scripts/archive_logs.py --customer-id 123

# Custom batch size for large datasets
python scripts/archive_logs.py --batch-size 5000
```

### 4. Delete Very Old Archives

To comply with data retention policies or manage storage:

```bash
# Dry run - see what would be deleted
python scripts/archive_logs.py --delete-old-archives --archive-retention-days 365 --dry-run

# Actually delete archives older than 1 year
python scripts/archive_logs.py --delete-old-archives --archive-retention-days 365
```

## Automation

### Cron Job Setup (Recommended)

Run archival daily at 2 AM:

```bash
# Edit crontab
crontab -e

# Add this line
0 2 * * * cd /path/to/ai-backend && python scripts/archive_logs.py >> /var/log/wardian-archival.log 2>&1
```

### Docker/Kubernetes CronJob

For containerized deployments:

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: moderation-logs-archival
spec:
  schedule: "0 2 * * *"  # 2 AM daily
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: archival
            image: wardian-backend:latest
            command:
            - python
            - scripts/archive_logs.py
            - --retention-days
            - "90"
            env:
            - name: DATABASE_URL
              valueFrom:
                secretKeyRef:
                  name: wardian-secrets
                  key: database-url
          restartPolicy: OnFailure
```

## Monitoring

### Metrics to Track

1. **Archive Size Growth**
   - Monitor `moderation_logs_archive` table size
   - Alert if growth rate is unusual

2. **Archival Duration**
   - Track how long archival takes
   - Alert if duration increases significantly (may indicate performance issues)

3. **Error Rate**
   - Monitor archival errors
   - Alert on repeated failures

### Prometheus Metrics (Future Enhancement)

```python
# Example metrics to add
archival_records_processed_total = Counter('wardian_archival_records_processed_total')
archival_duration_seconds = Histogram('wardian_archival_duration_seconds')
archival_errors_total = Counter('wardian_archival_errors_total')
```

## Database Migration

The archive table is created by migration `019_add_moderation_logs_archive.py`:

```bash
# Run migration
alembic upgrade head

# Verify migration
alembic current
# Should show: 019 (head)
```

## Performance Considerations

### Batch Size

- **Small datasets (< 100K records)**: 1000 records/batch (default)
- **Medium datasets (100K - 1M)**: 5000 records/batch
- **Large datasets (> 1M)**: 10000 records/batch

```bash
python scripts/archive_logs.py --batch-size 10000
```

### Locking

- Archival uses batched transactions to minimize table locking
- Each batch commits separately
- Main table remains accessible during archival

### Index Optimization

Archive table has fewer indexes than main table:
- Main table: 4 indexes (optimized for queries)
- Archive table: 4 indexes (optimized for storage)

## Querying Archived Data

### Direct SQL Queries

```sql
-- Query archive table
SELECT * FROM moderation_logs_archive
WHERE customer_id = 123
  AND created_at BETWEEN '2024-01-01' AND '2024-06-30'
ORDER BY created_at DESC
LIMIT 100;

-- Union query across both tables (for comprehensive history)
SELECT * FROM moderation_logs WHERE customer_id = 123
UNION ALL
SELECT id, customer_id, server_fk_id, player_uuid, player_name, message,
       ai_category, ai_severity, ai_confidence, ai_reasoning,
       recommended_action, final_action, filtered_pre_llm, llm_cost_usd,
       processing_time_ms, player_context, manual_review_required,
       manual_review_status, manual_reviewed_by, manual_reviewed_at, created_at
FROM moderation_logs_archive WHERE customer_id = 123
ORDER BY created_at DESC;
```

### API Endpoint (Future Enhancement)

Create a dedicated endpoint for querying archives:

```python
@router.get("/api/moderation-logs/history")
async def get_moderation_history(
    start_date: datetime,
    end_date: datetime,
    include_archived: bool = True
):
    # Query both tables if include_archived=True
    pass
```

## Troubleshooting

### Archival Takes Too Long

1. Increase batch size: `--batch-size 5000`
2. Run during off-peak hours
3. Check for database locks: `SELECT * FROM pg_stat_activity WHERE waiting;`

### Errors During Archival

1. Check database connectivity
2. Verify sufficient disk space
3. Review logs for specific errors
4. Run in dry-run mode first: `--dry-run`

### Archive Table Growing Too Large

1. Delete old archives: `--delete-old-archives`
2. Reduce archive retention period
3. Consider cold storage migration (S3, etc.)

## Best Practices

1. **Always test with --dry-run first**
2. **Monitor archival logs** for errors
3. **Run during low-traffic periods** (2-4 AM)
4. **Keep main table retention at 90 days** (good balance)
5. **Review archive size monthly**
6. **Set up automated monitoring**

## Future Enhancements

1. **Cloud Storage Integration**
   - Export very old archives to S3/GCS
   - Automatic lifecycle policies

2. **Partitioning**
   - PostgreSQL native table partitioning by date
   - Automatic partition management

3. **Compression**
   - Compress archived JSON fields
   - Use PostgreSQL toast compression

4. **Analytics Pipeline**
   - Stream archives to data warehouse
   - Long-term trend analysis
