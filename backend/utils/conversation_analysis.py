"""
Conversation Analysis Utilities

This module provides functions to analyze conversations collected from logs.
"""

from typing import Dict, List, Optional, Any
from collections import Counter
from datetime import datetime, timedelta
import json
import os

from backend.utils.enhanced_logging import collect_conversations


def get_recent_conversations(days: int = 1, user_id: Optional[str] = None, 
                            session_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Get recent conversations from the logs.
    
    Args:
        days: Number of days to look back
        user_id: Filter by specific user ID
        session_id: Filter by specific session ID
        
    Returns:
        List of conversation dictionaries
    """
    return collect_conversations(days=days, user_id=user_id, session_id=session_id)


def analyze_conversations(conversations: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Analyze conversations for patterns and metrics.
    
    Args:
        conversations: List of conversation dictionaries
        
    Returns:
        Dictionary with analysis results
    """
    if not conversations:
        return {"error": "No conversations to analyze"}
    
    # Basic metrics
    total_conversations = len(conversations)
    
    # User and session metrics
    users = Counter([conv.get('user_id', 'unknown') for conv in conversations])
    sessions = Counter([conv.get('session_id', 'unknown') for conv in conversations])
    
    # Time-based metrics
    timestamps = []
    for conv in conversations:
        timestamp_str = conv.get('timestamp')
        if timestamp_str:
            try:
                # Parse timestamp string to datetime object
                dt = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S.%f')
                timestamps.append(dt)
            except (ValueError, TypeError):
                pass
    
    # Calculate time metrics if we have valid timestamps
    time_metrics = {}
    if timestamps:
        timestamps.sort()
        time_metrics = {
            'earliest': timestamps[0].isoformat(),
            'latest': timestamps[-1].isoformat(),
            'timespan_hours': (timestamps[-1] - timestamps[0]).total_seconds() / 3600
        }
    
    # Content metrics
    query_lengths = [len(conv.get('query', '')) for conv in conversations if conv.get('query')]
    response_lengths = [len(conv.get('response', '')) for conv in conversations if conv.get('response')]
    
    content_metrics = {
        'avg_query_length': sum(query_lengths) / len(query_lengths) if query_lengths else 0,
        'max_query_length': max(query_lengths) if query_lengths else 0,
        'avg_response_length': sum(response_lengths) / len(response_lengths) if response_lengths else 0,
        'max_response_length': max(response_lengths) if response_lengths else 0,
    }
    
    return {
        'total_conversations': total_conversations,
        'unique_users': len(users),
        'unique_sessions': len(sessions),
        'most_active_users': dict(users.most_common(5)),
        'most_active_sessions': dict(sessions.most_common(5)),
        'time_metrics': time_metrics,
        'content_metrics': content_metrics
    }


def export_conversations_for_evaluation(conversations: List[Dict[str, Any]], 
                                       output_file: str,
                                       format_type: str = 'jsonl'):
    """
    Export conversations in a format suitable for evaluation.
    
    Args:
        conversations: List of conversation dictionaries
        output_file: Path to save the output file
        format_type: Output format (jsonl, csv)
    """
    if format_type == 'jsonl':
        with open(output_file, 'w', encoding='utf-8') as f:
            for conv in conversations:
                # Format for standard evaluation
                eval_item = {
                    'id': conv.get('trace_id', ''),
                    'user_id': conv.get('user_id', ''),
                    'timestamp': conv.get('timestamp', ''),
                    'query': conv.get('query', ''),
                    'response': conv.get('response', '')
                }
                f.write(json.dumps(eval_item, ensure_ascii=False) + '\n')
                
    elif format_type == 'csv':
        import csv
        with open(output_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'user_id', 'timestamp', 'query', 'response'])
            
            for conv in conversations:
                writer.writerow([
                    conv.get('trace_id', ''),
                    conv.get('user_id', ''),
                    conv.get('timestamp', ''),
                    conv.get('query', ''),
                    conv.get('response', '')
                ])
    else:
        raise ValueError(f"Unsupported format type: {format_type}")


def search_conversations(conversations: List[Dict[str, Any]], search_term: str) -> List[Dict[str, Any]]:
    """
    Search conversations for a specific term.
    
    Args:
        conversations: List of conversation dictionaries
        search_term: Term to search for in queries and responses
        
    Returns:
        List of matching conversations
    """
    search_term = search_term.lower()
    results = []
    
    for conv in conversations:
        query = conv.get('query', '').lower()
        response = conv.get('response', '').lower()
        
        if search_term in query or search_term in response:
            results.append(conv)
            
    return results
