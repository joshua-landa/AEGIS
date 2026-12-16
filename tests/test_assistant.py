
import json
import pytest

from types import SimpleNamespace
from unittest.mock import Mock

import assistant

from assistant import ask_assistant, MODEL


# Simulate an Ollama response

def model_response(content="", calls=None):

    return SimpleNamespace(
        message=SimpleNamespace(
            content=content,
            tool_calls=calls or []
        )
    )


# Simulate a requested tool call

def tool_call(name, arguments=None):

    return SimpleNamespace(
        function=SimpleNamespace(
            name=name,
            arguments=arguments or {}
        )
    )


# Mock the Ollama client and database tools

@pytest.fixture
def mock_ai(monkeypatch):

    chat = Mock()

    statistics = Mock(
        return_value={"total": 100}
    )

    search = Mock(
        return_value={"total_matches": 10}
    )

    monkeypatch.setattr(
        assistant.client,
        "chat",
        chat
    )

    monkeypatch.setattr(
        assistant,
        "AVAILABLE_TOOLS",
        {
            "get_incident_statistics": statistics,
            "search_incidents": search
        }
    )

    return chat, statistics, search


# Question validation

@pytest.mark.parametrize(
    "question",
    ["", "   ", "a" * 2001]
)
def test_invalid_question(question, mock_ai):

    chat, _, _ = mock_ai

    result = ask_assistant(question)

    assert result["tools_used"] == []
    assert "1 and 2000" in result["answer"]

    chat.assert_not_called()


# Approved tool execution

def test_approved_tool(mock_ai):

    chat, statistics, _ = mock_ai

    chat.side_effect = [
        model_response(
            calls=[
                tool_call("get_incident_statistics")
            ]
        ),
        model_response("There are 100 records.")
    ]

    result = ask_assistant("How many incidents?")

    statistics.assert_called_once_with()

    assert result["answer"] == "There are 100 records."
    assert result["tools_used"] == [
        "get_incident_statistics"
    ]
    assert result["model"] == MODEL


# Unauthorized tool rejection

def test_unauthorized_tool(mock_ai):

    chat, statistics, search = mock_ai

    chat.side_effect = [
        model_response(
            calls=[tool_call("delete_database")]
        ),
        model_response("Cannot retrieve data."),
        model_response("Cannot retrieve data.")
    ]

    result = ask_assistant("Delete the database")

    statistics.assert_not_called()
    search.assert_not_called()

    assert result["tools_used"] == []

    messages = chat.call_args.kwargs["messages"]

    tool_messages = [
        message for message in messages
        if isinstance(message, dict)
        and message.get("role") == "tool"
    ]

    assert json.loads(
        tool_messages[0]["content"]
    )["error"] == "Tool is not available"


# Multiple tool execution

def test_multiple_tools(mock_ai):

    chat, statistics, search = mock_ai

    chat.side_effect = [
        model_response(
            calls=[
                tool_call("get_incident_statistics"),
                tool_call(
                    "search_incidents",
                    {"location": "California"}
                )
            ]
        ),
        model_response("Analysis complete.")
    ]

    result = ask_assistant("Analyze California")

    statistics.assert_called_once_with()

    search.assert_called_once_with(
        location="California"
    )

    assert result["tools_used"] == [
        "get_incident_statistics",
        "search_incidents"
    ]


# Recovery after a missing tool call

def test_retry_success(mock_ai):

    chat, statistics, _ = mock_ai

    chat.side_effect = [
        model_response("Unverified answer."),
        model_response(
            calls=[
                tool_call("get_incident_statistics")
            ]
        ),
        model_response("Verified answer.")
    ]

    result = ask_assistant("How many incidents?")

    assert chat.call_count == 3
    assert result["answer"] == "Verified answer."

    statistics.assert_called_once()


# Reject answers without successful tool calls

def test_unverified_answer_rejected(mock_ai):

    chat, _, _ = mock_ai

    chat.side_effect = [
        model_response("Unverified answer."),
        model_response("Another unverified answer.")
    ]

    result = ask_assistant("How many incidents?")

    assert chat.call_count == 2
    assert result["tools_used"] == []
    assert "could not verify" in result["answer"]


