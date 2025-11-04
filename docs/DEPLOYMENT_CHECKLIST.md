# 🚀 Deployment Checklist

Use this checklist to ensure your Echo Chamber Buster bot is properly deployed and functioning.

## Pre-Deployment

### ✅ Prerequisites
- [ ] Docker installed and running
- [ ] Docker Compose installed
- [ ] Bot token obtained from @BotFather
- [ ] Git repository cloned/downloaded

### ✅ Configuration
- [ ] `.env` file created from `.env.example`
- [ ] `TELEGRAM_BOT_TOKEN` set in `.env`
- [ ] `SECRET_KEY` generated and set
- [ ] `DB_PASSWORD` set for security
- [ ] `ADMIN_USER_IDS` configured (optional)
- [ ] `TELEGRAM_PAYMENT_PROVIDER_TOKEN` set (optional for premium)

### ✅ Generate Secret Key
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Deployment

### ✅ Initial Setup
- [ ] Run `./scripts/deploy.sh` OR
- [ ] Run `docker-compose up -d`
- [ ] Wait for services to be healthy
- [ ] Check all services running: `docker-compose ps`

### ✅ Verify Services
```bash
# Check all services are "Up"
docker-compose ps

# Should see:
# - echo-chamber-db (postgres)
# - echo-chamber-redis (redis)
# - echo-chamber-bot (bot)
```

### ✅ Check Logs
```bash
# View bot logs
docker-compose logs -f bot

# Should see:
# - "Bot application built successfully"
# - "Starting bot polling..."
# - No ERROR messages
```

## Testing

### ✅ Basic Functionality
- [ ] Open Telegram
- [ ] Search for your bot by username
- [ ] Send `/start` command
- [ ] Receive welcome message
- [ ] See your stats (0 points initially)

### ✅ Core Features
- [ ] `/help` - Shows help message
- [ ] `/topics` - Shows topics (may be empty initially)
- [ ] `/profile` - Shows your profile
- [ ] `/leaderboard` - Shows leaderboard

### ✅ Content Submission
```
/submit climate change pro Global temperatures have risen 1.1°C since pre-industrial times.
```
- [ ] Submission accepted
- [ ] Points awarded
- [ ] Status shown (pending or approved)

### ✅ Debate Flow
```
/debate climate change
```
- [ ] Debate starts (if counters exist)
- [ ] Receive counter-arguments
- [ ] Can respond with text
- [ ] Points awarded for responses
- [ ] Debate completes successfully

### ✅ Premium Features (if configured)
- [ ] `/premium` shows pricing
- [ ] Payment button appears
- [ ] Payment flow works (test with small amount)
- [ ] Premium activated after payment

## Database Verification

### ✅ Database Connection
```bash
# Connect to database
docker-compose exec postgres psql -U echo_user -d echo_chamber

# Run test query
SELECT COUNT(*) FROM users;

# Should return 1 or more
```

### ✅ Tables Created
```sql
\dt

# Should list all tables:
# - users
# - topics
# - counters
# - debates
# - votes
# - rate_limits
# - daily_challenges
# - counter_submissions
# - bias_checks
```

## Monitoring

### ✅ Health Checks
```bash
# Check service health
docker-compose ps

# All should show "healthy" or "Up"
```

### ✅ Resource Usage
```bash
# Check resource usage
docker stats

# Bot should use:
# - CPU: <5% idle, <50% active
# - Memory: 200-500MB
```

### ✅ Log Rotation
- [ ] Logs directory exists: `logs/`
- [ ] Log files created: `logs/bot_YYYY-MM-DD.log`
- [ ] No critical errors in logs

## Performance Testing

### ✅ Response Times
- [ ] `/start` responds in < 1 second
- [ ] `/debate` starts in < 2 seconds
- [ ] Text responses processed in < 1 second
- [ ] Database queries complete quickly

### ✅ Rate Limiting (Free Users)
- [ ] Can create 10 debates per day
- [ ] Can submit 5 counters per day
- [ ] Error shown when limit reached
- [ ] Limit resets next day

### ✅ Premium Bypass
- [ ] Premium users have no limits
- [ ] Submissions auto-approved
- [ ] Premium badge shown

## Security Checks

### ✅ Environment Security
- [ ] `.env` file NOT in git
- [ ] `.env` has proper permissions
- [ ] `SECRET_KEY` is strong (32+ chars)
- [ ] `DB_PASSWORD` is strong

### ✅ Access Control
- [ ] Only admins can access admin commands
- [ ] Regular users cannot ban others
- [ ] Banned users cannot use bot
- [ ] Database not publicly accessible

