# Admin Guide

## Admin Features

### Setting Up Admin Access

Add your Telegram user ID to the `ADMIN_USER_IDS` environment variable:

```env
ADMIN_USER_IDS=123456789,987654321
```

Find your Telegram ID:
1. Send `/start` to [@userinfobot](https://t.me/userinfobot)
2. Copy your user ID

### Admin Commands (Coming Soon)

The following admin features are planned:

- `/admin stats` - View platform statistics
- `/admin users` - List recent users
- `/admin ban <user_id> <reason>` - Ban a user
- `/admin unban <user_id>` - Unban a user
- `/admin moderate` - Review pending submissions
- `/admin approve <counter_id>` - Approve a submission
- `/admin reject <counter_id>` - Reject a submission
- `/admin broadcast <message>` - Send message to all users
- `/admin topic <name> <action>` - Manage topics

## Platform Management

### Monitoring

#### View Logs
```bash
# Real-time logs
docker-compose logs -f bot

# Last 100 lines
docker-compose logs --tail=100 bot

# Search logs
docker-compose logs bot | grep "ERROR"
```

#### Check Service Status
```bash
docker-compose ps
```

#### System Resources
```bash
# Docker stats
docker stats

# Disk usage
docker system df
```

### Database Management

#### Backup Database
```bash
# Create backup
docker-compose exec postgres pg_dump -U echo_user echo_chamber > backup_$(date +%Y%m%d).sql

# Or use make command
make backup-db
```

#### Restore Database
```bash
# Restore from backup
docker-compose exec -T postgres psql -U echo_user echo_chamber < backup.sql

# Or use make command
make restore-db BACKUP_FILE=backup.sql
```

#### Access Database
```bash
# PostgreSQL shell
docker-compose exec postgres psql -U echo_user -d echo_chamber

# Run query
docker-compose exec postgres psql -U echo_user -d echo_chamber -c "SELECT COUNT(*) FROM users;"
```

### Useful SQL Queries

```sql
-- Count users
SELECT COUNT(*) FROM users;

-- Count premium users
SELECT COUNT(*) FROM users WHERE is_premium = true;

-- Top contributors
SELECT telegram_id, username, balance_points 
FROM users 
ORDER BY balance_points DESC 
LIMIT 10;

-- Most popular topics
SELECT name, debate_count 
FROM topics 
ORDER BY debate_count DESC 
LIMIT 10;

-- Recent debates
SELECT u.username, t.name, d.started_at, d.engagement_score
FROM debates d
JOIN users u ON d.user_id = u.id
JOIN topics t ON d.topic_id = t.id
ORDER BY d.started_at DESC
LIMIT 20;

-- Pending moderation
SELECT c.id, t.name, c.snippet, u.username
FROM counters c
JOIN topics t ON c.topic_id = t.id
JOIN users u ON c.submitted_by = u.id
WHERE c.status = 'pending'
ORDER BY c.created_at ASC;
```

### User Management

#### Ban User
```python
# Via Python shell
from src.database.connection import db
from src.services.user_service import UserService

db.init()
session = db.get_session()
user_service = UserService(session)

# Get admin and target user
admin = user_service.user_repo.get_by_telegram_id(YOUR_ADMIN_ID)
user = user_service.user_repo.get_by_telegram_id(USER_TO_BAN_ID)

# Ban user
user_service.ban_user(user, admin, "Spam")
session.commit()
```

#### Grant Premium
```python
from src.database.connection import db
from src.services.user_service import UserService

db.init()
session = db.get_session()
user_service = UserService(session)

user = user_service.user_repo.get_by_telegram_id(USER_ID)
user_service.activate_premium_subscription(user, days=30)
session.commit()
```

### Content Moderation

#### Approve Submission
```python
from src.database.connection import db
from src.database.repositories.topic_repository import CounterRepository
from src.database.repositories.user_repository import UserRepository

db.init()
session = db.get_session()
counter_repo = CounterRepository(session)
user_repo = UserRepository(session)

admin = user_repo.get_by_telegram_id(YOUR_ADMIN_ID)
counter = counter_repo.get_by_id(COUNTER_ID)

counter_repo.approve(counter, admin)
session.commit()
```

#### Delete Counter
```sql
-- Via PostgreSQL
DELETE FROM counters WHERE id = <counter_id>;
```

### Performance Optimization

#### Database Maintenance
```bash
# Vacuum database
docker-compose exec postgres psql -U echo_user -d echo_chamber -c "VACUUM ANALYZE;"

# Reindex
docker-compose exec postgres psql -U echo_user -d echo_chamber -c "REINDEX DATABASE echo_chamber;"
```

#### Clear Old Rate Limits
```python
from src.database.connection import db
from src.database.repositories.debate_repository import RateLimitRepository

db.init()
session = db.get_session()
rate_limit_repo = RateLimitRepository(session)

rate_limit_repo.cleanup_old_records(days=7)
session.commit()
```

### Platform Statistics

#### Get Stats via Python
```python
from src.database.connection import db
from src.services.user_service import UserService

db.init()
session = db.get_session()
user_service = UserService(session)

stats = user_service.get_platform_stats()
print(stats)
```

#### Get Stats via Make
```bash
make stats
```

### Scheduled Tasks

Tasks run automatically via APScheduler:

- **Daily Challenge**: Creates new challenge (configured time in .env)
- **Rate Limit Cleanup**: Removes old records (daily at 3 AM)
- **Premium Check**: Updates expired subscriptions (every 6 hours)
- **Database Maintenance**: Statistics updates (weekly, Sunday 2 AM)

#### View Scheduled Jobs
Check logs for task execution:
```bash
docker-compose logs bot | grep "Task"
```

### Security Best Practices

1. **Regular Backups**
   - Automate daily backups
   - Store backups securely off-site
   - Test restore procedure regularly

2. **Monitor Logs**
   - Set up log alerts for errors
   - Review suspicious activity
   - Monitor failed login attempts

3. **Update Dependencies**
   ```bash
   pip list --outdated
   pip install --upgrade <package>
   ```

4. **Rotate Secrets**
   - Change SECRET_KEY periodically
   - Rotate bot token if compromised
   - Update database password regularly

5. **Firewall Rules**
   - Restrict database access
   - Use VPN for admin access
   - Block suspicious IPs

### Troubleshooting

#### High Memory Usage
```bash
# Check memory
docker stats

# Restart services
docker-compose restart

# Adjust pool size in .env
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=5
```

#### Slow Queries
```sql
-- Enable query logging
ALTER DATABASE echo_chamber SET log_statement = 'all';

-- Find slow queries
SELECT query, calls, total_time, mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;
```

#### Bot Not Responding
```bash
# Check bot status
docker-compose ps bot

# View recent errors
docker-compose logs --tail=50 bot | grep ERROR

# Restart bot
docker-compose restart bot

# Full restart
docker-compose down && docker-compose up -d
```

### Scaling

#### Horizontal Scaling
- Use load balancer
- Multiple bot instances
- Shared Redis and PostgreSQL

#### Vertical Scaling
- Increase CPU/RAM
- Optimize database queries
- Enable connection pooling

#### Database Scaling
- Use read replicas
- Enable PgBouncer
- Partition large tables

### Monitoring with Prometheus

Enable monitoring profile:
```bash
docker-compose --profile monitoring up -d
```

Access Grafana at http://localhost:3000 (admin/admin)

Key Metrics to Monitor:
- Active users
- Debates per hour
- Error rate
- Response time
- Database connections
- Memory usage

### Emergency Procedures

#### Data Loss
1. Stop bot: `docker-compose stop bot`
2. Restore backup: `make restore-db BACKUP_FILE=backup.sql`
3. Verify data integrity
4. Restart bot: `docker-compose start bot`

#### Security Breach
1. Rotate all tokens immediately
2. Ban compromised accounts
3. Review logs for extent of breach
4. Notify users if necessary
5. Update security measures

#### Service Outage
1. Check service status
2. Review logs for errors
3. Restart affected services
4. Monitor recovery
5. Post-mortem analysis

## Support

For issues or questions:
- Check logs first
- Review documentation
- Open GitHub issue
- Contact: [your-email]

---

**Always backup before making major changes!**
