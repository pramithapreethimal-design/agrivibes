
import asyncio
from types import SimpleNamespace

from langchain_core.messages import AIMessage, HumanMessage

from agrivibe.service.language import (
    LanguageAnalysis,
    LanguageService,
    find_missing_values,
    load_farm_glossary,
)
from agrivibe.service.chatting import ChatService


class FakeAnalyzer:
    """Returns a predefined language analysis."""

    def __init__(self, result):
        self.result = result
        self.received = []

    async def ainvoke(self, messages):
        self.received.append(messages)
        return self.result


class FakeLanguageModel:
    """Fake LLM for testing language analysis and answer translation."""

    def __init__(self, analysis):
        self.analysis = analysis
        self.analyzer = FakeAnalyzer(analysis)
        self.received = []

    def with_structured_output(self, schema):
        assert schema is LanguageAnalysis
        return self.analyzer

    async def ainvoke(self, messages):
        self.received.append(messages)
        return AIMessage(content="Translated answer")


def test_detects_sinhala_unicode():
    expected = LanguageAnalysis(
        language="si",
        english_text="My paddy field has too much water.",
    )
    model = FakeLanguageModel(expected)
    service = LanguageService(model)

    result = asyncio.run(
        service.prepare_input("මගේ කුඹුරට වතුර වැඩියි")
    )

    assert result.language == "si"
    assert result.english_text == "My paddy field has too much water."


def test_detects_english():
    expected = LanguageAnalysis(
        language="en",
        english_text="My paddy field has too much water.",
    )
    model = FakeLanguageModel(expected)
    service = LanguageService(model)

    result = asyncio.run(
        service.prepare_input("My paddy field has too much water.")
    )

    assert result.language == "en"
    assert result.english_text == "My paddy field has too much water."


def test_detects_singlish():
    expected = LanguageAnalysis(
        language="singlish",
        english_text="My paddy field has too much water.",
    )
    model = FakeLanguageModel(expected)
    service = LanguageService(model)

    result = asyncio.run(
        service.prepare_input("Mage kumburata wathura wadiyi")
    )

    assert result.language == "singlish"
    assert result.english_text == "My paddy field has too much water."


def test_translates_answer_into_sinhala():
    model = FakeLanguageModel(None)
    service = LanguageService(model)

    result = asyncio.run(
        service.translate_answer("Your field needs attention.", "si")
    )

    assert result == "Translated answer"
    assert len(model.received) == 1


def test_translates_answer_into_singlish():
    model = FakeLanguageModel(None)
    service = LanguageService(model)

    result = asyncio.run(
        service.translate_answer("Your field needs attention.", "singlish")
    )

    assert result == "Translated answer"
    assert len(model.received) == 1


def test_does_not_translate_english_answer():
    model = FakeLanguageModel(None)
    service = LanguageService(model)

    answer = "Your field needs attention."

    result = asyncio.run(
        service.translate_answer(answer, "en")
    )

    assert result == answer
    assert len(model.received) == 0


class FakeOrchestrator:
    """Returns a predefined answer and records the message it receives."""

    def __init__(self, saved_language=None):
        self.received = None
        self.saved_language = saved_language

    async def aget_state(self, config):
        values = {}

        if self.saved_language is not None:
            values["language"] = self.saved_language

        return SimpleNamespace(values=values)

    async def ainvoke(self, input, config, context):
        self.received = input

        return {
            "messages": [
                HumanMessage(content=input["messages"][0]["content"]),
                AIMessage(content="Your field needs attention."),
            ],
            "requirements": None,
            "findings": {},
        }


def test_chat_service_integrates_language_layer():
    original_message = "Mage kumburata wathura wadiyi"

    expected = LanguageAnalysis(
        language="singlish",
        english_text="My paddy field has too much water.",
    )

    language_model = FakeLanguageModel(expected)
    language_service = LanguageService(language_model)
    orchestrator = FakeOrchestrator()

    chat_service = ChatService(
        orchestrator,
        language_service=language_service,
    )

    response = asyncio.run(
        chat_service.chat(
            message=original_message,
            user_id="farmer-001",
        )
    )

    assert (
        orchestrator.received["messages"][0]["content"]
        == "My paddy field has too much water."
    )

    assert orchestrator.received["language"] == "singlish"
    assert response.message == original_message
    assert response.answer == "Translated answer"
    assert response.language == "singlish"
    assert len(language_model.received) == 1


