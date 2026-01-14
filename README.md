# Smart Summary & Insight Service

AI-powered backend service that analyzes structured business data and free-text notes to generate intelligent summaries, key insights, and actionable recommendations.

## Features

- **AI-Generated Summaries**: Concise summaries of complex structured data and notes
- **Key Insights Extraction**: Automatically identifies important points categorized by type
- **Action Recommendations**: Suggests prioritized next steps with deadlines
- **Confidence Scoring**: Provides confidence metrics for generated outputs
- **Production-Ready**: Clean architecture, error handling, logging, and monitoring
- **RESTful API**: Well-designed API with OpenAPI documentation
- **Docker Support**: Containerized deployment with health checks

## Prerequisites

- **Python 3.11+** (for local development)
- **Poetry** - Python dependency management
- **Docker & Docker Compose** (for containerized deployment)
- **Make** - For running commands (optional but recommended)

## Quick Start

### Option 1: Local Development Setup

1. **Install Poetry** (if not already installed):
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. **Clone the repository and navigate to project directory**:
   ```bash
   git clone https://github.com/maleensaman/cpp-accessment.git
   cd cpp-assessment
   ```

3. **Install dependencies**:
   ```bash
   make install
   # or
   poetry install
   ```

4. **Run the application**:
   ```bash
   make run
   # or
   poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

5. **Access the API**:
   - API: http://localhost:8000
   - Interactive docs: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc
   - Health check: http://localhost:8000/api/v1/health

### Option 2: Docker Deployment

1. **Build and run with Docker Compose (production)**:
   ```bash
   make docker-build
   make docker-run
   # or
   docker compose up -d api
   ```

2. **Run in development mode with hot-reload**:
   ```bash
   make docker-dev
   # or
   docker compose --profile dev up api-dev
   ```

3. **View logs**:
   ```bash
   make docker-logs
   # or
   docker compose logs -f api
   ```

4. **Stop containers**:
   ```bash
   make docker-stop
   # or
   docker compose down
   ```

## Development

### Available Make Commands

Run `make help` to see all available commands:

**Development:**
- `make install` - Install dependencies using Poetry
- `make format` - Format code with Ruff
- `make lint` - Lint code with Ruff
- `make lint-fix` - Lint and auto-fix issues
- `make typecheck` - Type check with mypy
- `make test` - Run tests
- `make test-cov` - Run tests with coverage
- `make check` - Run all checks (format, lint, typecheck, test)
- `make clean` - Clean cache files
- `make run` - Run the application locally

**Docker:**
- `make docker-build` - Build Docker image
- `make docker-run` - Run production container
- `make docker-dev` - Run development container with hot-reload
- `make docker-stop` - Stop all containers
- `make docker-logs` - Show container logs
- `make docker-clean` - Remove containers and images
- `make docker-rebuild` - Rebuild and restart containers

### Code Quality

Run all checks before committing:
```bash
make check
```

This will run:
1. Code formatting (Ruff)
2. Linting (Ruff)
3. Type checking (mypy)
4. Tests (pytest)

### Testing

```bash
# Run tests
make test

# Run tests with coverage report
make test-cov
```

Coverage reports are generated in `htmlcov/` directory.

### Dependency Management

```bash
# Update dependencies
make poetry-update

# Export requirements.txt
make poetry-export
```

## API Documentation

Once the application is running, access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## Docker Commands Reference

```bash
# Build image
docker build -t insight-service:latest .

# Run production container
docker compose up -d api

# Run development container with hot-reload
docker compose --profile dev up api-dev

# View logs
docker compose logs -f api

# Stop containers
docker compose down

# Remove all containers, images, and volumes
docker compose down -v
docker rmi insight-service:latest

# Check container status
docker compose ps

# Health check
curl http://localhost:8000/api/v1/health
```
