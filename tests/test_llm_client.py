
import pytest
import requests

from agent.llm_client import generate_response


class MockResponse:

    def __init__(self, response_data):
        self.response_data = response_data

    def raise_for_status(self):
        pass

    def json(self):
        return self.response_data


def test_generate_response_success(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse({
            "response": '{"supplier": "ABC Technologies"}'
        })

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post
    )

    result = generate_response("Extract invoice details")

    assert result == '{"supplier": "ABC Technologies"}'


def test_generate_response_http_error(monkeypatch):
    def mock_post(*args, **kwargs):
        raise requests.HTTPError("Server error")

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post
    )

    with pytest.raises(
        RuntimeError,
        match="Unable to communicate with Ollama"
    ):
        generate_response("Extract invoice details")


def test_generate_response_invalid_json(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse("invalid response")

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid response received from Ollama"
    ):
        generate_response("Extract invoice details")


def test_generate_response_missing_response_field(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse({"unexpected": "data"})

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid response received from Ollama"
    ):
        generate_response("Extract invoice details")


@pytest.mark.parametrize(
    "prompt",
    [
        None,
        "",
        "   ",
        123,
        [],
        {},
    ],
)
def test_generate_response_rejects_invalid_prompt(prompt):
    with pytest.raises(ValueError):
        generate_response(prompt)


@pytest.mark.parametrize(
    "response_data",
    [
        {},
        {"response": None},
        {"response": ""},
        {"response": "   "},
        {"response": 123},
        {"response": []},
        {"response": {}},
        {"response": True},
    ],
)
def test_generate_response_rejects_invalid_response_field(
    monkeypatch,
    response_data,
):
    def mock_post(*args, **kwargs):
        return MockResponse(response_data)

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid response received from Ollama"
    ):
        generate_response("Extract invoice details")


@pytest.mark.parametrize(
    "response_data",
    [
        None,
        [],
        "invalid response",
        123,
        True,
    ],
)
def test_generate_response_rejects_non_dictionary_response(
    monkeypatch,
    response_data,
):
    def mock_post(*args, **kwargs):
        return MockResponse(response_data)

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid response received from Ollama"
    ):
        generate_response("Extract invoice details")


def test_generate_response_connection_error(monkeypatch):
    def mock_post(*args, **kwargs):
        raise requests.ConnectionError("Connection refused")

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post
    )

    with pytest.raises(
        RuntimeError,
        match="Unable to communicate with Ollama"
    ):
        generate_response("Extract invoice details")


def test_generate_response_timeout(monkeypatch):
    def mock_post(*args, **kwargs):
        raise requests.Timeout("Request timed out")

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post
    )

    with pytest.raises(
        RuntimeError,
        match="Unable to communicate with Ollama"
    ):
        generate_response("Extract invoice details")


def test_generate_response_invalid_http_json(monkeypatch):
    class InvalidJSONResponse:

        def raise_for_status(self):
            pass

        def json(self):
            raise ValueError("Invalid JSON")

    def mock_post(*args, **kwargs):
        return InvalidJSONResponse()

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post
    )

    with pytest.raises(
        RuntimeError,
        match="Invalid response received from Ollama"
    ):
        generate_response("Extract invoice details")



def test_generate_response_uses_correct_request_configuration(
    monkeypatch,
):
    import agent.llm_client as llm_client

    captured = {}

    # Explicitly configure the default URL and model
    monkeypatch.setattr(
        llm_client,
        "OLLAMA_URL",
        "http://localhost:11434/api/generate",
    )
    monkeypatch.setattr(
        llm_client,
        "MODEL_NAME",
        "qwen2.5:1.5b",
    )

    def mock_post(url, json, timeout):
        captured["url"] = url
        captured["payload"] = json
        captured["timeout"] = timeout

        return MockResponse({
            "response": '{"status": "success"}'
        })

    monkeypatch.setattr(
        "agent.llm_client.requests.post",
        mock_post,
    )

    result = generate_response("Extract invoice details")

    assert result == '{"status": "success"}'

    assert captured["url"] == (
        "http://localhost:11434/api/generate"
    )

    assert captured["payload"] == {
        "model": "qwen2.5:1.5b",
        "prompt": "Extract invoice details",
        "stream": False,
        "format": "json",
    }

    assert captured["timeout"] == 120
