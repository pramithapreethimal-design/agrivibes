
import asyncio

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

from agrivibe.agents.advisory import build_advisory_agent
from agrivibe.agents.farm_context import build_farm_context_agent
from agrivibe.agents.fieldoracle import build_fieldoracle_agent
from agrivibe.agents.orchestrator import build_orchestrator
from agrivibe.agents.weather import build_weather_agent
from agrivibe.core.guardrails import (
    advisory_guardrails,
    orchestrator_guardrails,
    specialist_guardrails,
)
from agrivibe.dependencies import get_chat_service
from agrivibe.main import app
from agrivibe.service.chatting import ChatService
from agrivibe.service.language import LanguageAnalysis, LanguageService
from tests.conftest import upload
from tests.fakes import ScriptedChatModel, load_fake_fieldsat


MINNERIYA = "SL-PADDY-MINNERIYA"

REQUIREMENTS = {
    "field_id": MINNERIYA,
    "crop": "paddy",
    "problem": "is the field stressed",
    "timeframe": "now",
}


# Language Layer test fakes


class FakeLanguageAnalyzer:
    """Returns predefined language analyses in sequence."""

    def __init__(self, analyses):
        self.analyses = list(analyses)

    async def ainvoke(self, messages):
        return self.analyses.pop(0)


class FakeLanguageModel:
    """Simulates language detection and answer translation."""

    def __init__(self, analyses):
        self.analyzer = FakeLanguageAnalyzer(analyses)
        self.translation_calls = 0

    def with_structured_output(self, schema):
        assert schema is LanguageAnalysis
        return self.analyzer

    async def ainvoke(self, messages):
        self.translation_calls += 1

        # Messages may be tuples such as ("human", answer)
        # or message objects with a content attribute.
        last_message = messages[-1]

        if isinstance(last_message, tuple):
            original_answer = last_message[1]
        else:
            original_answer = last_message.content

        # Preserve numbers required by the Language Layer.
        import re

        numbers = re.findall(
            r"(?<![A-Za-z])\d+(?:[.,]\d+)*%?(?![A-Za-z])",
            original_answer,
        )

        translated_answer = "Translated answer"

        if numbers:
            translated_answer += " " + " ".join(numbers)

        return AIMessage(content=translated_answer)


def make_language_service(*analyses):
    """Create a LanguageService with predefined language analyses."""

    model = FakeLanguageModel(analyses)
    return LanguageService(model), model


def calls(*tool_calls):
    """One model turn that calls one or more tools. Several calls run in parallel."""

    return AIMessage(
        content="",
        tool_calls=[
            {"name": name, "args": args, "id": f"{name}-{i}"}
            for i, (name, args) in enumerate(tool_calls)
        ],
    )


def use_orchestrator(
    vector_store,
    settings=None,
    moderate=None,
    language_service=None,
    **replies,
):
    """Build the real agents, each with a scripted model, and puts them behind POST /chat.

    Pass `settings` to add the guardrails those settings ask for (Lesson 3),
    `moderate` to stand in for the moderation model, and `language_service`
    to enable the Language Layer.

    Returns the orchestrator and the scripted models by name,
    so a test can read what each model was sent.
    """

    names = [
        "orchestrator",
        "weather",
        "farm_context",
        "knowledge",
        "advisory",
    ]

    models = {
        name: ScriptedChatModel(replies=list(replies.get(name, [])))
        for name in names
    }

    fieldsat = asyncio.run(load_fake_fieldsat())

    specialist_guards = (
        specialist_guardrails(settings) if settings else []
    )

    agent = build_orchestrator(
        models["orchestrator"],
        fieldsat,
        build_weather_agent(
            models["weather"],
            fieldsat,
            specialist_guards,
        ),
        build_farm_context_agent(
            models["farm_context"],
            fieldsat,
            specialist_guards,
        ),
        build_fieldoracle_agent(
            models["knowledge"],
            vector_store,
        ),
        build_advisory_agent(
            models["advisory"],
            advisory_guardrails(settings) if settings else [],
        ),
        checkpointer=InMemorySaver(),
        store=InMemoryStore(),
        guardrails=(
            orchestrator_guardrails(settings, moderate)
            if settings
            else []
        ),
    )

    service = ChatService(
        agent,
        language_service=language_service,
    )

    app.dependency_overrides[get_chat_service] = lambda: service

    return agent, models


def chat(client, message, user_id="farmer-001", thread_id=None):
    return client.post(
        "/chat",
        json={
            "message": message,
            "user_id": user_id,
            "thread_id": thread_id,
        },
    ).json()