### ✅ Input Validation
- [ ] Long messages handled properly
- [ ] Special characters work
- [ ] SQL injection prevented
- [ ] XSS attempts blocked

## Scheduled Tasks

### ✅ Daily Challenge
- [ ] Check logs for "Creating daily challenge"
- [ ] Verify daily challenge created at configured time
- [ ] `/challenge` command works

### ✅ Maintenance Tasks
- [ ] Rate limit cleanup runs daily
- [ ] Premium status checked every 6 hours
- [ ] Database maintenance runs weekly

## Backup & Recovery

### ✅ Backup Process
```bash
# Create backup
make backup-db

# Verify backup file created
ls -lh backup_*.sql
```

### ✅ Restore Process
```bash
# Test restore (on test database)
make restore-db BACKUP_FILE=backup_YYYYMMDD_HHMMSS.sql

# Verify data restored
```

## Documentation

### ✅ Files Present
- [ ] README.md
- [ ] QUICKSTART.md
- [ ] ADMIN_GUIDE.md
- [ ] PROJECT_SUMMARY.md
- [ ] This DEPLOYMENT_CHECKLIST.md

### ✅ Code Documentation
- [ ] All functions have docstrings
- [ ] Complex logic has comments
- [ ] Configuration is documented

## Maintenance Setup

### ✅ Monitoring (Optional)
If using monitoring profile:
```bash
docker-compose --profile monitoring up -d
```
- [ ] Prometheus accessible at localhost:9090
- [ ] Grafana accessible at localhost:3000
- [ ] Metrics being collected

### ✅ Log Management
- [ ] Log directory configured
- [ ] Log rotation working
- [ ] Logs readable and useful

### ✅ Update Process
- [ ] Can pull updates: `git pull`
- [ ] Can rebuild: `docker-compose build`
- [ ] Can restart: `docker-compose restart bot`

## Production Readiness

### ✅ Reliability
- [ ] Bot auto-restarts on failure
- [ ] Database persists data
- [ ] Redis data preserved
- [ ] Services recover from crashes

### ✅ Scalability
- [ ] Connection pool configured
- [ ] Redis caching enabled
- [ ] Database indexed properly
- [ ] Can handle concurrent users

### ✅ Operational
- [ ] Backup schedule set
- [ ] Monitoring alerts configured
- [ ] Admin access working
- [ ] Support contact available

## Launch Preparation

### ✅ Content Setup
- [ ] Add 10+ popular topics
- [ ] Add 5+ counters per topic
- [ ] Set daily challenge
- [ ] Test all debates work

### ✅ User Communication
- [ ] Welcome message clear
- [ ] Help message comprehensive
- [ ] Error messages helpful
- [ ] Premium benefits clear

### ✅ Marketing Ready
- [ ] Bot username memorable
- [ ] Bot description compelling
- [ ] Commands intuitive
- [ ] Share links ready

## Post-Launch

### ✅ First 24 Hours
- [ ] Monitor logs continuously
- [ ] Watch for errors
- [ ] Check user feedback
- [ ] Fix critical issues

### ✅ First Week
- [ ] Review usage statistics
- [ ] Adjust rate limits if needed
- [ ] Add popular requested topics
- [ ] Optimize performance

### ✅ Ongoing
- [ ] Daily backup verification
- [ ] Weekly log review
- [ ] Monthly stats analysis
- [ ] Quarterly security audit

## Troubleshooting

If any check fails:

1. **Check logs:** `docker-compose logs -f bot`
2. **Verify configuration:** Review `.env` file
3. **Restart services:** `docker-compose restart`
4. **Check documentation:** See ADMIN_GUIDE.md
5. **Database status:** `docker-compose exec postgres psql -U echo_user -d echo_chamber`

## Success Criteria

Your bot is ready for production when:

- ✅ All services running healthy
- ✅ No errors in logs
- ✅ All commands working
- ✅ Database persisting data
- ✅ Backups successful
- ✅ Premium features working (if enabled)
- ✅ Rate limiting functioning
- ✅ Performance acceptable

## Final Checklist

- [ ] All above items checked
- [ ] Bot responding to users
- [ ] No critical issues
- [ ] Backups configured
- [ ] Monitoring set up
- [ ] Team trained
- [ ] Documentation reviewed
- [ ] Ready to promote!

---

**Congratulations! Your Echo Chamber Buster bot is production-ready! 🎉**

Next steps:
1. Promote to target audience
2. Monitor usage and feedback
3. Add content based on demand
4. Scale infrastructure as needed

For ongoing support, refer to:
- ADMIN_GUIDE.md for operations
- README.md for technical details
- Logs for debugging
