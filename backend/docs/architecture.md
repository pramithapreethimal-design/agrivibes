# AgriVibe – Extended System Architecture

## 1. Architecture Diagram

```mermaid
flowchart TB
    Farmer["Farmer"]
    UI["Gradio Frontend"]
    API["FastAPI Backend"]

    subgraph Language["Case 7 – Multilingual Layer"]
        LS["Language Service"]
        GL["Agricultural Glossary"]
        CHECK["Number and Field ID Verification"]
    end

    ORCH["Orchestrator Agent"]

    subgraph Agents["Specialist Agents"]
        FIELD["FieldOracle – Knowledge Agent"]
        SAT["FieldSat – Satellite Data Agent"]
        OTHER["Other Agricultural Agents"]
        ADVISORY["Advisory Agent"]
    end

    subgraph Case6["Case 6 – Document Versioning"]
        SCOPE["Document Scope Selection"]
        RETRIEVAL["Scoped Retrieval"]
        FILTER["Metadata Filtering"]
        PINECONE[("Pinecone Vector Database")]
    end

    SUPABASE[("Supabase / Structured Data")]
    COPERNICUS["Copernicus Data Services"]
    LANGFUSE["Langfuse Monitoring"]

    Farmer --> UI
    UI --> API
    API --> LS
    GL --> LS
    LS --> ORCH
    ORCH --> SCOPE
    SCOPE --> FIELD
    FIELD --> RETRIEVAL
    RETRIEVAL --> FILTER
    FILTER --> PINECONE

    ORCH --> SAT
    SAT --> COPERNICUS
    ORCH --> OTHER
    OTHER --> SUPABASE

    FIELD --> ADVISORY
    SAT --> ADVISORY
    OTHER --> ADVISORY
    ADVISORY --> ORCH

    ORCH --> LS
    LS --> CHECK
    CHECK --> UI

    API -.-> LANGFUSE
    ORCH -.-> LANGFUSE
```

## 2. Architecture Overview

### User Interface and API
- Gradio provides the farmer-facing interface.
- FastAPI handles incoming requests and connects them to the AI application.

### Case 7 – Multilingual Processing
- Detects Sinhala Unicode, English, and Singlish.
- Converts farmer messages into English for agent processing.
- Uses an agricultural glossary for consistent terminology.
- Translates the final response into the original language.
- Verifies important numbers and field identifiers.

### Orchestration and Specialist Agents
- The Orchestrator coordinates the specialist agents.
- FieldOracle retrieves agricultural knowledge.
- FieldSat provides satellite and agricultural data.
- Other agents support the remaining agricultural workflows.
- The Advisory Agent combines specialist findings.

### Case 6 – Document Versioning
- Agricultural PDFs are indexed in Pinecone with metadata.
- The Orchestrator selects `current`, `historical`, or `all`.
- FieldOracle passes the selected scope to the retrieval layer.
- Metadata filters enforce the selected document scope.

### Data and Monitoring
- Pinecone stores document chunks for knowledge retrieval.
- Supabase supports structured application data.
- Copernicus provides external satellite data.
- Langfuse supports application tracing and monitoring.

## 3. Deployment Architecture

The application runs on AWS EC2 using Docker Compose:

- Gradio Frontend – public access through port 7860.
- FastAPI Backend – internal port 8000.
- FieldSat MCP – internal port 8001.
- Docker Compose provides private service-to-service communication.
- Amazon ECR stores the container images.

See [deployment.md](deployment.md) for deployment and operations details.