FIELD_STATE = {
    "orchestrator": [
        calls(("save_requirements", REQUIREMENTS)),
        calls(
            ("ask_farm_context_agent", {"task": "NDVI trend over 14 days"}),
            ("ask_weather_agent", {"task": "Rain last week and next 48 hours"}),
        ),
        AIMessage(
            content=(
                "Your field got less green in the last two weeks, "
                "and more heavy rain is coming."
            )
        ),
    ],
    "farm_context": [
        calls(
            (
                "get_satellite_analysis",
                {"field_id": MINNERIYA, "comparison_days": 14},
            )
        ),
        AIMessage(content="NDVI fell 15.2% in 14 days."),
    ],
    "weather": [
        calls(
            ("get_weather_context", {"field_id": MINNERIYA})
        ),
        AIMessage(content="46 mm of rain expected in 48 hours."),
    ],
}


def test_field_state_question_calls_two_specialists_in_parallel(
    client,
    vector_store,
):
    use_orchestrator(vector_store, **FIELD_STATE)

    body = chat(client, "Is my Minneriya field stressed?")

    assert body["tools_called"] == [
        "save_requirements",
        "ask_farm_context_agent",
        "ask_weather_agent",
    ]

    assert body["answer"].startswith("Your field got less green")


def test_knowledge_question_returns_fieldoracle_citations(
    client,
    vector_store,
):
    upload(
        client,
        "fertiliser_subsidy_circular_2026.pdf",
        "policy",
    )

    first = next(iter(vector_store.store))

    use_orchestrator(
        vector_store,
        orchestrator=[
            calls(
                (
                    "ask_knowledge_agent",
                    {
                        "question": (
                            "When do fertiliser subsidy claims close?"
                        )
                    },
                )
            ),
            AIMessage(
                content=f"Claims close on 15 November 2026. [{first}]"
            ),
        ],
        knowledge=[
            calls(
                (
                    "search_knowledge",
                    {
                        "query": "subsidy claim deadline",
                        "category": "policy",
                    },
                )
            ),
            calls(
                (
                    "CitedAnswer",
                    {
                        "found": True,
                        "sentences": [
                            {
                                "sentence": (
                                    "Claims close on 15 November 2026."
                                ),
                                "citations": [first],
                            }
                        ],
                    },
                )
            ),
        ],
    )

    body = chat(
        client,
        "When do subsidy claims close?",
    )

    assert body["tools_called"] == ["ask_knowledge_agent"]

    assert body["findings"] == {
        "knowledge": {
            "summary": f"Claims close on 15 November 2026. [{first}]",
            "data": {
                "found": True,
                "citations": [first],
            },
        }
    }


def test_a_failing_specialist_does_not_end_the_chat(
    client,
    vector_store,
):
    use_orchestrator(
        vector_store,
        orchestrator=[
            calls(("save_requirements", REQUIREMENTS)),
            calls(
                ("ask_weather_agent", {"task": "Rain last week"})
            ),
            AIMessage(
                content="The weather data is unavailable right now."
            ),
        ],
        weather=[],
    )

    body = chat(
        client,
        "Has it rained on my Minneriya field?",
    )

    assert body["answer"] == (
        "The weather data is unavailable right now."
    )

    assert body["findings"]["weather"]["summary"].startswith(
        "This agent failed"
    )

    assert body["findings"]["weather"]["data"] == {}


def test_follow_up_keeps_the_conversation(client, vector_store):
    agent, _ = use_orchestrator(
        vector_store,
        orchestrator=[
            calls(("list_fields", {})),
            AIMessage(
                content=(
                    "Which field? Minneriya Paddy Fields "
                    "is the one I know."
                )
            ),
            AIMessage(
                content="Thanks, I will use SL-PADDY-MINNERIYA."
            ),
        ],
    )

    first = chat(
        client,
        "Is my field stressed?",
    )

    second = chat(
        client,
        "Minneriya",
        thread_id=first["thread_id"],
    )

    assert first["tools_called"] == ["list_fields"]
    assert second["tools_called"] == []

    messages = agent.get_state(
        {
            "configurable": {
                "thread_id": first["thread_id"],
            }
        }
    ).values["messages"]

    assert [
        m.text for m in messages if m.type == "human"
    ] == [
        "Is my field stressed?",
        "Minneriya",
    ]


