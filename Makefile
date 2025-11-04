.PHONY: help install run test clean docker-build docker-up docker-down docker-logs db-init db-migrate db-upgrade lint format

help:  ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## Install dependencies
	pip install -r requirements.txt

run:  ## Run the bot locally
	python -m src.main

test:  ## Run tests
	pytest tests/ -v --cov=src

clean:  ## Clean temporary files
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache .coverage htmlcov

docker-build:  ## Build Docker images
	docker-compose build

docker-up:  ## Start all services with Docker
	docker-compose up -d

docker-down:  ## Stop all Docker services
	docker-compose down

docker-logs:  ## View Docker logs
	docker-compose logs -f bot

docker-restart:  ## Restart bot service
	docker-compose restart bot

docker-clean:  ## Clean Docker resources
	docker-compose down -v
	docker system prune -f

db-init:  ## Initialize database
	python -c "from src.database.connection import init_database; init_database()"

db-shell:  ## Connect to PostgreSQL shell
	docker-compose exec postgres psql -U echo_user -d echo_chamber

redis-shell:  ## Connect to Redis shell
	docker-compose exec redis redis-cli

lint:  ## Run linters
	flake8 src/
	mypy src/ --ignore-missing-imports

format:  ## Format code
	black src/
	isort src/

dev:  ## Run in development mode
	ENVIRONMENT=development DEBUG=true python -m src.main

prod:  ## Run in production mode
	ENVIRONMENT=production DEBUG=false python -m src.main

deploy:  ## Deploy to production
	@echo "Deploying to production..."
	git pull origin main
	docker-compose down
	docker-compose build
	docker-compose up -d
	@echo "Deployment complete!"

backup-db:  ## Backup database
	docker-compose exec -T postgres pg_dump -U echo_user echo_chamber > backup_$(shell date +%Y%m%d_%H%M%S).sql

restore-db:  ## Restore database (requires BACKUP_FILE variable)
	@test -n "$(BACKUP_FILE)" || (echo "BACKUP_FILE variable is required"; exit 1)
	docker-compose exec -T postgres psql -U echo_user echo_chamber < $(BACKUP_FILE)

monitor:  ## Start monitoring stack
	docker-compose --profile monitoring up -d

stats:  ## Show platform statistics
	python -c "from src.database.connection import db; from src.services.user_service import UserService; db.init(); session = db.get_session(); us = UserService(session); print(us.get_platform_stats())"

shell:  ## Open Python shell with context
	python -c "from src.database.connection import db; from src.services.user_service import UserService; from src.services.debate_service import DebateService; db.init(); import IPython; IPython.embed()"
