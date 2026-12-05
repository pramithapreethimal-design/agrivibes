import asyncio

from agrivibe.config import Settings
from agrivibe.core.llm import create_chat_model
from agrivibe.service.language import LanguageService


async def main():
    settings = Settings()
    model = create_chat_model(settings)
    language_service = LanguageService(model)

    messages = [
        "මගේ කුඹුරට වතුර වැඩියි",
        "My paddy field has too much water",
        "Mage kumburata wathura wadiyi",
    ]

    for message in messages:
        print("\nOriginal:", message)

        result = await language_service.prepare_input(message)

        print("Detected language:", result.language)
        print("English translation:", result.english_text)

    answer = (
        "Your paddy field has excess water. "
        "Check the drainage channels and remove standing water carefully."
    )

    print("\nOriginal answer:", answer)

    sinhala_answer = await language_service.translate_answer(answer, "si")
    singlish_answer = await language_service.translate_answer(answer, "singlish")

    print("\nSinhala answer:", sinhala_answer)
    print("\nSinglish answer:", singlish_answer)


if __name__ == "__main__":
    asyncio.run(main())