def test_a_specialist_needs_a_saved_field(client, vector_store):
    _, models = use_orchestrator(
        vector_store,
        orchestrator=[
            calls(
                (
                    "ask_weather_agent",
                    {"task": "Rain last week"},
                )
            ),
            AIMessage(content="Which field do you mean?"),
        ],
    )

    body = chat(
        client,
        "Has it rained?",
    )

    assert body["findings"]["weather"]["summary"].startswith(
        "No field is saved yet"
    )

    assert models["weather"].calls == 0


# Central memory


def test_specialists_read_the_requirements_and_write_findings(
    client,
    vector_store,
):
    _, models = use_orchestrator(
        vector_store,
        **FIELD_STATE,
    )

    body = chat(
        client,
        "Is my Minneriya field stressed?",
    )

    assert body["requirements"] == REQUIREMENTS

    assert body["findings"]["weather"]["summary"] == (
        "46 mm of rain expected in 48 hours."
    )

    assert (
        body["findings"]["weather"]["data"]["rainfall_last_7_days_mm"]
        == 112.0
    )

    assert body["findings"]["farm_context"]["summary"] == (
        "NDVI fell 15.2% in 14 days."
    )

    assert (
        body["findings"]["farm_context"]["data"]["field_id"]
        == MINNERIYA
    )

    task = models["weather"].received[0][-1].text

    assert task.startswith(
        f"Field: {MINNERIYA} (paddy)"
    )

    assert task.endswith(
        "Rain last week and next 48 hours"
    )


def test_a_new_message_clears_findings_but_keeps_requirements(
    client,
    vector_store,
):
    replies = dict(FIELD_STATE)

    replies["orchestrator"] = (
        FIELD_STATE["orchestrator"]
        + [
            calls(
                (
                    "ask_knowledge_agent",
                    {
                        "question": (
                            "When is the first top dressing due?"
                        )
                    },
                )
            ),
            AIMessage(
                content="The knowledge base does not say."
            ),
        ]
    )

    replies["knowledge"] = [
        calls(
            (
                "search_knowledge",
                {"query": "first top dressing"},
            )
        ),
        calls(
            (
                "CitedAnswer",
                {
                    "found": False,
                    "sentences": [],
                },
            )
        ),
    ]

    use_orchestrator(
        vector_store,
        **replies,
    )

    first = chat(
        client,
        "Is my Minneriya field stressed?",
    )

    second = chat(
        client,
        "When is the first top dressing due?",
        thread_id=first["thread_id"],
    )

    assert second["findings"] == {
        "knowledge": {
            "summary": "The knowledge base does not cover this.",
            "data": {
                "found": False,
                "citations": [],
            },
        }
    }

    assert second["requirements"] == REQUIREMENTS


def test_the_farm_is_remembered_in_a_new_conversation(
    client,
    vector_store,
):
    replies = dict(FIELD_STATE)

    replies["orchestrator"] = (
        FIELD_STATE["orchestrator"]
        + [
            AIMessage(content="Hello again."),
            AIMessage(content="Hello."),
        ]
    )

    _, models = use_orchestrator(
        vector_store,
        **replies,
    )

    chat(
        client,
        "Is my Minneriya field stressed?",
        user_id="farmer-001",
    )

    chat(
        client,
        "Hi",
        user_id="farmer-001",
    )

    chat(
        client,
        "Hi",
        user_id="farmer-002",
    )

    same_farmer = models["orchestrator"].received[-2][0].text
    other_farmer = models["orchestrator"].received[-1][0].text

    assert (
        f"This farmer's saved field is {MINNERIYA} (paddy)"
        in same_farmer
    )

    assert "This farmer's saved field" not in other_farmer


# The Advisory Agent


