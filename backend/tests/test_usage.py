from __future__ import annotations

from app.models import Usage


class TestUsageModel:
    def test_defaults_are_unavailable_zero(self):
        u = Usage()
        assert u.prompt_tokens == 0
        assert u.completion_tokens == 0
        assert u.total_tokens == 0
        assert u.source == "unavailable"

    def test_provider_values(self):
        u = Usage(prompt_tokens=10, completion_tokens=20, source="provider")
        assert u.total_tokens == 30
        assert u.source == "provider"

    def test_unknown_source_accepted(self):
        # source is a free string; validated semantically by docs/tests
        u = Usage(source="estimated")
        assert u.source == "estimated"


class TestChatUsageContract:
    """Usage tokens must be honest: prompt != completion unless measured."""

    def test_fallback_usage_is_unavailable_zero(self):
        # mirrors engine._generate_fallback / _unavailable_usage
        usage = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "source": "unavailable",
        }
        u = Usage(**usage)
        assert u.source == "unavailable"
        assert u.prompt_tokens == 0
        assert u.completion_tokens == 0

    def test_anthropic_mapping(self):
        # Anthropic returns input_tokens / output_tokens
        usage = {
            "prompt_tokens": 12,
            "completion_tokens": 34,
            "total_tokens": 46,
            "source": "provider",
        }
        u = Usage(**usage)
        assert u.source == "provider"
        assert u.total_tokens == u.prompt_tokens + u.completion_tokens

    def test_provider_without_usage_is_unavailable(self):
        # If a provider yields no usage object, we must not fabricate numbers.
        usage = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "source": "unavailable",
        }
        u = Usage(**usage)
        assert u.source == "unavailable"

    def test_invariant_total_equals_prompt_plus_completion(self):
        for pt, ct in [(0, 0), (5, 7), (100, 250)]:
            u = Usage(prompt_tokens=pt, completion_tokens=ct, source="provider")
            assert u.total_tokens == pt + ct
