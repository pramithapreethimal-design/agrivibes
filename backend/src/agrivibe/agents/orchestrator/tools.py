
"""The specialists, wrapped as tools. The orchestrator calls an agent the way it calls any tool.

This is LangChain's subagents pattern: each tool runs its specialist with ainvoke
and hands back the answer. The tools also connect the specialists to central memory.
"""

import json
import logging

from langchain.messages import ToolMessage
from langchain.tools import BaseTool, ToolRuntime, tool
from langgraph.types import Command

from agrivibe.agents.fieldsat import FieldContext
from agrivibe.agents.orchestrator.memory import (
    AgriVibeState,
    FarmerContext,
    Finding,
    Requirements,
)
from agrivibe.db.vectorstore import DocumentScope

logger = logging.getLogger(__name__)


def brief(task: str, requirements: Requirements | None) -> str:
    """Puts saved requirements above the task."""
    if not requirements:
        return task

    return (
        f"Field: {requirements['field_id']} ({requirements['crop']})\n"
        f"Farmer's problem: {requirements['problem']}\n"
        f"Time frame: {requirements['timeframe']}\n\n"
        f"{task}"
    )


def as_text(finding: Finding) -> str:
    """Writes a finding for a model to read."""
    if not finding["data"]:
        return finding["summary"]

    return f"{finding['summary']}\nData: {json.dumps(finding['data'])}"


def failed(error: Exception) -> Finding:
    """Creates a finding when a specialist fails."""
    return Finding(
        summary=f"This agent failed and returned nothing ({error}).",
        data={},
    )


def save_finding(
    name: str,
    finding: Finding,
    runtime: ToolRuntime,
) -> Command:
    """Writes a specialist's finding to central memory."""
    return Command(
        update={
            "findings": {name: finding},
            "messages": [
                ToolMessage(
                    as_text(finding),
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )


@tool(parse_docstring=True)
def save_requirements(
    field_id: str,
    crop: str,
    problem: str,
    timeframe: str,
    runtime: ToolRuntime[FarmerContext, AgriVibeState],
) -> Command:
    """Save what the farmer needs.

    Args:
        field_id: The field's ID, exactly as FieldSat gives it.
        crop: The crop on the field.
        problem: The farmer's question or problem.
        timeframe: The period it is about. Use now if none was given.
    """
    requirements = Requirements(
        field_id=field_id,
        crop=crop,
        problem=problem,
        timeframe=timeframe,
    )

    if runtime.store is not None:
        runtime.store.put(
            ("farmers", runtime.context.user_id),
            "farm",
            {
                "field_id": field_id,
                "crop": crop,
            },
        )

    return Command(
        update={
            "requirements": requirements,
            "messages": [
                ToolMessage(
                    f"Saved: {requirements}",
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )


def make_specialist_tools(
    weather_agent,
    farm_context_agent,
    knowledge_agent,
    advisory_agent,
) -> list[BaseTool]:
    """Wraps each specialist agent as an orchestrator tool."""

    async def ask_fieldsat_agent(
        agent,
        name: str,
        task: str,
        runtime: ToolRuntime[FarmerContext, AgriVibeState],
    ):
        """Runs the Weather or Farm Context Agent."""
        requirements = runtime.state.get("requirements")

        if not requirements:
            finding = Finding(
                summary="No field is saved yet. Call save_requirements first.",
                data={},
            )
            return save_finding(name, finding, runtime)

        try:
            result = await agent.ainvoke(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": brief(task, requirements),
                        }
                    ]
                },
                context=FieldContext(
                    field_id=requirements["field_id"]
                ),
            )

            report = result["structured_response"]

            finding = Finding(
                summary=report.summary,
                data=report.data or {},
            )

        except Exception as error:
            logger.exception("%s failed", agent.name)
            finding = failed(error)

        return save_finding(name, finding, runtime)

    @tool(parse_docstring=True)
    async def ask_weather_agent(
        task: str,
        runtime: ToolRuntime[FarmerContext, AgriVibeState],
    ) -> Command:
        """Ask the Weather Agent about rain on the farmer's field.

        Use it for field conditions and timing field work.

        Args:
            task: What you need, for example rain in the last week
                and the next 48 hours.
        """
        return await ask_fieldsat_agent(
            weather_agent,
            "weather",
            task,
            runtime,
        )

    @tool(parse_docstring=True)
    async def ask_farm_context_agent(
        task: str,
        runtime: ToolRuntime[FarmerContext, AgriVibeState],
    ) -> Command:
        """Ask the Farm Context Agent about field health.

        Use it for satellite NDVI trends, uniformity and data quality.

        Args:
            task: What you need, for example NDVI trend over the last 14 days.
        """
        return await ask_fieldsat_agent(
            farm_context_agent,
            "farm_context",
            task,
            runtime,
        )

    @tool(parse_docstring=True)
    async def ask_knowledge_agent(
        question: str,
        runtime: ToolRuntime[FarmerContext, AgriVibeState],
        document_scope: DocumentScope = "current",
    ) -> Command:
        """Ask the Agri Knowledge Agent (FieldOracle).

        It searches cultivation guides, government policies and farm records.

        Args:
            question: A complete question that makes sense on its own.
            document_scope: Document version scope. Use current for present-day
                questions, historical for past seasons or years, and all for
                explicit comparisons of old and current documents.
        """
        task = brief(
            (
                f"Document retrieval scope: {document_scope}. "
                f"You MUST use this exact scope for every search_knowledge call.\n\n"
                f"Farmer's question: {question}"
            ),
            runtime.state.get("requirements"),
        )

        try:
            result = await knowledge_agent.ainvoke(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": task,
                        }
                    ]
                }
            )

            answer = result["structured_response"]

            answer_text = " ".join(
                f"{sentence.sentence} [{', '.join(sentence.citations)}]"
                for sentence in answer.sentences
            )

            citations = list(
                dict.fromkeys(
                    citation
                    for sentence in answer.sentences
                    for citation in sentence.citations
                )
            )

            finding = Finding(
                summary=(
                    answer_text
                    if answer.found and answer_text
                    else "The knowledge base does not cover this."
                ),
                data={
                    "found": answer.found,
                    "citations": citations,
                },
            )

        except Exception as error:
            logger.exception("%s failed", knowledge_agent.name)
            finding = failed(error)

        return save_finding("knowledge", finding, runtime)

    @tool(parse_docstring=True, return_direct=True)
    async def ask_advisory_agent(
        decision: str,
        runtime: ToolRuntime[FarmerContext, AgriVibeState],
    ) -> str:
        """Ask the Advisory Agent for the final recommendation.

        Call it last, after the required specialists have returned their evidence.

        Args:
            decision: The decision in one sentence, for example
                should the farmer spray fungicide this week?
        """
        findings = runtime.state.get("findings") or {}

        evidence = "\n\n".join(
            f"{name}:\n{as_text(finding)}"
            for name, finding in findings.items()
        )

        task = brief(
            (
                f"Decision to make: {decision}\n\n"
                f"Evidence:\n{evidence or 'None. No specialist was asked.'}"
            ),
            runtime.state.get("requirements"),
        )

        try:
            result = await advisory_agent.ainvoke(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": task,
                        }
                    ]
                }
            )

            return result["messages"][-1].text

        except Exception as error:
            logger.exception("%s failed", advisory_agent.name)
            return failed(error)["summary"]

    return [
        ask_weather_agent,
        ask_farm_context_agent,
        ask_knowledge_agent,
        ask_advisory_agent,
    ]
