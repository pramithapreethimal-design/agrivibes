
import asyncio

from langchain_core.messages import AIMessage

from agrivibe.service.language import LanguageAnalysis, LanguageService
from langchain_core.messages import AIMessage, HumanMessage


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
    
    from langchain_core.messages import HumanMessage

from agrivibe.service.chatting import ChatService


class FakeOrchestrator:
    """Returns a predefined answer and records the message it receives."""

    def __init__(self):
        self.received = None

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

    # Orchestrator should receive the English translation.
    assert (
        orchestrator.received["messages"][0]["content"]
        == "My paddy field has too much water."
    )

    # API response should preserve the farmer's original message.
    assert response.message == original_message

    # Final answer should be translated into the original language.
    assert response.answer == "Translated answer"

    # Language model should be called once for answer translation.
    assert len(language_model.received) == 1
    
    from langchain_core.messages import HumanMessage

from agrivibe.service.chatting import ChatService


class FakeOrchestrator:
    """Returns a predefined answer and records the message it receives."""

    def __init__(self):
        self.received = None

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

    # Orchestrator should receive the English translation.
    assert (
        orchestrator.received["messages"][0]["content"]
        == "My paddy field has too much water."
    )

    # API response should preserve the farmer's original message.
    assert response.message == original_message

    # Final answer should be translated into the original language.
    assert response.answer == "Translated answer"

    # Language model should be called once for answer translation.
    assert len(language_model.received) == 1
