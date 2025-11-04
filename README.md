# Echo Chamber Buster - Telegram Bot

> A sophisticated Telegram bot designed to challenge echo chambers through structured, anonymous debates using crowd-sourced counter-arguments.

## 🌟 Features

### Core Functionality
- **Structured Debates**: Start debates on any topic with balanced pro/anti arguments
- **Crowd-Sourced Arguments**: Community-contributed counter-arguments
- **Daily Challenges**: Automated daily debate topics
- **Gamification**: Point system rewarding quality engagement
- **Leaderboard**: Community ranking by contribution
- **Rate Limiting**: Fair usage with premium bypass

### Premium Features
- Unlimited debates and submissions
- Auto-approved submissions
- Advanced bias analytics
- Custom debate rooms
- Priority support
- No rate limits

### Technical Features
- Production-ready architecture
- PostgreSQL database with connection pooling
- Redis caching and rate limiting
- Scheduled tasks (daily challenges, maintenance)
- Payment integration (Telegram Payments)
- Comprehensive logging and monitoring
- Docker containerization
- Prometheus metrics (optional)

## 📋 Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))
- (Optional) Telegram Payment Provider Token

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone <your-repo-url>
cd echo-chamber-buster
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Required
TELEGRAM_BOT_TOKEN=your_bot_token_here
SECRET_KEY=generate_a_random_secret_key
DATABASE_URL=postgresql://user:password@localhost:5432/echo_chamber

# Optional
TELEGRAM_PAYMENT_PROVIDER_TOKEN=your_payment_token
ADMIN_USER_IDS=123456789,987654321
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Initialize Database

```bash
python -c "from src.database.connection import init_database; init_database()"
```

### 5. Run the Bot

```bash
python -m src.main
```

## 🐳 Docker Deployment

### Development

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f bot

# Stop services
docker-compose down
```

### Production

```bash
# Build and start with production settings
docker-compose -f docker-compose.yml up -d --build

# Enable monitoring (Prometheus + Grafana)
docker-compose --profile monitoring up -d
```

## 📁 Project Structure

```
echo-chamber-buster/
├── src/
│   ├── bot/                    # Bot handlers and logic
│   │   ├── handlers.py         # Main command handlers
│   │   ├── additional_handlers.py  # Additional handlers
│   │   ├── callbacks.py        # Inline button callbacks
│   │   └── payments.py         # Payment processing
│   ├── database/               # Database layer
│   │   ├── models.py           # SQLAlchemy models
│   │   ├── connection.py       # Database connection
│   │   └── repositories/       # Data access layer
│   │       ├── user_repository.py
│   │       ├── topic_repository.py
│   │       └── debate_repository.py
│   ├── services/               # Business logic
│   │   ├── user_service.py
│   │   └── debate_service.py
│   ├── config.py               # Configuration management
│   ├── scheduler.py            # Scheduled tasks
│   └── main.py                 # Application entry point
├── tests/                      # Test suite
├── logs/                       # Application logs
├── docker-compose.yml          # Docker orchestration
├── Dockerfile                  # Container definition
├── requirements.txt            # Python dependencies
├── .env.example                # Environment template
└── README.md                   # This file
```

## 🎮 Bot Commands

### User Commands
- `/start` - Start bot and view stats
- `/help` - Show help guide
- `/debate <topic>` - Start a debate
- `/challenge` - Join daily challenge
- `/submit <topic> <pro/anti> <text>` - Submit counter-argument
- `/topics` - Browse popular topics
- `/profile` - View your profile
- `/leaderboard` - View top contributors
- `/premium` - Upgrade to premium

### Admin Commands (WIP)
- `/admin stats` - Platform statistics
- `/admin ban <user_id>` - Ban user
- `/admin approve <counter_id>` - Approve submission

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `TELEGRAM_BOT_TOKEN` | Bot token from BotFather | - | ✅ |
| `DATABASE_URL` | PostgreSQL connection string | - | ✅ |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` | ❌ |
| `SECRET_KEY` | Encryption secret key | - | ✅ |
| `ENVIRONMENT` | Environment (development/production) | `production` | ❌ |
| `LOG_LEVEL` | Logging level | `INFO` | ❌ |
| `RATE_LIMIT_DEBATES_PER_DAY` | Free user debate limit | `10` | ❌ |
| `RATE_LIMIT_SUBMISSIONS_PER_DAY` | Free user submission limit | `5` | ❌ |
| `PREMIUM_PRICE_USD` | Premium subscription price | `2.99` | ❌ |
| `ADMIN_USER_IDS` | Comma-separated admin IDs | - | ❌ |

