#!/usr/bin/env python3
"""
STEP 2: Find Lost Conversation in Cursor Global Database
Searches composerData entries and lists the 30 most recent conversations.
Highlights any entries containing "screenshot" or "code" in the name.
"""

import sqlite3
import json
import os
from datetime import datetime
from pathlib import Path

GLOBAL_DB_PATH = Path.home() / "Library/Application Support/Cursor/User/globalStorage/state.vscdb"

def parse_timestamp(ts):
    """Parse timestamp (milliseconds or ISO string) to datetime."""
    if ts is None:
        return None
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(ts / 1000)
    if isinstance(ts, str):
        try:
            return datetime.fromisoformat(ts.replace('Z', '+00:00'))
        except:
            return None
    return None

def format_timestamp(ts):
    """Format timestamp for display."""
    dt = parse_timestamp(ts)
    if dt:
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    return "Unknown"

def get_timestamp_value(ts):
    """Get sortable timestamp value."""
    if ts is None:
        return 0
    if isinstance(ts, (int, float)):
        return ts
    if isinstance(ts, str):
        try:
            dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            return dt.timestamp() * 1000
        except:
            return 0
    return 0

def main():
    print("=" * 80)
    print("CURSOR LOST CONVERSATION FINDER")
    print("=" * 80)
    print()
    
    # Check if database exists
    if not GLOBAL_DB_PATH.exists():
        print(f"ERROR: Database not found at:")
        print(f"  {GLOBAL_DB_PATH}")
        print()
        print("Please verify the path is correct for your Cursor installation.")
        return
    
    print(f"Database: {GLOBAL_DB_PATH}")
    print(f"Size: {GLOBAL_DB_PATH.stat().st_size / 1024 / 1024:.2f} MB")
    print()
    
    # Connect to database
    conn = sqlite3.connect(str(GLOBAL_DB_PATH))
    cursor = conn.cursor()
    
    # Query all composerData entries
    cursor.execute("SELECT key, value FROM cursorDiskKV WHERE key LIKE 'composerData:%'")
    rows = cursor.fetchall()
    
    print(f"Found {len(rows)} conversations in global database")
    print()
    
    conversations = []
    
    for key, value in rows:
        conv_id = key.replace('composerData:', '')
        try:
            data = json.loads(value)
            
            # Extract relevant fields
            name = data.get('name', data.get('conversation', {}).get('name', 'Untitled'))
            last_updated = data.get('lastUpdatedAt', data.get('conversation', {}).get('lastUpdatedAt'))
            created_at = data.get('createdAt', data.get('conversation', {}).get('createdAt'))
            status = data.get('status', data.get('conversation', {}).get('status', 'unknown'))
            
            # Count bubbles
            bubbles = data.get('fullConversationHeadersOnly', 
                            data.get('conversation', {}).get('fullConversationHeadersOnly', []))
            bubble_count = len(bubbles) if isinstance(bubbles, list) else 0
            
            # Check for highlight keywords
            name_lower = (name or '').lower()
            highlight = 'screenshot' in name_lower or 'code' in name_lower
            
            conversations.append({
                'id': conv_id,
                'name': name,
                'last_updated': last_updated,
                'created_at': created_at,
                'status': status,
                'bubble_count': bubble_count,
                'highlight': highlight,
                'raw_data': data
            })
        except json.JSONDecodeError as e:
            print(f"  Warning: Could not parse JSON for {conv_id}: {e}")
    
    # Sort by lastUpdatedAt descending
    conversations.sort(key=lambda x: get_timestamp_value(x['last_updated']), reverse=True)
    
    # Print the 30 most recent
    print("-" * 80)
    print("30 MOST RECENT CONVERSATIONS (sorted by lastUpdatedAt)")
    print("-" * 80)
    print()
    
    highlighted = []
    
    for i, conv in enumerate(conversations[:30], 1):
        prefix = ">>> " if conv['highlight'] else "    "
        marker = " ⭐ MATCH" if conv['highlight'] else ""
        
        print(f"{prefix}{i:2}. {conv['name'][:50]:<50}{marker}")
        print(f"       ID: {conv['id']}")
        print(f"       Last Updated: {format_timestamp(conv['last_updated'])}")
        print(f"       Created: {format_timestamp(conv['created_at'])}")
        print(f"       Status: {conv['status']}, Bubbles: {conv['bubble_count']}")
        print()
        
        if conv['highlight']:
            highlighted.append(conv)
    
    # Summary of highlighted conversations
    if highlighted:
        print("=" * 80)
        print("HIGHLIGHTED MATCHES (containing 'screenshot' or 'code')")
        print("=" * 80)
        print()
        for conv in highlighted:
            print(f"  Name: {conv['name']}")
            print(f"  ID:   {conv['id']}")
            print(f"  Last Updated: {format_timestamp(conv['last_updated'])}")
            print(f"  Bubbles: {conv['bubble_count']}")
            print()
    else:
        print("=" * 80)
        print("No conversations found with 'screenshot' or 'code' in the name.")
        print("Review the list above manually to identify your conversation.")
        print("=" * 80)
    
    conn.close()
    
    print()
    print("Next: Run step3_list_workspaces.py to identify your workspace hash.")

if __name__ == "__main__":
    main()