def test_switches_from_singlish_to_english():
    """A clear English message should switch the conversation to English."""

    expected = LanguageAnalysis(
        language="en",
        english_text="How much fertilizer should I apply?",
        is_uncertain=False,
    )

    language_model = FakeLanguageModel(expected)
    language_service = LanguageService(language_model)

    orchestrator = FakeOrchestrator(saved_language="singlish")

    chat_service = ChatService(
        orchestrator,
        language_service=language_service,
    )

    response = asyncio.run(
        chat_service.chat(
            message="How much fertilizer should I apply?",
            user_id="farmer-001",
        )
    )

    assert orchestrator.received["language"] == "en"
    assert (
        orchestrator.received["messages"][0]["content"]
        == "How much fertilizer should I apply?"
    )
    assert response.language == "en"
    assert response.answer == "Your field needs attention."

    # English answers should not be translated.
    assert len(language_model.received) == 0


def test_switches_from_sinhala_to_singlish():
    """A clear Singlish message should replace the saved Sinhala language."""

    expected = LanguageAnalysis(
        language="singlish",
        english_text="When should I apply fertilizer?",
        is_uncertain=False,
    )

    language_model = FakeLanguageModel(expected)
    language_service = LanguageService(language_model)

    orchestrator = FakeOrchestrator(saved_language="si")

    chat_service = ChatService(
        orchestrator,
        language_service=language_service,
    )

    response = asyncio.run(
        chat_service.chat(
            message="Pohora danna one kawadada?",
            user_id="farmer-001",
        )
    )

    assert orchestrator.received["language"] == "singlish"
    assert response.language == "singlish"
    assert response.answer == "Translated answer"
    assert len(language_model.received) == 1


def test_uncertain_message_retains_previous_language():
    """An unclear message should retain the previous conversation language."""

    expected = LanguageAnalysis(
        language="en",
        english_text="1",
        is_uncertain=True,
    )

    language_model = FakeLanguageModel(expected)
    language_service = LanguageService(language_model)

    orchestrator = FakeOrchestrator(saved_language="singlish")

    chat_service = ChatService(
        orchestrator,
        language_service=language_service,
    )

    response = asyncio.run(
        chat_service.chat(
            message="1",
            user_id="farmer-001",
        )
    )

    # The orchestrator should retain the previous language.
    assert orchestrator.received["language"] == "singlish"

    # The original unclear message should be preserved.
    assert orchestrator.received["messages"][0]["content"] == "1"

    # Current detected language remains English/uncertain.
    assert response.language == "en"

    # The answer should use the saved Singlish language.
    assert response.answer == "Translated answer"
    assert len(language_model.received) == 1


def test_uncertain_message_without_history_defaults_to_english():
    """An unclear first message should use English as the default."""

    expected = LanguageAnalysis(
        language="en",
        english_text="1",
        is_uncertain=True,
    )

    language_model = FakeLanguageModel(expected)
    language_service = LanguageService(language_model)

    orchestrator = FakeOrchestrator()

    chat_service = ChatService(
        orchestrator,
        language_service=language_service,
    )

    response = asyncio.run(
        chat_service.chat(
            message="1",
            user_id="farmer-001",
        )
    )

    assert orchestrator.received["language"] == "en"
    assert response.language == "en"
    assert response.answer == "Your field needs attention."

    # No translation is needed for the English default.
    assert len(language_model.received) == 0


def test_detects_changed_number():
    original = "Apply 20 mm of water."
    translated = "10 mm wathura yodanna."

    missing = find_missing_values(original, translated)

    assert "20" in missing


def test_detects_missing_field_id():
    original = "Check field SL-PADDY-MINNERIYA."
    translated = "Field eka check karanna."

    missing = find_missing_values(original, translated)

    assert "SL-PADDY-MINNERIYA" in missing


def test_preserves_decimal_values():
    original = "Apply 2.5 kg of fertilizer."
    translated = "2.5 kg fertilizer yodanna."

    missing = find_missing_values(original, translated)

    assert missing == []


def test_preserves_percentage_values():
    original = "The moisture level is 15%."
    translated = "Moisture level eka 15%."

    missing = find_missing_values(original, translated)

    assert missing == []


def test_detects_missing_duplicate_numbers():
    original = "Apply 20 mm today and 20 mm tomorrow."
    translated = "Ada 20 mm wathura yodanna."

    missing = find_missing_values(original, translated)

    assert missing == ["20"]

def test_loads_editable_farm_glossary():
    glossary = load_farm_glossary()

    assert len(glossary) == 10

    for term in glossary:
        assert term["english"]
        assert term["sinhala"]
        assert term["singlish"]