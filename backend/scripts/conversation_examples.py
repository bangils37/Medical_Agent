"""
Example usage of conversation collection and analysis tools

This script demonstrates how to use the conversation collection and analysis
utilities to extract and analyze user queries and system answers.
"""

import argparse
import json
import os
import sys

# Add project root to path
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(script_dir, "../.."))
sys.path.insert(0, project_root)

from backend.utils.conversation_analysis import (
    get_recent_conversations, 
    analyze_conversations, 
    export_conversations_for_evaluation,
    search_conversations
)

def display_examples():
    """
    Display examples of how to use the conversation utilities.
    """
    print("\n=== Example 1: Get Recent Conversations ===")
    print("from backend.utils.conversation_analysis import get_recent_conversations")
    print("# Get conversations from the last 7 days")
    print("conversations = get_recent_conversations(days=7)")
    print("# Print the first conversation")
    print("print(json.dumps(conversations[0], indent=4))")
    
    print("\n=== Example 2: Analyze Conversations ===")
    print("from backend.utils.conversation_analysis import get_recent_conversations, analyze_conversations")
    print("conversations = get_recent_conversations(days=30)")
    print("analysis = analyze_conversations(conversations)")
    print("print(json.dumps(analysis, indent=4))")
    
    print("\n=== Example 3: Export Conversations for Evaluation ===")
    print("from backend.utils.conversation_analysis import get_recent_conversations, export_conversations_for_evaluation")
    print("conversations = get_recent_conversations(days=7)")
    print("export_conversations_for_evaluation(conversations, 'evaluation_data.jsonl')")
    
    print("\n=== Example 4: Search Conversations ===")
    print("from backend.utils.conversation_analysis import get_recent_conversations, search_conversations")
    print("conversations = get_recent_conversations(days=30)")
    print("weather_conversations = search_conversations(conversations, 'weather')")
    print("print(f'Found {len(weather_conversations)} conversations about weather')")
    
    print("\n=== Example 5: Extract Directly from Logs ===")
    print("from backend.utils.enhanced_logging import collect_conversations")
    print("# Get conversations from a specific session")
    print("session_convs = collect_conversations(days=7, session_id='your-session-id')")
    print("print(f'Found {len(session_convs)} conversations in this session')")


def main():
    parser = argparse.ArgumentParser(description="Conversation Collection and Analysis Examples")
    parser.add_argument("--run", action="store_true", help="Run a real example")
    parser.add_argument("--days", type=int, default=7, help="Number of days to look back")
    parser.add_argument("--analyze", action="store_true", help="Run analysis on conversations")
    parser.add_argument("--search", help="Search term in conversations")
    parser.add_argument("--output", help="Output file to export conversations")
    parser.add_argument("--format", choices=["json", "jsonl", "csv"], default="json", help="Output format")
    
    args = parser.parse_args()
    
    if not args.run:
        display_examples()
        return
    
    # Get recent conversations
    print(f"Collecting conversations from the last {args.days} days...")
    conversations = get_recent_conversations(days=args.days)
    print(f"Found {len(conversations)} conversations")
    
    # Display first conversation if available
    if conversations and len(conversations) > 0:
        print("\nFirst conversation:")
        print(f"Trace ID: {conversations[0].get('trace_id')}")
        print(f"User: {conversations[0].get('user_id')}")
        print(f"Session: {conversations[0].get('session_id')}")
        print(f"Query: {conversations[0].get('query')[:100]}...")
        print(f"Response: {conversations[0].get('response')[:100]}...")
    
    # Analyze if requested
    if args.analyze:
        print("\nAnalyzing conversations...")
        analysis = analyze_conversations(conversations)
        print(json.dumps(analysis, indent=4))
    
    # Search if requested
    if args.search:
        print(f"\nSearching for '{args.search}'...")
        search_results = search_conversations(conversations, args.search)
        print(f"Found {len(search_results)} matching conversations")
        
        if search_results and len(search_results) > 0:
            print("\nFirst matching conversation:")
            print(f"Query: {search_results[0].get('query')[:100]}...")
            print(f"Response: {search_results[0].get('response')[:100]}...")
    
    # Export if requested
    if args.output:
        format_type = 'jsonl' if args.format == 'jsonl' else args.format
        print(f"\nExporting conversations to {args.output} in {format_type} format...")
        export_conversations_for_evaluation(conversations, args.output, format_type)
        print(f"Exported {len(conversations)} conversations")


if __name__ == "__main__":
    main()
