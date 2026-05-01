"""
Mock LLM Service for testing purposes.

This module provides mock implementations of LLM services to enable testing
of agent logic without making actual API calls to language models.
"""

from typing import Dict, List, Any
from unittest.mock import MagicMock


class MockLLMService:
    """Mock LLM service that returns predefined responses based on expected tools"""
    
    def __init__(self, expected_tools: List[Dict[str, Any]]):
        """
        Initialize mock LLM service.
        
        Args:
            expected_tools: List of tools that should be called during testing
        """
        self.expected_tools = expected_tools
        self.tool_calls_made = []
    
    def generate_tool_calls(self, user_input: str, available_tools: List[Any]) -> List[Dict[str, Any]]:
        """Generate mock tool calls based on expected tools"""
        tool_calls = []
        
        # Create tool calls based on expected tools
        for expected_tool in self.expected_tools:
            tool_name = expected_tool['name']
            tool_params = expected_tool.get('params', {})
            
            # Find matching available tool
            matching_tool = None
            for tool in available_tools:
                if hasattr(tool, 'name') and tool.name == tool_name:
                    matching_tool = tool
                    break
                elif hasattr(tool, '__name__') and (tool.__name__ == tool_name or tool_name in tool.__name__.lower()):
                    matching_tool = tool
                    break
            
            if matching_tool:
                tool_call = {
                    'name': tool_name,
                    'args': tool_params,
                    'id': f'call_{len(tool_calls)}'
                }
                tool_calls.append(tool_call)
        
        return tool_calls
    
    def create_mock_llm_response(self, *args, **kwargs) -> MagicMock:
        """Create a mock LLM response with tool calls"""
        mock_response = MagicMock()
        mock_response.content = "I'll help you with that request."
        
        # Create tool calls based on expected tools
        tool_calls = []
        for expected_tool in self.expected_tools:
            tool_call = MagicMock()
            tool_call.name = expected_tool['name']
            tool_call.args = expected_tool.get('params', {})
            tool_call.id = f"call_{len(tool_calls)}"
            tool_calls.append(tool_call)
        
        mock_response.tool_calls = tool_calls
        return mock_response
