# Quick Start Guide

Get Echo Chamber Buster running in 5 minutes!

## Prerequisites

- Docker & Docker Compose installed
- Telegram Bot Token (get from [@BotFather](https://t.me/botfather))

## Step 1: Get Bot Token

1. Open Telegram and search for [@BotFather](https://t.me/botfather)
2. Send `/newbot` command
3. Follow the prompts to create your bot
4. Copy the bot token (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

## Step 2: Clone & Configure

```bash
# Clone repository
git clone <your-repo>
cd echo-chamber-buster

# Create environment file
cp .env.example .env

# Edit .env with your bot token
nano .env  # or use your preferred editor
```

**Minimum required configuration:**
```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
SECRET_KEY=generate_random_32_character_key_here
DB_PASSWORD=choose_database_password
```

**Generate a secret key:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Step 3: Deploy

```bash
# Run deployment script
./scripts/deploy.sh

# Or manually with Docker Compose
docker-compose up -d
```

## Step 4: Test

1. Open Telegram
2. Search for your bot (the username you chose in BotFather)
3. Send `/start` command
4. You should see the welcome message!

## Step 5: Add Content

Start by adding some counter-arguments:

```
/submit climate change pro Global temperatures have risen 1.1°C since pre-industrial times, according to NASA data.
```

```
/submit climate change anti Climate has always changed naturally throughout Earth's history.
```

Then start a debate:
```
/debate climate change
```

## Common Issues

### Bot not responding
```bash
# Check if bot is running
docker-compose ps

# View logs
docker-compose logs -f bot

# Restart bot
docker-compose restart bot
```

### Database connection error
```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# Restart database
docker-compose restart postgres
```

### Permission errors
```bash
# Make sure deploy script is executable
chmod +x scripts/deploy.sh

# Check Docker permissions
sudo usermod -aG docker $USER
# Then log out and back in
```

## Next Steps

1. **Set up admin access**: Add your Telegram user ID to `ADMIN_USER_IDS` in `.env`
   - Find your ID by sending `/start` to [@userinfobot](https://t.me/userinfobot)

2. **Configure premium**: Add `TELEGRAM_PAYMENT_PROVIDER_TOKEN` in `.env`
   - Get from [@BotFather](https://t.me/botfather) using `/mybots` → Bot Settings → Payments

3. **Enable monitoring**: Start with monitoring profile
   ```bash
   docker-compose --profile monitoring up -d
   ```
   - Prometheus: http://localhost:9090
   - Grafana: http://localhost:3000

4. **Customize settings**: Edit other values in `.env` as needed
   - Rate limits
   - Premium pricing
   - Daily challenge time

## Useful Commands

```bash
# View real-time logs
docker-compose logs -f bot

# Check service status
docker-compose ps

# Stop all services
docker-compose down

# Restart bot only
docker-compose restart bot

# Access database
docker-compose exec postgres psql -U echo_user -d echo_chamber

# Backup database
docker-compose exec postgres pg_dump -U echo_user echo_chamber > backup.sql

# See platform stats
make stats
```

## Get Help

- Check full [README.md](README.md) for detailed documentation
- View logs: `docker-compose logs -f bot`
- Open an issue on GitHub
- Contact: [your-email]

## Pro Tips

1. **Add initial topics**: Pre-populate with popular debate topics
2. **Promote your bot**: Share in relevant Telegram groups
3. **Monitor usage**: Check logs and metrics regularly
4. **Backup regularly**: Use `make backup-db` to save your data
5. **Update frequently**: Pull latest changes with `git pull`

---

**That's it! Your Echo Chamber Buster bot is now live! 🎉**

Start by inviting some friends and testing out debates on controversial topics.
