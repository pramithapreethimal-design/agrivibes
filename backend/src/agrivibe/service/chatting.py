
from uuid import uuid4

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage, BaseMessage

from agrivibe.agents.orchestrator.memory import FarmerContext
from agrivibe.core.guardrails import start_recording
from agrivibe.core.tracing import Observability, run_config
from agrivibe.models.chat import ChatResponse
from agrivibe.service.answering import current_turn
from agrivibe.service.language import LanguageService


def tools_called(messages: list[BaseMessage]) -> list[str]:
    """Lists the tools the orchestrator called, in order.

    Args:
        messages: The orchestrator's messages for one turn.

    Returns:
        The tool names. A specialist's own tool calls are not here: they stay inside
        the specialist's run.
    """
    return [call["name"] for message in messages if isinstance(message, AIMessage) for call in message.tool_calls]


class ChatService:
    """Runs the farmer's messages through the orchestrator."""

    def __init__(
        self,
        orchestrator,
        tracer: BaseCallbackHandler | None = None,
        observability: Observability | None = None,
        tags: list[str] | None = None,
        language_service: LanguageService | None = None,
    ):
        """Initializes the service.

        Args:
            orchestrator: The agent built by `build_orchestrator`.
            tracer: A callback handler to trace with, or None. Tests pass a recording one.
            observability: Langfuse, one trace per turn with a known id (Lesson 3). Takes precedence over `tracer`.
            tags: Tags for every trace, for example ["guardrails:on"].
            language_service: Detects the farmer's language and translates messages.
        """
        self.orchestrator = orchestrator
        self.tracer = tracer
        self.observability = observability
        self.tags = tags or []
        self.language_service = language_service

    async def chat(self, message: str, user_id: str, thread_id: str | None = None) -> ChatResponse:
        """Sends one message to the orchestrator and returns its reply.

        Args:
            message: What the farmer wrote.
            user_id: Who wrote it. Keys the farmer's long-term memory.
            thread_id: The conversation to continue. A new one is started when empty.

        Returns:
            The reply, the tools the orchestrator called for it, and the saved requirements
            and findings.
        """
        thread_id = thread_id or str(uuid4())
        trace_id, tracer = None, self.tracer

        if self.observability is not None:
            trace_id, tracer = self.observability.new_trace()

        events = start_recording()  # guardrails and tool errors append here during the run

        # Language Layer: detect the original language and prepare English input.
        original_language = "en"
        detected_language = "en"
        orchestrator_message = message

        config = run_config("chat", thread_id, tracer, user_id, self.tags)

        if self.language_service is not None:
            state = await self.orchestrator.aget_state(config)
            saved_language = (state.values or {}).get("language")

            language_result = await self.language_service.prepare_input(message)

            orchestrator_message = language_result.english_text
            detected_language = language_result.language

            # Retain the previous language only when the current message
            # cannot be confidently classified.
            if language_result.is_uncertain and saved_language:
                original_language = saved_language
            else:
                original_language = detected_language

        input_data = {
            "messages": [{"role": "user", "content": orchestrator_message}],
            "findings": {},
        }

        if self.language_service is not None:
            input_data["language"] = original_language

        result = await self.orchestrator.ainvoke(
            # The empty findings clear the last question's evidence (see merge_findings).
            input_data,
            config,
            context=FarmerContext(user_id=user_id),
        )

        if self.observability is not None and trace_id is not None:
            self.observability.record_events(trace_id, events)

        # Language Layer: translate the final answer into the farmer's response language.
        answer = result["messages"][-1].text

        if self.language_service is not None:
            answer = await self.language_service.translate_answer(
                answer,
                original_language,
            )

        return ChatResponse(
            message=message,
            user_id=user_id,
            thread_id=thread_id,
            answer=answer,
            language=detected_language,
            tools_called=tools_called(current_turn(result["messages"])),
            requirements=result.get("requirements"),
            findings=result.get("findings") or {},
            trace_id=trace_id,
            guardrails=sorted({name for name, _ in events}),
        )
