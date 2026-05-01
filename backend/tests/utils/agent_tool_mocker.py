"""
Agent Tool Mocker for testing agent tools.

This module provides functionality to mock and track tool calls in agent testing,
supporting both sync and async StructuredTool objects from LangChain.
"""

import os
import sys
import json
import asyncio
import importlib
import inspect
from typing import Dict, List, Any, Optional, Callable
from unittest.mock import MagicMock, patch
from datetime import datetime


class AgentToolMocker:
    """Enhanced agent tool mocker that patches tools and tracks calls"""
    
    def __init__(self, agent_name: str):
        """
        Initialize the agent tool mocker.
        
        Args:
            agent_name: Name of the agent to mock (e.g., 'WeatherAgent')
        """
        self.agent_name = agent_name
        
        # Handle different agent module naming patterns
        agent_name_lower = agent_name.lower().replace('agent', '')
        
        # Map agent names to their actual module names
        agent_module_mapping = {
            'eventmanager': 'event_manager_agent',
            'emotionalsupport': 'emotional_support_agent',
            'systemcontrol': 'system_control_agent',
            'videocall': 'video_call_agent',
            'tvcontrol': 'tv_control_agent'
        }
        
        if agent_name_lower in agent_module_mapping:
            module_name = agent_module_mapping[agent_name_lower]
        else:
            module_name = agent_name_lower + '_agent'
        
        self.module_path = f"backend.agents.{module_name}"
        self.tools_module_path = f"{self.module_path}.tools.direct_tools"
        self.public_tools_module_path = f"{self.module_path}.tools.public_tools"
        self.agent_module_path = f"{self.module_path}.agent"
        self.tools = {}
        self.tool_calls = []
        self.original_tools = {}
        self.patches = []
        
    def load_and_patch_tools(self) -> bool:
        """Load tools and create patches to track calls"""
        try:
            # Import the direct tools module
            direct_tools_module = importlib.import_module(self.tools_module_path)
            
            # Check all attributes in the module, not just functions
            for name in dir(direct_tools_module):
                if name.startswith('_'):
                    continue
                    
                obj = getattr(direct_tools_module, name)
                is_tool = False
                
                # Check if it's a StructuredTool (langchain tools)
                if hasattr(obj, 'name') and (hasattr(obj, 'coroutine') or hasattr(obj, 'func')):
                    print(f"Found StructuredTool: {name} -> {obj.name}")
                    is_tool = True
                    
                    # Handle both async (with coroutine) and sync StructuredTools
                    if hasattr(obj, 'coroutine') and obj.coroutine is not None:
                        # Async StructuredTool
                        mock_func = self.create_tracking_mock(obj.coroutine)
                        mock_func.name = obj.name
                        
                        original_coroutine = obj.coroutine
                        obj.coroutine = mock_func
                        
                        self.original_tools[obj.name] = original_coroutine
                        self.tools[obj.name] = mock_func
                        
                        self.patches.append(lambda orig=original_coroutine: setattr(obj, 'coroutine', orig))
                    
                    elif hasattr(obj, 'func') and obj.func is not None:
                        # Sync StructuredTool
                        mock_func = self.create_tracking_mock(obj.func)
                        mock_func.name = obj.name
                        
                        original_func = obj.func
                        obj.func = mock_func
                        
                        self.original_tools[obj.name] = original_func
                        self.tools[obj.name] = mock_func
                        
                        self.patches.append(lambda orig=original_func: setattr(obj, 'func', orig))
                    
                    else:
                        print(f"Warning: StructuredTool {name} has neither coroutine nor func")
                        continue
                
                # Check if it's a regular function tool
                elif callable(obj) and inspect.isfunction(obj):
                    if (name.startswith('get_') and not name.startswith('get_logger') and not name.startswith('get_hanoi') or
                        name.endswith('_tool') or
                        hasattr(obj, 'name')):
                        
                        print(f"Found function tool: {name}")
                        is_tool = True
                        
                        self.original_tools[name] = obj
                        mock_func = self.create_tracking_mock(obj)
                        
                        # Patch the function in the module
                        patch_obj = patch.object(direct_tools_module, name, mock_func)
                        patch_obj.start()
                        self.patches.append(patch_obj)
                        
                        self.tools[name] = mock_func
            
            # Try to load public tools as well
            try:
                public_tools_module = importlib.import_module(self.public_tools_module_path)
                if hasattr(public_tools_module, 'PUBLIC_TOOLS'):
                    for tool in public_tools_module.PUBLIC_TOOLS:
                        tool_name = getattr(tool, 'name', getattr(tool, '__name__', 'unknown'))
                        print(f"Found public tool: {tool_name}")
                        self.original_tools[tool_name] = tool
                        
                        mock_func = self.create_tracking_mock(tool)
                        self.tools[tool_name] = mock_func
            except (ImportError, AttributeError):
                pass
                
            print(f"Loaded and patched {len(self.tools)} tools for {self.agent_name}")
            return True
            
        except ImportError as e:
            print(f"Could not load tools for {self.agent_name}: {e}")
            return False
    
    def create_tracking_mock(self, original_func: Optional[Callable]) -> Callable:
        """Create a mock function that tracks calls and returns realistic responses"""
        if original_func is None:
            tool_name = "unknown_tool"
        else:
            tool_name = getattr(original_func, 'name', getattr(original_func, '__name__', 'unknown_tool'))
        
        def create_mock_response(tool_name: str, **kwargs) -> str:
            """Create realistic mock responses based on tool type"""
            if 'weather' in tool_name.lower():
                if 'air_quality' in str(kwargs.get('category', '')).lower():
                    return json.dumps({
                        "air_quality_index": 45,
                        "condition": "Good",
                        "pm25": 12,
                        "pm10": 18,
                        "location": kwargs.get('location', 'Hanoi')
                    })
                else:
                    return json.dumps({
                        "temperature": 28,
                        "condition": "Sunny",
                        "humidity": 65,
                        "wind_speed": 15,
                        "location": kwargs.get('location', 'Hanoi'),
                        "forecast": "Clear skies expected"
                    })
            elif 'food' in tool_name.lower():
                return json.dumps({
                    "recommendations": [
                        {"dish": "Phở gà", "reason": "Light and suitable for hot weather"},
                        {"dish": "Salad", "reason": "Fresh and cooling"}
                    ],
                    "meal_type": kwargs.get('meal_type', 'lunch')
                })
            elif 'medical' in tool_name.lower():
                if 'add' in tool_name.lower():
                    return f"Successfully added medical member: {kwargs.get('name', 'Unknown')}"
                elif 'get' in tool_name.lower():
                    return json.dumps({
                        "members": [
                            {"name": "Alice", "age": 30, "preferences": ["reading", "cooking"]},
                            {"name": "Bob", "age": 28, "preferences": ["sports", "music"]}
                        ]
                    })
                else:
                    return f"Medical operation completed: {tool_name}"
            elif 'event' in tool_name.lower():
                if 'add' in tool_name.lower():
                    return f"Event '{kwargs.get('title', 'New Event')}' added successfully"
                elif 'get' in tool_name.lower():
                    return json.dumps({
                        "events": [
                            {"title": "Meeting", "date": "2025-08-30", "time": "14:00"},
                            {"title": "Birthday", "date": "2025-09-15", "time": "18:00"}
                        ]
                    })
                else:
                    return "Event operation completed"
            else:
                return f"Mock response from {tool_name} with params: {json.dumps(kwargs, default=str)}"
        
        # Create the actual mock function
        if original_func and asyncio.iscoroutinefunction(original_func):
            async def async_mock_tool(*args, **kwargs):
                # Record the tool call
                call_record = {
                    'tool': tool_name,
                    'args': args,
                    'kwargs': {k: v for k, v in kwargs.items() if k != 'state'},
                    'timestamp': datetime.now().isoformat()
                }
                self.tool_calls.append(call_record)
                
                # Return mock response
                return create_mock_response(tool_name, **kwargs)
            
            # Copy attributes from original function
            if original_func:
                for attr in dir(original_func):
                    if not attr.startswith('__'):
                        try:
                            setattr(async_mock_tool, attr, getattr(original_func, attr))
                        except (AttributeError, TypeError):
                            pass
            
            return async_mock_tool
        else:
            def sync_mock_tool(*args, **kwargs):
                # Record the tool call
                call_record = {
                    'tool': tool_name,
                    'args': args,
                    'kwargs': {k: v for k, v in kwargs.items() if k != 'state'},
                    'timestamp': datetime.now().isoformat()
                }
                self.tool_calls.append(call_record)
                
                # Return mock response
                return create_mock_response(tool_name, **kwargs)
            
            # Copy attributes from original function
            if original_func:
                for attr in dir(original_func):
                    if not attr.startswith('__'):
                        try:
                            setattr(sync_mock_tool, attr, getattr(original_func, attr))
                        except (AttributeError, TypeError):
                            pass
            
            return sync_mock_tool
    
    def get_tool_calls(self) -> List[Dict[str, Any]]:
        """Get all recorded tool calls"""
        return self.tool_calls
    
    def clear_calls(self) -> None:
        """Clear recorded calls"""
        self.tool_calls = []
    
    def cleanup(self) -> None:
        """Stop all patches and clean up"""
        for patch_obj in self.patches:
            try:
                if callable(patch_obj) and not hasattr(patch_obj, 'stop'):
                    # This is a lambda cleanup function
                    patch_obj()
                elif hasattr(patch_obj, 'stop'):
                    # This is a unittest.mock patch object
                    patch_obj.stop()
            except (RuntimeError, Exception):
                pass  # Patch was already stopped or cleanup failed
