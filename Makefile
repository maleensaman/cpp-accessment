.PHONY: help install format lint typecheck test test-cov clean run
.PHONY: docker-build docker-run docker-dev docker-stop docker-logs docker-clean
.PHONY: poetry-install poetry-update poetry-export

help:
	@echo "Available commands:"
	@echo ""
	@echo "Development:"
	@echo "  make install          - Install dependencies using Poetry"
	@echo "  make poetry-install   - Install dependencies with Poetry"
	@echo "  make poetry-update    - Update dependencies"
	@echo "  make poetry-export    - Export requirements.txt"
	@echo "  make format           - Format code with Ruff"
	@echo "  make lint             - Lint code with Ruff"
	@echo "  make lint-fix         - Lint and auto-fix issues"
	@echo "  make typecheck        - Type check with mypy"
	@echo "  make test             - Run tests"
	@echo "  make test-cov         - Run tests with coverage"
	@echo "  make check            - Run all checks (format, lint, typecheck, test)"
	@echo "  make clean            - Clean cache files"
	@echo "  make run              - Run the application locally"
	@echo ""
	@echo "Docker commands:"
	@echo "  make docker-build     - Build Docker image"
	@echo "  make docker-run       - Run production container"
	@echo "  make docker-dev       - Run development container with hot-reload"
	@echo "  make docker-stop      - Stop all containers"
	@echo "  make docker-logs      - Show container logs"
	@echo "  make docker-clean     - Remove containers and images"
	@echo "  make docker-rebuild   - Rebuild and restart containers"

# Poetry commands
poetry-install:
	poetry install --no-interaction

poetry-update:
	poetry update

poetry-export:
	poetry export -f requirements.txt --output requirements.txt --without-hashes

install: poetry-install

# Code quality
format:
	poetry run ruff check --select I --fix app/ tests/
	poetry run ruff format app/ tests/

lint:
	poetry run ruff check app/ tests/

lint-fix:
	poetry run ruff check --fix app/ tests/

typecheck:
	poetry run mypy app/ --ignore-missing-imports

# Testing
test:
	poetry run pytest tests/ -v

test-cov:
	poetry run pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html

# Combined check
check: format lint typecheck test
	@echo "All checks passed!"

# Cleanup
clean:
	@echo "Cleaning cache files..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name ".coverage" -delete 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "Cleanup complete!"

# Run locally
run:
	poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Docker commands
docker-build:
	@echo "Building Docker image..."
	docker build -t insight-service:latest .

docker-run:
	@echo "Starting production container..."
	docker compose up -d api
	@echo "Container started! Access at http://localhost:8000"
	@echo "View logs with: make docker-logs"

docker-dev:
	@echo "Starting development container with hot-reload..."
	docker compose --profile dev up api-dev
	@echo "Dev container started! Access at http://localhost:8000"

docker-stop:
	@echo "Stopping all containers..."
	docker compose down
	@echo "Containers stopped!"

docker-logs:
	docker compose logs -f api

docker-logs-dev:
	docker compose logs -f api-dev

docker-clean:
	@echo "Removing containers, images, and volumes..."
	docker compose down -v
	docker rmi insight-service:latest 2>/dev/null || true
	@echo "Cleanup complete!"

docker-rebuild:
	@echo "Rebuilding and restarting containers..."
	docker compose down
	docker compose up --build -d
	@echo "Containers rebuilt and started!"

docker-ps:
	@echo "Running containers:"
	@docker compose ps

# Health check
docker-health:
	@echo "Checking container health..."
	@curl -f http://localhost:8000/api/v1/health || echo "Health check failed!"
