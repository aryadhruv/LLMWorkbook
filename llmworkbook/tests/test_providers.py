# pylint: skip-file
from unittest.mock import AsyncMock, Mock, patch

import pytest
from anthropic.types import Message, TextBlock

from ..providers import (
    call_llm_anthropic,
    call_llm_gpt4all,
    call_llm_ollama,
    call_llm_openai,
)


class MockConfig:
    """Mock class to simulate the configuration object."""

    def __init__(self, api_key=None, system_prompt=None, options=None):
        self.api_key = api_key or "test-api-key"
        self.system_prompt = system_prompt
        self.options = options or {"model": "gpt-4o-mini", "temperature": 0.7}


@pytest.mark.asyncio
async def test_call_llm_openai():
    """Test OpenAI LLM call with mocked OpenAI response."""
    config = MockConfig()
    prompt = "Hello, world!"

    mock_content = AsyncMock()
    mock_content.text = "Mocked response text"

    mock_output = AsyncMock()
    mock_output.content = [mock_content]

    mock_response = AsyncMock()
    mock_response.output = [mock_output]

    with patch(
        "openai.resources.responses.Responses.create",
        return_value=mock_response,
    ) as mock_create:
        response = await call_llm_openai(config, prompt)
        # Assertions
        assert response == "Mocked response text"

    mock_create


@pytest.mark.asyncio
async def test_call_llm_openai_api_failure():
    """Test OpenAI LLM call when API returns an error (missing choices)."""
    config = MockConfig()
    prompt = "Hello, world!"
    mock_response = AsyncMock()
    mock_response.output = []

    with patch(
        "openai.resources.responses.Responses.create",
        return_value=mock_response,
    ) as mock_create:
        response = await call_llm_openai(config, prompt)

        assert response == str(mock_response)
        mock_create.assert_called_once()


@pytest.mark.asyncio
async def test_call_llm_ollama():
    """Test Ollama LLM call with mocked aiohttp response."""
    config = MockConfig()
    prompt = "Tell me a joke."

    mock_response_json = {"response": "Mocked Ollama Response"}

    with patch("aiohttp.ClientSession.post") as mock_post:
        mock_session = AsyncMock()
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = mock_response_json
        mock_session.__aenter__.return_value = mock_response
        mock_post.return_value = mock_session

        response = await call_llm_ollama(config, prompt)

    assert response == "Mocked Ollama Response"
    mock_post.assert_called_once()


@pytest.mark.asyncio
async def test_call_llm_ollama_api_failure():
    """Test Ollama LLM call when API returns an error."""
    config = MockConfig()
    prompt = "Tell me a joke."

    with patch("aiohttp.ClientSession.post") as mock_post:
        mock_session = AsyncMock()
        mock_response = AsyncMock()
        mock_response.status = 500
        mock_response.text.return_value = "Internal Server Error"
        mock_session.__aenter__.return_value = mock_response
        mock_post.return_value = mock_session

        response = await call_llm_ollama(config, prompt)

    assert response == "Error: 500, Internal Server Error"
    mock_post.assert_called_once()


@pytest.mark.asyncio
async def test_call_llm_gpt4all():
    """Test GPT4ALL LLM call with mocked aiohttp response."""
    config = MockConfig()
    prompt = "Summarize this text."

    mock_response_json = {
        "choices": [{"message": {"content": "Mocked GPT4ALL Response"}}]
    }

    with patch("aiohttp.ClientSession.post") as mock_post:
        mock_session = AsyncMock()
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = mock_response_json
        mock_session.__aenter__.return_value = mock_response
        mock_post.return_value = mock_session

        response = await call_llm_gpt4all(config, prompt)

    assert response == "Mocked GPT4ALL Response"
    mock_post.assert_called_once()


