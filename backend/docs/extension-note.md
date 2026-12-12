# AgriVibe Extension Note – Cases 6 and 7

## 1. Overview

AgriVibe was extended with two capabilities to improve agricultural knowledge retrieval and communication with Sri Lankan farmers.

- **Case 6 – Document Versioning:** Supports retrieval of current and historical agricultural documents.
- **Case 7 – Multilingual Support:** Supports Sinhala Unicode, English, and Singlish input and responses.

These extensions improve the relevance of agricultural information and make the system more accessible to farmers.

## 2. Case 6 – Document Versioning

### Problem

Agricultural policies, subsidies, and cultivation guidelines can change over time. Retrieving outdated information as current advice may mislead farmers.

The system therefore needs to distinguish between current and historical documents and support comparisons between document versions.

### Design and Implementation

Each uploaded PDF is split into chunks and indexed in the vector database.

Each chunk stores metadata including:

- Document ID
- Source filename
- Document category
- Document status (`current` or `old`)
- Effective-from date

The retrieval system supports three document scopes:

| Scope | Purpose |
|---|---|
| `current` | Retrieve current documents |
| `historical` | Retrieve older documents |
| `all` | Retrieve both current and historical documents |

The Orchestrator selects the appropriate scope based on the farmer's question. FieldOracle receives that scope and passes it to the retrieval layer.

The retrieval layer enforces the selection using vector database metadata filters.

**Key design principle:** The Orchestrator decides the scope; the retrieval layer enforces it.

### Integration Point

The extension integrates with the existing knowledge retrieval workflow:

1. PDF indexing through `KnowledgeService.index_pdf()`.
2. Scope selection through the Orchestrator.
3. Scope forwarding through the Knowledge Agent