### Database Configuration

The bot uses PostgreSQL with connection pooling:

```python
DATABASE_URL=postgresql://user:password@host:5432/database
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10
```

### Premium Configuration

Configure premium subscription settings:

```python
PREMIUM_PRICE_USD=2.99
PREMIUM_CURRENCY=USD
PREMIUM_SUBSCRIPTION_DAYS=30
```

## 💾 Database Schema

### Main Tables
- **users** - User accounts and stats
- **topics** - Debate topics
- **counters** - Counter-arguments
- **debates** - Debate sessions
- **votes** - Counter quality votes
- **rate_limits** - Rate limiting tracking
- **daily_challenges** - Daily challenge topics

### Key Relationships
- Users → Debates (one-to-many)
- Topics → Counters (one-to-many)
- Users → Votes (one-to-many)
- Counters → Votes (one-to-many)

## 📊 Monitoring

### Built-in Logging
- Structured JSON logs
- Daily log rotation
- 30-day retention
- Console and file output

### Prometheus Metrics (Optional)
Enable with `--profile monitoring`:

```bash
docker-compose --profile monitoring up -d
```

Access:
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

## 🔐 Security

### Best Practices Implemented
- Environment-based configuration
- Encrypted user data (optional)
- Rate limiting
- Input validation
- SQL injection prevention (SQLAlchemy ORM)
- XSS protection in markdown
- Secure payment processing

### Recommendations
1. Use strong `SECRET_KEY` (32+ characters)
2. Enable SSL for database connections
3. Rotate tokens regularly
4. Monitor logs for suspicious activity
5. Keep dependencies updated
6. Use firewall rules for database access

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_debate_service.py
```

## 📈 Performance

### Optimization Features
- Database connection pooling
- Redis caching
- Batch operations
- Indexed queries
- Async I/O (python-telegram-bot)

### Recommended Resources
- **CPU**: 1-2 cores
- **RAM**: 512MB - 1GB
- **Storage**: 5GB+ (logs + database)
- **Network**: Low bandwidth requirements

## 🚢 Deployment Options

### Option 1: Docker (Recommended)

```bash
docker-compose up -d
```

### Option 2: Manual Deployment

1. Install system dependencies
2. Setup PostgreSQL and Redis
3. Clone repository
4. Install Python dependencies
5. Configure environment
6. Run with systemd/supervisor

### Option 3: Cloud Platforms

#### Heroku
```bash
heroku create echo-chamber-bot
heroku addons:create heroku-postgresql:hobby-dev
heroku addons:create heroku-redis:hobby-dev
git push heroku main
```

#### AWS / DigitalOcean / GCP
Use provided Dockerfile and docker-compose.yml

## 🐛 Troubleshooting

### Common Issues

**Bot not responding:**
- Check bot token is valid
- Verify bot is running: `docker-compose ps`
- Check logs: `docker-compose logs bot`

**Database connection errors:**
- Verify PostgreSQL is running
- Check DATABASE_URL is correct
- Ensure database exists

**Payment issues:**
- Verify TELEGRAM_PAYMENT_PROVIDER_TOKEN
- Check bot has payment capability enabled
- Review Telegram payment documentation

## 📝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

- python-telegram-bot library
- SQLAlchemy ORM
- APScheduler
- The debate community

## 📞 Support

- Create an issue on GitHub
- Contact: [your-email]
- Telegram: [@your_telegram]

## 🗺️ Roadmap

- [ ] Web dashboard for analytics
- [ ] Multi-language support
- [ ] Voice message debates
- [ ] Group debate features
- [ ] AI-powered argument analysis
- [ ] Mobile app companion
- [ ] API for third-party integrations

---

**Made with ❤️ for breaking echo chambers and promoting critical thinking**
