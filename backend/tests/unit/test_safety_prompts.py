"""Unit tests for safety prompt normalization."""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.safety.prompts import _normalize_llm_output


class TestSafetyPrompts:

    def test_normalize_llm_output_string(self):
        assert _normalize_llm_output("hello world") == "hello world"

    def test_normalize_llm_output_list_of_strings(self):
        assert _normalize_llm_output(["hello", "world"]) == "hello world"

    def test_normalize_llm_output_list_of_dicts_with_content(self):
        assert _normalize_llm_output([
            {"content": "hello"},
            {"content": "world"}
        ]) == "hello world"

    def test_normalize_llm_output_list_of_mixed_items(self):
        assert _normalize_llm_output([
            "hello",
            {"content": "world"},
            {"extra": "ignored"}
        ]) == "hello world {'extra': 'ignored'}"

    def test_normalize_llm_output_dict_with_content(self):
        assert _normalize_llm_output({"content": "hello world"}) == "hello world"

    def test_normalize_llm_output_none(self):
        assert _normalize_llm_output(None) == ""
