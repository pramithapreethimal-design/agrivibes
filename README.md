# AgriVibe

AgriVibe is an AI-powered agricultural advisory application that helps farmers access reliable, context-aware farming guidance. It combines Retrieval-Augmented Generation (RAG), specialized AI agents, satellite-based field analysis, and multilingual support.

## Main Features

- **AI Agricultural Advisory:** Provides farming recommendations using agricultural knowledge and field context.
- **Document Versioning (Case 6):** Distinguishes current and historical agricultural documents to avoid relying on outdated guidance.
- **Multilingual Support (Case 7):** Supports English, Sinhala Unicode, and Singlish.
- **FieldSat Integration:** Uses satellite data and MCP tools for field analysis, including NDVI.
- **Safety and Monitoring:** Includes guardrails, moderation, and Langfuse tracing.

## Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Docker with Compose v2
- OpenAI API key
- Pinecone API key
- Copernicus Data Space OAuth client credentials

## Environment Configuration

Copy the relevant example environment files and configure the required credentials:

| File | Purpose |
|---|---|
| `.env.example` | Root and Docker Compose configuration |
| `backend/.env.example` | Backend API, Pinecone, OpenAI, retrieval, safety and Langfuse configuration |
| `fieldsat/.env.example` | Copernicus Data Space credentials |
| `frontend/.env.example` | Frontend API connection and application settings |

Never commit actual `.env` files or API credentials.

See the [Backend README](backend/README.md) for detailed backend configuration.

## Run Locally

Start the FieldSat service:

```powershell
cd fieldsat
uv sync
Copy-Item .env.example .env
uv run fieldsat --transport http --port 8001
```

In a separate terminal, start the backend:

```powershell
cd backend
uv sync
Copy-Item .env.example .env
uv run fastapi dev
```

In another terminal, start the frontend:

```powershell
cd frontend
uv sync
Copy-Item .env.example .env
$env:AGRIVIBE_BACKEND_MODE = "lesson2"
uv run python app.py
```

Configure the required API keys in the relevant `.env` files before starting the services.

## Run with Docker Compose

From the project root:

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

The application is available at:

http://localhost:7860

To stop the services:

```powershell
docker compose down
```

## Run Tests

Run the test suites separately:

```powershell
cd backend
uv run pytest
```

```powershell
cd frontend
uv run pytest
```

```powershell
cd fieldsat
uv run pytest
```

## Traffic Testing

From the project root, run the backend traffic script:

```powershell
cd backend
uv run python scripts/traffic.py --url http://localhost:8000
```

## Documentation

| Document | Description |
|---|---|
| [Backend README](backend/README.md) | Backend setup, architecture, RAG implementation, agents and Langfuse integration |
| [Evaluation Framework](backend/docs/evaluation.md) | Golden dataset, automated evaluation, Case 6 and Case 7 results, manual evaluation and Langfuse evidence |
| [AWS Deployment Guide](backend/docs/deployment.md) | Deployment architecture, production configuration, security, verification, monitoring and teardown |

## Demo Video

The AgriVibe project demonstration video covers the system architecture, main features, and the two implemented extensions:

- **Case 6 – Document Versioning:** Demonstrates current and historical document retrieval.
- **Case 7 – Multilingual Support:** Demonstrates English, Sinhala Unicode, and Singlish support.
- **AWS Deployment:** Demonstrates the deployed application.
- **Langfuse Monitoring:** Shows AI execution traces and monitoring.

**Watch the AgriVibe Demo:**

[AgriVibe – Project Demonstration](https://www.youtube.com/watch?v=7FwJWrzUMqI)
