# DevOps & Production Thinking

## How I'd Deploy This

I'd run this on AWS ECS or similar container platform. The Docker setup is already there - just needs to be pushed to ECR and deployed behind a load balancer. The service is stateless so scaling is straightforward - just add more containers. I'd probably start with Fargate since there's no cluster to manage. For local development, the docker-compose setup works great. Devs can run `make docker-dev` and have an environment that matches production.

## What I'd Monitor
- Request rate and response times
- Error rates by status code
- LLM call duration and token usage
- Confidence scores (track quality over time)
- Container health (CPU, memory)
- Token usage per day
- Requests × tokens × Claude pricing

I'd use cloudwatch for basics and set up alerts for error spikes or response time degradation. The health endpoint is already implemented with LLM connectivity checks, so that covers basic uptime monitoring.
For production I'd add Prometheus for custom metrics and maybe distributed tracing to see where time gets spent in each request.

## Handling Failures

### Timeouts / Slow LLM Responses

The service already handles this - I set a 60 second timeout on LLM calls (configurable via `LLM_TIMEOUT`). If the provider times out, we catch it and return a proper 504 error to the client.

For production I'd add:
- Retry logic (one retry with backoff)
- Circuit breaker pattern if we see lots of failures
- Maybe queue requests during high load instead of dropping them

### Partial Failures

I tried to handle failures gracefully:
- LLM API errors: 502 Bad Gateway, client can retry
- Bad LLM response: Parse defensively, log warnings, return best effort or 400 if unusable
- Invalid input: Pydantic catches it early, clear 422 error
- Unexpected errors: Global handler returns generic 500, logs full trace

The idea is to fail gracefully and give clients actionable feedback instead of just crashing.

### Model Regressions

This one's tricky since LLM behavior can change without warning. My approach:

#### Detection:
- Track confidence scores and output quality metrics over time
- Run daily synthetic tests and compare results
- Alert if averages shift significantly (confidence drops, empty responses, etc.)

#### Response:
- Pin to specific model versions when possible
- Keep prompt variations ready to test
- Consider fallback to another provider (OpenAI's GPT models as backup)
- Flag low confidence outputs for human review

I'm already logging quality metrics, so the data's there. Just need dashboards to visualize trends.

## CI/CD

I set up GitHub Actions to run on every push:
- Lint + Format (Ruff)
- Type Check (mypy)
- Tests (pytest with coverage)
- Security Scan (Bandit, Safety)
- Docker Build (on main branch)

The pipeline caches dependencies so builds are fast. Right now it just does CI - for actual deployment I'd add:
- Push to ECR on successful builds
- Deploy automatically
- Auto rollback if health checks fail

Pretty standard setup. The Dockerfile is production-ready (multi-stage build, non-root user, health checks), so deployment would be straightforward.
