
from unittest.mock import patch

import pytest

from fastapi import HTTPException

from api import (
    assistant_endpoint,
    AssistantRequest,
    assistant_slots
)


def test_assistant_accepts_available_slot():

    with patch("api.ask_assistant") as assistant:

        assistant.return_value = {
            "answer": "Test response",
            "tools_used": [],
            "model": "qwen2.5:7b"
        }

        result = assistant_endpoint(
            AssistantRequest(
                question="Summarize incidents"
            )
        )

        assert result["answer"] == "Test response"

        assistant.assert_called_once()


def test_assistant_rejects_concurrent_request():

    assert assistant_slots.acquire(
        blocking=False
    )

    try:

        with patch("api.ask_assistant") as assistant:

            with pytest.raises(
                HTTPException
            ) as error:

                assistant_endpoint(
                    AssistantRequest(
                        question="Summarize incidents"
                    )
                )

            assert error.value.status_code == 429

            assert error.value.headers[
                "Retry-After"
            ] == "10"

            assistant.assert_not_called()

    finally:

        assistant_slots.release()


def test_slot_released_after_success():

    with patch("api.ask_assistant") as assistant:

        assistant.return_value = {
            "answer": "Success",
            "tools_used": [],
            "model": "qwen2.5:7b"
        }

        assistant_endpoint(
            AssistantRequest(question="Test")
        )

    assert assistant_slots.acquire(
        blocking=False
    )

    assistant_slots.release()


def test_slot_released_after_failure():

    with patch(
        "api.ask_assistant",
        side_effect=RuntimeError("Model unavailable")
    ):

        with pytest.raises(
            HTTPException
        ) as error:

            assistant_endpoint(
                AssistantRequest(question="Test")
            )

        assert error.value.status_code == 503

    assert assistant_slots.acquire(
        blocking=False
    )

    assistant_slots.release()
