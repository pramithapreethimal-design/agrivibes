
from langchain.tools import BaseTool, tool
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

from agrivibe.core.reranker import Reranker
from agrivibe.db.vectorstore import Category, DocumentScope, search_chunks


def format_passages(docs: list[Document]) -> str:
    """Formats retrieved chunks as text for the model to read.

    Args:
        docs: The retrieved chunks.

    Returns:
        One block per chunk, headed by its passage ID and document details.
    """
    if not docs:
        return "No passages found."

    blocks = []

    for doc in docs:
        meta = doc.metadata

        source = meta.get("source", "unknown source")
        page = meta.get("page", "unknown")
        doc_id = meta.get("doc_id", "unknown document")
        effective_from = meta.get("effective_from", "unknown date")
        status = meta.get("status", "unknown")

        header = (
            f"[{doc.id}] {source}, page {page} "
            f"| Document ID: {doc_id} "
            f"| Effective from: {effective_from} "
            f"| Status: {status}"
        )

        blocks.append(header + "\n" + doc.page_content)

    return "\n\n".join(blocks)


def make_search_tool(
    vector_store: VectorStore,
    k: int,
    reranker: Reranker | None = None,
) -> BaseTool:
    """Wraps the vector store search as a tool the agent can call.

    Args:
        vector_store: The store to search.
        k: The number of passages each search returns.
        reranker: Re-scores the vector hits before the best k are kept.

    Returns:
        The search_knowledge tool.
    """

    @tool(response_format="content_and_artifact", parse_docstring=True)
    def search_knowledge(
        query: str,
        category: Category | None = None,
        document_scope: DocumentScope = "current",
    ) -> tuple[str, list[Document]]:
        """Search the FieldOracle knowledge base for passages about a question.

        Args:
            query: What to search for, written as a short search query,
                not the farmer's full message.
            category: Limit the search to one document class.
                cultivation_guide covers crop-growing instructions.
                policy covers government circulars, subsidies and mandates.
                farm_record covers information about a registered field.
                Leave empty to search everything.
            document_scope: Which document versions to retrieve.
                Use the exact scope supplied by the Orchestrator:
                current, historical, or all.

        Returns:
            The passages as text for the model, and the documents themselves
            as the artifact.
        """

        docs = [
            doc
            for doc, _score in search_chunks(
                vector_store,
                query,
                k,
                category,
                reranker,
                document_scope=document_scope,
            )
        ]

        return format_passages(docs), docs

    return search_knowledge
