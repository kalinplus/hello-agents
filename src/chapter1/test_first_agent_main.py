"""
Test file for first_agent_main.py with mocked LLM responses.

This file tests the agent logic without actually calling the LLM API.
Run with: pytest src/chapter1/test_first_agent_main.py -v
"""

import re
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from io import StringIO
import pytest

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__)))

from src.chapter1.first_agent_main import main


class TestFirstAgentMain:
    """Test suite for first_agent_main.py"""

    # ============================================================
    # Test Case 1: Multiple Thought-Action Pairs (Truncation Test)
    # ============================================================

    def test_truncation_multiple_thought_action_pairs(self, capsys):
        """
        Test that the agent correctly truncates multiple Thought-Action pairs
        to only the first pair.

        This tests section 3.2 of the code (lines 39-48).
        """
        # Mock LLM response with multiple Thought-Action pairs
        # (模型有时会输出多对 Thought-Action，需要截断)
        llm_responses = [
            # First call: multiple pairs (should truncate to first)
            """Thought: 用户希望查询今天上海的天气，并根据天气推荐旅游景点。首先需要调用 get_weather 工具获取上海的实时天气信息。
Action: get_weather(city="上海")

Thought: 这是一个额外的 Thought，应该被截断掉
Action: get_weather(city="北京")""",
            # Second call: Finish
            """Thought: 已获取上海当前天气为晴，气温28°C。现在给出最终建议。
Action: Finish[今天上海天气晴，气温28°C，适合户外活动。]"""
        ]

        with patch('src.chapter1.first_agent_main.OpenAICompatibleClient') as MockLLM, \
             patch('src.chapter1.first_agent_main.load_dotenv'), \
             patch.dict('os.environ', {
                 'API_KEY': 'test-key',
                 'BASE_URL': 'http://test.com',
                 'MODEL_ID': 'test-model',
                 'TAVILY_API_KEY': 'test-tavily-key'
             }):

            mock_instance = MockLLM.return_value
            mock_instance.generate.side_effect = llm_responses

            with patch('src.chapter1.first_agent_main.available_tools', {
                'get_weather': lambda city: '上海当前天气:晴，气温28摄氏度',
            }):
                main()

            captured = capsys.readouterr()
            output = captured.out

            # Verify truncation message appeared
            assert '[INFO] 已截断多余的 Thought-Action 对' in output, \
                "Should detect and truncate multiple Thought-Action pairs"

            # Verify only first tool was called (not the truncated second one)
            assert '上海当前天气' in output, "Should call get_weather for Shanghai"

    # ============================================================
    # Test Case 2: Finish[...] Termination
    # ============================================================

    def test_finish_action_termination(self, capsys):
        """
        Test that the agent correctly handles Finish[...] action
        and terminates the loop.

        This tests section 3.3.2 of the code (lines 66-73).
        """
        llm_response = """Thought: 已根据天气获取推荐景点列表，现在可以向用户给出最终建议。
Action: Finish[今天上海天气晴，气温28°C，适合户外活动。推荐您前往外滩、豫园或上海迪士尼乐园游玩。]"""

        with patch('src.chapter1.first_agent_main.OpenAICompatibleClient') as MockLLM, \
             patch('src.chapter1.first_agent_main.load_dotenv'), \
             patch.dict('os.environ', {
                 'API_KEY': 'test-key',
                 'BASE_URL': 'http://test.com',
                 'MODEL_ID': 'test-model',
                 'TAVILY_API_KEY': 'test-tavily-key'
             }):

            mock_instance = MockLLM.return_value
            mock_instance.generate.return_value = llm_response

            main()

            captured = capsys.readouterr()
            output = captured.out

            # Verify finish was detected
            assert '[INFO] 最终回答：' in output or '最终回答：' in output, \
                "Should detect Finish action and print final answer"

            # Verify the answer content is captured
            assert '上海天气晴' in output or '迪士尼' in output, \
                "Should capture the answer from Finish[...]"

    # ============================================================
    # Test Case 3: Edge Cases & Failure Cases
    # ============================================================

    def test_no_action_match_error(self, capsys):
        """
        Test when LLM output doesn't contain Action: pattern.
        Should detect error and continue (skip this iteration).

        This tests section 3.3.1 of the code (lines 58-61).
        """
        llm_response = """Thought: 我需要查询天气
MissingActionPattern: get_weather(city="上海")"""

        with patch('src.chapter1.first_agent_main.OpenAICompatibleClient') as MockLLM, \
             patch('src.chapter1.first_agent_main.load_dotenv'), \
             patch.dict('os.environ', {
                 'API_KEY': 'test-key',
                 'BASE_URL': 'http://test.com',
                 'MODEL_ID': 'test-model',
                 'TAVILY_API_KEY': 'test-tavily-key'
             }):

            mock_instance = MockLLM.return_value
            mock_instance.generate.return_value = llm_response

            main()

            captured = capsys.readouterr()
            output = captured.out

            # Should detect undefined action
            assert '[ERROR]未定义的行动' in output, \
                "Should detect missing Action pattern"

    def test_undefined_tool_error(self, capsys):
        """
        Test when LLM tries to call a tool that doesn't exist.
        Should detect error and continue.

        This tests the logic around lines 81-83.
        """
        llm_response = """Thought: 我要查询天气
Action: unknown_tool(city="上海")"""

        with patch('src.chapter1.first_agent_main.OpenAICompatibleClient') as MockLLM, \
             patch('src.chapter1.first_agent_main.load_dotenv'), \
             patch.dict('os.environ', {
                 'API_KEY': 'test-key',
                 'BASE_URL': 'http://test.com',
                 'MODEL_ID': 'test-model',
                 'TAVILY_API_KEY': 'test-tavily-key'
             }):

            mock_instance = MockLLM.return_value
            mock_instance.generate.return_value = llm_response

            # Mock available_tools without unknown_tool
            with patch('src.chapter1.first_agent_main.available_tools', {}):
                main()

            captured = capsys.readouterr()
            output = captured.out

            # Should detect undefined tool
            assert '[ERROR] 未定义的工具调用' in output, \
                "Should detect undefined tool"

    def test_empty_llm_output(self, capsys):
        """Test when LLM returns empty or whitespace-only response."""
        llm_response = "   \n   \n   "

        with patch('src.chapter1.first_agent_main.OpenAICompatibleClient') as MockLLM, \
             patch('src.chapter1.first_agent_main.load_dotenv'), \
             patch.dict('os.environ', {
                 'API_KEY': 'test-key',
                 'BASE_URL': 'http://test.com',
                 'MODEL_ID': 'test-model',
                 'TAVILY_API_KEY': 'test-tavily-key'
             }):

            mock_instance = MockLLM.return_value
            mock_instance.generate.return_value = llm_response

            main()

            captured = capsys.readouterr()
            output = captured.out

            # Should handle gracefully (will trigger "no action match" error)
            assert '[ERROR]未定义的行动' in output or '循环' in output, \
                "Should handle empty LLM output"
