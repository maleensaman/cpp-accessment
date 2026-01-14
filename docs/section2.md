# Section2 - Architecture & Design Document

## System Architecture

The service is built with three main layers - API, Business Logic, and AI Integration. I kept things simple and focused on separation of concerns since this makes the codebase way easier to maintain down the road.

https://www.mermaidchart.com/d/7fe7f589-4c50-4cf5-8f92-eb0d9297f5ec

The data flow is pretty straightforward. When a request comes in, FastAPI validates it using Pydantic models. Then AnalysisService takes over and coordinates everything - it calls the LLMService which handles all the Anthropic API stuff. Once we get the response back, AnalysisService builds the final output with metadata and sends it back through the API layer.
I intentionally kept each layer focused on one thing. The API layer doesn't care how analysis works, it just validates requests and formats responses. The business logic layer doesn't know anything about Claude or prompt engineering, it just orchestrates the flow. And the LLM layer is completely isolated so we could swap providers later if needed.

## Key Design Decisions

### Why This Architecture?

I went with a layered approach because it makes the code predictable and easy to change. When I need to tweak how we talk to Claude, I only touch the LLMService. When we need to add new business logic, I work in AnalysisService. The layers don't bleed into each other.
Another big reason was testability. With this setup, I can mock the LLM service and test business logic separately. Same with the API layer - I can test it without making actual API calls to Claude.

### Separation of Concerns

API Layer handles the HTTP side of things:
- Request validation using Pydantic (which also generates our OpenAPI docs automatically)
- Converting exceptions into proper HTTP status codes
- Health checks

Business Layer is where the orchestration happens:
- Coordinates the analysis process
- Tracks how long things take and how many tokens we're using
- Builds the final response structure
- Logs warnings when outputs look suspicious (low confidence, missing data, etc.)

AI Layer deals with Claude:
- Prompt construction - I split this into system and user prompts
- API communication and error handling (timeouts, rate limits, etc.)
- Response parsing - Claude sometimes wraps JSON in markdown code blocks, so I handle that
- Validation of the outputs

### Isolating AI Logic

This was important to me. The LLMService is completely decoupled from business logic. AnalysisService just calls `await llm_service.analyze()` and gets results back. It doesn't know anything about prompts or how Claude works.
This means if we need to support GPT or another model later, we could create a provider interface and swap implementations without touching the business logic at all.

## Scalability & Extensibility

### Growing the System

The architecture should handle new use cases pretty well. If we need sentiment analysis or document summarization, we can add new endpoints that reuse the LLMService infrastructure. The prompt construction is flexible enough to handle different analysis types.
For multiple LLM providers, I'd add an abstract base class and implement different providers. The config would control which one gets used. Something like:

```python
class LLMProvider(ABC):
    async def analyze(self, data, notes): pass

# Then Anthropic, OpenAI, Gemini, xAI, Grok, MiniMax, etc.
```

Since everything is already async, adding background processing with Celery or similar would be straightforward. We'd just wrap the analysis call and return a task ID instead of waiting.

### What Breaks First

Being realistic, here's what would hit limits as we scale:

- LLM API rate limits - This is probably the first bottleneck. Anthropic has rate limits, and once we hit significant traffic we'd need to implement queuing or use multiple API keys. Each request takes 1-3 seconds and we can't parallelize beyond their limits.
- Cost - LLM calls aren't free. At scale, token costs add up fast. We'd need caching for repeated requests and maybe request deduplication. I'm logging token usage now so we can track this.
- Response time - Right now every request waits for Claude. There's no caching, so identical requests still hit the API. Adding Redis would help a lot here - cache responses with a reasonable TTL and serve them instantly for repeated queries.
- Statelessness - Currently the service is stateless which is good for horizontal scaling. But once we add caching or need to track usage per user, we'd need shared state (Redis or a database).

I didn't implement caching yet because it wasn't required for the MVP, but it's definitely the next thing I'd add.

## LLM Considerations

### Prompt Strategy

I split prompts into system and user messages. The system prompt defines Claude's role and the output format we want - it basically acts as the instruction manual. I specify the exact JSON schema we expect, the categories that are valid, how many key points to include, etc.
The user prompt is just the actual data - structured JSON and notes. This separation makes it easier to version control the instructions and makes the prompts more maintainable.
I also spent time on the output format specification. Instead of letting Claude return freeform text, I force a JSON structure. This reduces hallucination and makes parsing way more reliable.

### Dealing with Bad Outputs

LLMs are unpredictable sometimes. Here's what I'm doing to handle that:

- Defensive parsing: Anthropic occasionally wraps JSON in markdown code blocks even though I tell it not to. So I strip those out before parsing. I also validate that all required fields exist and have sensible values.
- Confidence scoring: I ask Claude to include a confidence score (0-1) with every response. Then I log warnings when confidence is low. This gives us a signal that the output might not be great.
- Category validation: I define specific categories in the prompt (business_health, opportunity, risk, etc). If Claude returns something else, I log it. This prevents made-up categories.
- Quality metrics: I'm logging metrics like how many key points were generated, how many actions, processing time, token usage. This gives us visibility into output quality over time.

### Quality Control & Evaluation

Right now I'm tracking metrics but not doing much with them yet. For production, here's what I'd add:

- Human feedback loop: Add a simple thumbs up/down on results. When confidence is low, flag those for manual review. Track which types of inputs produce good vs bad outputs.
- A/B testing: Once we have some baseline, test prompt variations. Send 50% of traffic to prompt A and 50% to prompt B, measure which gets better user feedback.
- Consistency testing: Send the same input twice and compare outputs. High variance means the prompt or temperature needs tuning.
- Cost monitoring: Track tokens per request and watch for outliers. Some requests might use way more tokens than others, we should understand why.

I kept evaluation simple for now since this is an MVP, but the foundation is there to build on.

## Wrapping Up

The architecture is designed to be practical - not over-engineered, but ready to scale when needed. The main principles I followed were:
Keep the layers separate so we can change one without breaking others. Make sure everything fails gracefully with good logging. Track quality metrics from day one. Stay stateless for easy horizontal scaling. Use configuration over hardcoded values.
Next steps would be adding caching (probably Redis), persistent storage for audit logs, and better monitoring with Prometheus. But for getting started, this foundation should work well.
