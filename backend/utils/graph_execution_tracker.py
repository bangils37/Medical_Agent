"""
Graph Execution Tracker Module

This module tracks the execution flow of the LangGraph system,
capturing agent calls, tool calls, and their associated metadata.
"""

import time
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from threading import Lock
from contextlib import contextmanager

from backend.utils.enhanced_logging import get_logger

logger = get_logger(__name__)


@dataclass
class ProcessingStepData:
    """Data structure for a single processing step."""
    node_name: str
    step_type: str  # "agent_call", "tool_call", "intent_detection", etc.
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    execution_time_ms: int
    step_order: int
    parent_step_id: Optional[int] = None
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ToolCallData:
    """Data structure for a single tool call."""
    tool_name: str
    inputs: Dict[str, Any]
    outputs: Dict[str, Any]
    success: bool
    error_message: Optional[str] = None
    execution_time_ms: int = 0


class GraphExecutionTracker:
    """
    Tracks the execution flow of graph nodes and tool calls.
    Thread-safe singleton implementation.
    """
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._traces: Dict[str, Dict[str, Any]] = {}
        self._current_trace_id: Optional[str] = None
        self._step_counter: int = 0
        self._trace_lock = Lock()
        self._initialized = True
        
        logger.debug("GraphExecutionTracker initialized")
    
    @contextmanager
    def track_trace(self, trace_id: str):
        """Context manager to track a specific trace execution."""
        with self._trace_lock:
            old_trace_id = self._current_trace_id
            self._current_trace_id = trace_id
            
            if trace_id not in self._traces:
                self._traces[trace_id] = {
                    'processing_steps': [],
                    'tool_calls': [],
                    'start_time': time.time(),
                    'end_time': None,
                    'metadata': {}
                }
                self._step_counter = 0
                
            logger.debug(f"Started tracking trace: {trace_id}")
            
        try:
            yield self
        finally:
            with self._trace_lock:
                if trace_id in self._traces:
                    self._traces[trace_id]['end_time'] = time.time()
                    logger.debug(f"Finished tracking trace: {trace_id}")
                self._current_trace_id = old_trace_id
    
    def start_step(self, node_name: str, step_type: str, input_data: Dict[str, Any]) -> int:
        """Start tracking a processing step."""
        if not self._current_trace_id:
            logger.warning("No active trace for step tracking")
            return -1
            
        with self._trace_lock:
            step_id = self._step_counter
            self._step_counter += 1
            
            step_data = {
                'step_id': step_id,
                'node_name': node_name,
                'step_type': step_type,
                'input_data': self._sanitize_data(input_data),
                'output_data': {},
                'start_time': time.time(),
                'end_time': None,
                'execution_time_ms': 0,
                'step_order': len(self._traces[self._current_trace_id]['processing_steps']),
                'tool_calls': []
            }
            
            self._traces[self._current_trace_id]['processing_steps'].append(step_data)
            
            logger.debug(f"Started step {step_id}: {node_name} ({step_type})")
            return step_id
    
    def end_step(self, step_id: int, output_data: Dict[str, Any]):
        """End tracking a processing step."""
        if not self._current_trace_id:
            return
            
        with self._trace_lock:
            trace_data = self._traces[self._current_trace_id]
            for step in trace_data['processing_steps']:
                if step['step_id'] == step_id:
                    step['end_time'] = time.time()
                    step['execution_time_ms'] = int((step['end_time'] - step['start_time']) * 1000)
                    step['output_data'] = self._sanitize_data(output_data)
                    
                    logger.debug(f"Ended step {step_id}: {step['execution_time_ms']}ms")
                    break
    
    def add_tool_call(self, step_id: int, tool_name: str, inputs: Dict[str, Any], 
                     outputs: Dict[str, Any], success: bool, error_message: Optional[str] = None,
                     execution_time_ms: int = 0):
        """Add a tool call to a processing step."""
        if not self._current_trace_id:
            return
            
        with self._trace_lock:
            tool_call_data = {
                'tool_name': tool_name,
                'inputs': self._sanitize_data(inputs),
                'outputs': self._sanitize_data(outputs),
                'success': success,
                'error_message': error_message,
                'execution_time_ms': execution_time_ms,
                'timestamp': time.time()
            }
            
            # Add to the specific step
            trace_data = self._traces[self._current_trace_id]
            for step in trace_data['processing_steps']:
                if step['step_id'] == step_id:
                    step['tool_calls'].append(tool_call_data)
                    break
            
            # Also add to global tool calls list
            trace_data['tool_calls'].append(tool_call_data)
            
            logger.debug(f"Added tool call {tool_name} to step {step_id}")
    
    def get_trace_data(self, trace_id: str) -> Optional[Dict[str, Any]]:
        """Get all tracking data for a specific trace."""
        with self._trace_lock:
            return self._traces.get(trace_id)
    
    def clear_trace(self, trace_id: str):
        """Clear tracking data for a specific trace."""
        with self._trace_lock:
            if trace_id in self._traces:
                del self._traces[trace_id]
                logger.debug(f"Cleared trace data: {trace_id}")
    
    def get_processing_steps(self, trace_id: str) -> List[Dict[str, Any]]:
        """Get formatted processing steps for database storage."""
        trace_data = self.get_trace_data(trace_id)
        if not trace_data:
            return []
            
        steps = []
        for step in trace_data['processing_steps']:
            step_data = {
                'node_name': step['node_name'],
                'step_type': step['step_type'],
                'input': step['input_data'],
                'output': step['output_data'],
                'execution_time_ms': step['execution_time_ms'],
                'step_order': step['step_order']
            }
            
            # Add tool call information if this step has tool calls
            if step['tool_calls']:
                step_data['tool_calls'] = step['tool_calls']
                # If this is primarily a tool call step, add tool info
                if len(step['tool_calls']) == 1:
                    tool_call = step['tool_calls'][0]
                    step_data.update({
                        'tool_name': tool_call['tool_name'],
                        'tool_inputs': tool_call['inputs'],
                        'tool_outputs': tool_call['outputs'],
                        'success': tool_call['success'],
                        'error': tool_call['error_message']
                    })
            
            steps.append(step_data)
        
        return steps
    
    def get_tool_calls(self, trace_id: str) -> List[Dict[str, Any]]:
        """Get formatted tool calls for database storage."""
        trace_data = self.get_trace_data(trace_id)
        if not trace_data:
            return []
            
        return trace_data['tool_calls']
    
    def _sanitize_data(self, data: Any) -> Any:
        """Sanitize data for JSON serialization and remove sensitive info."""
        if data is None:
            return {}
        
        try:
            # Convert to JSON and back to ensure serializability
            if isinstance(data, dict):
                # Remove potentially sensitive fields
                sanitized = {}
                for key, value in data.items():
                    if key.lower() in ['password', 'token', 'secret', 'key', 'api_key']:
                        sanitized[key] = '[REDACTED]'
                    else:
                        sanitized[key] = self._sanitize_data(value)
                return sanitized
            elif isinstance(data, list):
                return [self._sanitize_data(item) for item in data]
            elif isinstance(data, str):
                # Limit string length to avoid huge data
                return data[:1000] + '...' if len(data) > 1000 else data
            else:
                return data
        except Exception as e:
            logger.warning(f"Failed to sanitize data: {e}")
            return str(data)[:500]


# Global tracker instance
_tracker = GraphExecutionTracker()

def get_execution_tracker() -> GraphExecutionTracker:
    """Get the global execution tracker instance."""
    return _tracker