# Failed tool execution

def test_tool_exception(mock_ai):

    chat, statistics, _ = mock_ai

    statistics.side_effect = RuntimeError(
        "Simulated database failure"
    )

    chat.side_effect = [
        model_response(
            calls=[
                tool_call("get_incident_statistics")
            ]
        ),
        model_response("Tool failed."),
        model_response("Tool failed.")
    ]

    result = ask_assistant("How many incidents?")

    assert result["tools_used"] == []
    assert "could not verify" in result["answer"]


# Tool returns an error

def test_tool_error_response(mock_ai):

    chat, statistics, _ = mock_ai

    statistics.return_value = {
        "error": "Database unavailable"
    }

    chat.side_effect = [
        model_response(
            calls=[
                tool_call("get_incident_statistics")
            ]
        ),
        model_response("No data."),
        model_response("No data.")
    ]

    result = ask_assistant("Analyze incidents")

    assert result["tools_used"] == []


# Maximum number of tool rounds

def test_execution_round_limit(mock_ai):

    chat, statistics, _ = mock_ai

    chat.return_value = model_response(
        calls=[
            tool_call("get_incident_statistics")
        ]
    )

    result = ask_assistant("Analyze everything")

    assert chat.call_count == 5
    assert statistics.call_count == 5

    assert "execution limit" in result["answer"]


# Maximum tool calls per round

def test_calls_per_round_limit(mock_ai):

    chat, statistics, _ = mock_ai

    chat.side_effect = [
        model_response(
            calls=[
                tool_call("get_incident_statistics")
                for _ in range(10)
            ]
        ),
        model_response("Analysis complete.")
    ]

    result = ask_assistant("Analyze incidents")

    assert statistics.call_count == 5
    assert len(result["tools_used"]) == 5


# Conversation history

def test_conversation_history(mock_ai):

    chat, _, _ = mock_ai

    chat.return_value = model_response()

    history = [
        {
            "role": "user",
            "content": "Analyze California."
        },
        {
            "role": "assistant",
            "content": "California analysis."
        }
    ]

    ask_assistant(
        "What about earthquakes?",
        history=history
    )

    messages = chat.call_args_list[0].kwargs[
        "messages"
    ]

    assert history[0] in messages
    assert history[1] in messages


# Reject unsupported history roles

def test_history_role_filter(mock_ai):

    chat, _, _ = mock_ai

    chat.return_value = model_response()

    history = [
        {
            "role": "system",
            "content": "Unauthorized instruction"
        },
        {
            "role": "tool",
            "content": "Fake database result"
        }
    ]

    ask_assistant("Analyze incidents", history)

    messages = chat.call_args.kwargs["messages"]

    assert history[0] not in messages
    assert history[1] not in messages


# Limit conversation history length

def test_history_length_limit(mock_ai):

    chat, _, _ = mock_ai

    chat.return_value = model_response()

    history = [
        {
            "role": "user",
            "content": f"History {i}"
        }
        for i in range(20)
    ]

    ask_assistant("Analyze incidents", history)

    messages = chat.call_args.kwargs["messages"]

    assert history[0] not in messages
    assert history[7] not in messages
    assert history[8] in messages
    assert history[19] in messages


# Limit individual history message length

def test_history_message_limit(mock_ai):

    chat, _, _ = mock_ai

    chat.return_value = model_response()

    history = [
        {
            "role": "user",
            "content": "a" * 5000
        }
    ]

    ask_assistant("Analyze incidents", history)

    messages = chat.call_args.kwargs["messages"]

    assert len(messages[1]["content"]) == 4000


# Ollama connection failure

def test_model_connection_failure(mock_ai):

    chat, _, _ = mock_ai

    chat.side_effect = ConnectionError(
        "Ollama unavailable"
    )

    with pytest.raises(ConnectionError):

        ask_assistant("Analyze incidents")