def test_a_decision_ends_with_the_advisory_agent(
    client,
    vector_store,
):
    upload(
        client,
        "paddy_cultivation_guide.pdf",
        "cultivation_guide",
    )

    passage = next(iter(vector_store.store))

    _, models = use_orchestrator(
        vector_store,
        orchestrator=[
            calls(
                (
                    "save_requirements",
                    {
                        **REQUIREMENTS,
                        "problem": "spray fungicide",
                        "timeframe": "this week",
                    },
                )
            ),
            calls(
                (
                    "ask_farm_context_agent",
                    {"task": "NDVI trend over 14 days"},
                ),
                (
                    "ask_weather_agent",
                    {"task": "Rain last week and next 48 hours"},
                ),
                (
                    "ask_knowledge_agent",
                    {
                        "question": (
                            "When should paddy be sprayed?"
                        )
                    },
                ),
            ),
            calls(
                (
                    "ask_advisory_agent",
                    {
                        "decision": (
                            "Should the farmer spray fungicide this week?"
                        )
                    },
                )
            ),
        ],
        farm_context=FIELD_STATE["farm_context"],
        weather=FIELD_STATE["weather"],
        knowledge=[
            calls(
                (
                    "search_knowledge",
                    {"query": "spraying paddy rain"},
                )
            ),
            calls(
                (
                    "CitedAnswer",
                    {
                        "found": True,
                        "sentences": [
                            {
                                "sentence": "Do not spray before rain.",
                                "citations": [passage],
                            }
                        ],
                    },
                )
            ),
        ],
        advisory=[
            AIMessage(
                content=(
                    f"Wait. Heavy rain is expected (weather) "
                    f"and spray washes off [{passage}]."
                )
            )
        ],
    )

    body = chat(
        client,
        "Should I spray my Minneriya field this week?",
    )

    assert body["tools_called"][-1] == "ask_advisory_agent"

    assert body["answer"] == (
        f"Wait. Heavy rain is expected (weather) "
        f"and spray washes off [{passage}]."
    )

    assert models["orchestrator"].calls == 3

    sent = models["advisory"].received[0][-1].text

    assert (
        "Decision to make: Should the farmer spray fungicide this week?"
        in sent
    )

    assert (
        "farm_context:\nNDVI fell 15.2% in 14 days.\nData: {"
        in sent
    )

    assert '"ndvi_change_percentage": -15.2' in sent

    assert (
        "weather:\n46 mm of rain expected in 48 hours.\nData: {"
        in sent
    )

    assert '"heavy_rain_expected": true' in sent

    assert (
        f"knowledge:\nDo not spray before rain. [{passage}]"
        in sent
    )


# Language Layer API integration tests


def test_chat_api_translates_singlish_message(
    client,
    vector_store,
):
    """The API should translate Singlish input and return a translated answer."""

    language_service, language_model = make_language_service(
        LanguageAnalysis(
            language="singlish",
            english_text="My paddy field has too much water.",
        )
    )

    _, models = use_orchestrator(
        vector_store,
        language_service=language_service,
        orchestrator=[
            AIMessage(
                content="Your field needs attention."
            )
        ],
    )

    body = chat(
        client,
        "Mage kumburata wathura wadiyi",
    )

    assert body["language"] == "singlish"
    assert body["message"] == "Mage kumburata wathura wadiyi"
    assert body["answer"] == "Translated answer"

    received = models["orchestrator"].received[0]

    assert (
        received[-1].text
        == "My paddy field has too much water."
    )

    assert language_model.translation_calls == 1


def test_chat_api_switches_from_singlish_to_english(
    client,
    vector_store,
):
    """The API should switch output language when the farmer changes language."""

    language_service, language_model = make_language_service(
        LanguageAnalysis(
            language="singlish",
            english_text="My paddy field has too much water.",
        ),
        LanguageAnalysis(
            language="en",
            english_text="How much fertilizer should I apply?",
            is_uncertain=False,
        ),
    )

    use_orchestrator(
        vector_store,
        language_service=language_service,
        orchestrator=[
            AIMessage(
                content="Your field needs attention."
            ),
            AIMessage(
                content=(
                    "Apply fertilizer according to the field condition."
                )
            ),
        ],
    )

    first = chat(
        client,
        "Mage kumburata wathura wadiyi",
    )

    second = chat(
        client,
        "How much fertilizer should I apply?",
        thread_id=first["thread_id"],
    )

    assert first["language"] == "singlish"
    assert first["answer"] == "Translated answer"

    assert second["language"] == "en"

    assert second["answer"] == (
        "Apply fertilizer according to the field condition."
    )

    assert language_model.translation_calls == 1


def test_chat_api_retains_language_for_uncertain_follow_up(
    client,
    vector_store,
):
    """An uncertain follow-up should use the previous response language."""

    language_service, language_model = make_language_service(
        LanguageAnalysis(
            language="singlish",
            english_text="My paddy field has too much water.",
        ),
        LanguageAnalysis(
            language="en",
            english_text="1",
            is_uncertain=True,
        ),
    )

    use_orchestrator(
        vector_store,
        language_service=language_service,
        orchestrator=[
            AIMessage(
                content="Your field needs attention."
            ),
            AIMessage(
                content="Please clarify what you mean by 1."
            ),
        ],
    )

    first = chat(
        client,
        "Mage kumburata wathura wadiyi",
    )

    second = chat(
        client,
        "1",
        thread_id=first["thread_id"],
    )

    assert first["language"] == "singlish"
    assert first["answer"] == "Translated answer"

    assert second["language"] == "en"
    assert second["answer"] == "Translated answer 1"

    assert language_model.translation_calls == 2
