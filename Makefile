# AutoSphere developer commands. Run `make help` to list them.
COMPOSE := docker compose -f infra/docker-compose.yml --env-file infra/.env

.DEFAULT_GOAL := help
.PHONY: help setup up down logs ps migrate backend-shell backend-check backend-test mobile-check check

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

setup: ## First-time setup: env files + install dependencies
	@test -f infra/.env || (cp infra/.env.example infra/.env && echo "Created infra/.env — change POSTGRES_PASSWORD")
	cd backend && uv sync
	cd mobile && npm install

up: ## Start Postgres + backend (http://localhost:8000)
	$(COMPOSE) up -d --build

down: ## Stop the stack (data is kept)
	$(COMPOSE) down

logs: ## Follow backend logs
	$(COMPOSE) logs -f backend

ps: ## Show running services
	$(COMPOSE) ps

migrate: ## Apply database migrations
	$(COMPOSE) exec backend alembic upgrade head

backend-shell: ## Shell inside the backend container
	$(COMPOSE) exec backend sh

backend-check: ## Lint + type-check backend
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app tests

backend-test: ## Run backend tests (incl. database tests) inside Docker
	$(COMPOSE) exec backend pytest -q -p no:cacheprovider

mobile-check: ## Type-check, lint and test the mobile app
	cd mobile && npm run typecheck && npm run lint && npm test -- --ci

check: backend-check backend-test mobile-check ## Everything CI runs (except Android build)