@pytest.mark.asyncio
async def test_call_llm_gpt4all_api_failure():
    """Test GPT4ALL LLM call when API returns an error."""
    config = MockConfig()
    prompt = "Summarize this text."

    with patch("aiohttp.ClientSession.post") as mock_post:
        mock_session = AsyncMock()
        mock_response = AsyncMock()
        mock_response.status = 400
        mock_response.text.return_value = "Bad Request"
        mock_session.__aenter__.return_value = mock_response
        mock_post.return_value = mock_session

        response = await call_llm_gpt4all(config, prompt)

    assert response == "Error: 400, Bad Request"
    mock_post.assert_called_once()


def _claude_message(*texts):
    """A real SDK Message (content blocks are objects, not dicts)."""
    return Message(
        id="msg_1",
        type="message",
        role="assistant",
        model="claude-test",
        content=[TextBlock(type="text", text=t) for t in texts],
        stop_reason="end_turn",
        stop_sequence=None,
        usage={"input_tokens": 1, "output_tokens": 1},
    )


@pytest.mark.asyncio
async def test_call_llm_anthropic():
    """Test Anthropic LLM call with a real SDK response object."""
    config = MockConfig(
        api_key="test-anthropic-key",
        system_prompt="Be helpful.",
        options={"model": "claude-3-haiku-20240307", "max_tokens": 256},
    )

    with patch(
        "anthropic.resources.messages.Messages.create",
        return_value=_claude_message("Mocked Claude response"),
    ) as mock_create:
        response = await call_llm_anthropic(config, "Explain photosynthesis.")

    assert response == "Mocked Claude response"
    kwargs = mock_create.call_args.kwargs
    assert kwargs["system"] == "Be helpful."
    assert kwargs["max_tokens"] == 256
    assert kwargs["messages"] == [
        {"role": "user", "content": "Explain photosynthesis."}
    ]


@pytest.mark.asyncio
async def test_call_llm_anthropic_joins_text_blocks():
    config = MockConfig(options={"model": "claude-test"})
    with patch(
        "anthropic.resources.messages.Messages.create",
        return_value=_claude_message("Hello, ", "world"),
    ):
        assert await call_llm_anthropic(config, "hi") == "Hello, world"


@pytest.mark.asyncio
async def test_call_llm_anthropic_omits_empty_system_and_maps_alias():
    """No system prompt -> no `system` param (null is rejected by the API)."""
    config = MockConfig(options={"model": "claude-test", "max_completion_tokens": 77})
    with patch(
        "anthropic.resources.messages.Messages.create",
        return_value=_claude_message("ok"),
    ) as mock_create:
        await call_llm_anthropic(config, "hi")

    kwargs = mock_create.call_args.kwargs
    assert "system" not in kwargs
    assert kwargs["max_tokens"] == 77


def _openai_response(text="ok"):
    content = Mock(text=text)
    return Mock(output=[Mock(content=[content])])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "key", ["max_tokens", "max_completion_tokens", "max_output_tokens"]
)
async def test_call_llm_openai_maps_token_limit(key):
    """Responses API only accepts max_output_tokens; other names raised TypeError."""
    config = MockConfig(options={"model": "gpt-4o-mini", key: 128})
    with patch(
        "openai.resources.responses.Responses.create",
        return_value=_openai_response(),
    ) as mock_create:
        assert await call_llm_openai(config, "hi") == "ok"

    kwargs = mock_create.call_args.kwargs
    assert kwargs["max_output_tokens"] == 128
    assert "max_tokens" not in kwargs
    assert "max_completion_tokens" not in kwargs


@pytest.mark.asyncio
async def test_call_llm_openai_no_hidden_instructions():
    """Without a system prompt, no instructions are injected."""
    config = MockConfig(system_prompt=None)
    with patch(
        "openai.resources.responses.Responses.create",
        return_value=_openai_response(),
    ) as mock_create:
        await call_llm_openai(config, "hi")

    assert "instructions" not in mock_create.call_args.kwargs


@pytest.mark.asyncio
async def test_call_llm_openai_passes_system_prompt():
    config = MockConfig(system_prompt="Be terse.")
    with patch(
        "openai.resources.responses.Responses.create",
        return_value=_openai_response(),
    ) as mock_create:
        await call_llm_openai(config, "hi")

    assert mock_create.call_args.kwargs["instructions"] == "Be terse."
