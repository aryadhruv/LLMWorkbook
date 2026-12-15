# pylint: skip-file
import pytest

from llmworkbook import LLMConfig
from llmworkbook.config import resolve_max_tokens


def test_llm_config_initialization():
    # Arrange
    config = LLMConfig(
        provider="openai",
        system_prompt="You are a helpful assistant.",
        options={
            "model": "gpt-3.5-turbo",
            "temperature": 0.7,
            "max_tokens": 1000,
        },
    )

    # Assert
    assert config.provider == "openai"
    assert config.options["model"] == "gpt-3.5-turbo"
    assert config.system_prompt == "You are a helpful assistant."
    assert config.options["temperature"] == 0.7
    assert config.options["max_tokens"] == 1000


def test_llm_config_to_dict():
    # Arrange
    config = LLMConfig(
        provider="openai",
        system_prompt="You are a helpful assistant.",
        options={
            "model": "gpt-3.5-turbo",
            "temperature": 0.7,
            "max_tokens": 1000,
        },
    )
    results = config.to_dict()

    # Assert
    assert results["provider"] == "openai"
    assert results["system_prompt"] == "You are a helpful assistant."
    assert results["options"] == {
        "model": "gpt-3.5-turbo",
        "temperature": 0.7,
        "max_tokens": 1000,
    }


@pytest.mark.parametrize(
    "options, expected",
    [
        ({}, None),
        ({"max_tokens": 10}, 10),
        ({"max_completion_tokens": 20}, 20),
        ({"max_output_tokens": 30}, 30),
        ({"max_tokens": None, "max_output_tokens": 30}, 30),
    ],
)
def test_resolve_max_tokens(options, expected):
    assert resolve_max_tokens(options) == expected
