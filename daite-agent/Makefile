.PHONY: help setup install dev test lint format clean run docker-build docker-up docker-down

help:  ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

setup:  ## Initial project setup (install dependencies)
	uv sync --all-extras

install:  ## Install production dependencies only
	uv sync --no-dev

dev:  ## Install with dev dependencies
	uv sync --all-extras

add:  ## Add a new dependency (usage: make add PKG=package-name)
	uv add $(PKG)

add-dev:  ## Add a new dev dependency (usage: make add-dev PKG=package-name)
	uv add --dev $(PKG)

run:  ## Run the development server with hot-reload
	uv run uvicorn src.agent:app --reload --host 0.0.0.0 --port 8000

run-prod:  ## Run the production server
	uv run uvicorn src.agent:app --host 0.0.0.0 --port 8000

test:  ## Run tests with coverage
	uv run pytest

test-unit:  ## Run unit tests only
	uv run pytest -m unit

test-integration:  ## Run integration tests only
	uv run pytest -m integration

test-watch:  ## Run tests in watch mode
	uv run pytest-watch

coverage:  ## Generate coverage report
	uv run pytest --cov --cov-report=html
	@echo "Coverage report generated at htmlcov/index.html"

lint:  ## Run all linters
	uv run ruff check src tests
	uv run mypy src

lint-fix:  ## Run linters and auto-fix issues
	uv run ruff check --fix src tests

format:  ## Format code with ruff
	uv run ruff format src tests

format-check:  ## Check code formatting without modifying
	uv run ruff format --check src tests

type-check:  ## Run type checking
	uv run mypy src

clean:  ## Clean up generated files
	rm -rf .venv
	rm -rf htmlcov
	rm -rf .pytest_cache
	rm -rf .ruff_cache
	rm -rf .mypy_cache
	rm -rf dist
	rm -rf build
	rm -rf *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

docker-build:  ## Build Docker image
	docker-compose build agent

docker-up:  ## Start services with Docker Compose
	docker-compose up

docker-up-d:  ## Start services in background
	docker-compose up -d

docker-down:  ## Stop and remove Docker containers
	docker-compose down

docker-logs:  ## Show Docker logs
	docker-compose logs -f agent

docker-shell:  ## Open a shell in the agent container
	docker-compose exec agent /bin/bash

db-migrate:  ## Run database migrations
	uv run alembic upgrade head

db-reset:  ## Reset database
	rm -f /app/database/daite.db
	$(MAKE) db-migrate

lock:  ## Update uv.lock file
	uv lock

sync:  ## Sync environment with uv.lock
	uv sync

upgrade:  ## Upgrade all dependencies
	uv lock --upgrade

upgrade-pkg:  ## Upgrade specific package (usage: make upgrade-pkg PKG=package-name)
	uv lock --upgrade-package $(PKG)
