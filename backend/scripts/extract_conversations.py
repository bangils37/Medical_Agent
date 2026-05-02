#!/usr/bin/env python
"""
Conversation Collector CLI

This script extracts user queries and system answers from log files
using the enhanced logging system.

Usage:
    python extract_conversations.py [options]

Options:
    --days DAYS         Number of days to look back [default: 1]
    --user-id USER_ID   Filter by user ID
    --session-id ID     Filter by session ID
    --trace-id ID       Filter by trace ID
    --format FORMAT     Output format (json, csv, text) [default: json]
    --output FILE       Output file (default: stdout)
    --summary           Only show conversation statistics
    --no-content        Don't include full message content
"""

import argparse
import json
import os
import sys

# Add project root to path
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(script_dir, "../.."))
sys.path.insert(0, project_root)

from backend.utils.enhanced_logging import collect_conversations

def main():
    parser = argparse.ArgumentParser(description="Extract user conversations from logs")
    parser.add_argument("--days", type=int, default=1, help="Number of days to look back")
    parser.add_argument("--user-id", help="Filter by user ID")
    parser.add_argument("--session-id", help="Filter by session ID")
    parser.add_argument("--trace-id", help="Filter by trace ID")
    parser.add_argument("--format", choices=["json", "csv", "text"], default="json", 
                       help="Output format (default: json)")
    parser.add_argument("--output", help="Output file (default: stdout)")
    parser.add_argument("--summary", action="store_true", help="Only show conversation statistics")
    parser.add_argument("--no-content", action="store_true", help="Don't include full message content")
    
    args = parser.parse_args()
    
    # Collect conversations from logs
    conversations = collect_conversations(
        days=args.days,
        user_id=args.user_id,
        session_id=args.session_id,
        trace_id=args.trace_id,
        include_content=not args.no_content
    )
    
    # Show summary if requested
    if args.summary:
        user_counts = {}
        session_counts = {}
        
        for conv in conversations:
            user_id = conv.get('user_id', 'unknown')
            session_id = conv.get('session_id', 'unknown')
            
            user_counts[user_id] = user_counts.get(user_id, 0) + 1
            session_counts[session_id] = session_counts.get(session_id, 0) + 1
        
        summary = {
            'total_conversations': len(conversations),
            'unique_users': len(user_counts),
            'unique_sessions': len(session_counts),
            'date_range': f"Last {args.days} days",
            'user_conversations': user_counts,
            'session_conversations': session_counts
        }
        
        print(json.dumps(summary, indent=4, ensure_ascii=False))
        return
    
    # Format output based on user selection
    if args.format == "json":
        output = json.dumps(conversations, indent=4, ensure_ascii=False)
    
    elif args.format == "csv":
        import csv
        import io
        output_buffer = io.StringIO()
        writer = csv.writer(output_buffer)
        writer.writerow(["trace_id", "user_id", "session_id", "timestamp", "query", "response"])
        
        for conv in conversations:
            writer.writerow([
                conv.get("trace_id", ""),
                conv.get("user_id", ""),
                conv.get("session_id", ""),
                conv.get("timestamp", ""),
                conv.get("query", ""),
                conv.get("response", "")
            ])
        output = output_buffer.getvalue()
    
    else:  # text format
        lines = []
        for i, conv in enumerate(conversations):
            lines.append(f"Conversation {i+1}")
            lines.append(f"Trace ID: {conv.get('trace_id', 'N/A')}")
            lines.append(f"User: {conv.get('user_id', 'N/A')}")
            lines.append(f"Session: {conv.get('session_id', 'N/A')}")
            lines.append(f"Time: {conv.get('timestamp', 'N/A')}")
            lines.append(f"Query: {conv.get('query', 'N/A')}")
            lines.append(f"Response: {conv.get('response', 'N/A')}")
            lines.append("-" * 50)
        output = "\n".join(lines)
    
    # Output to file or stdout
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
    else:
        print(output)

if __name__ == "__main__":
    main()
