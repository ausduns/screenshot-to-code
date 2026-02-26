#!/usr/bin/env python3
"""
STEP 6: Fix Empty Bubble Headers
If the chat appears in sidebar but shows NO messages, this script
reconstructs the fullConversationHeadersOnly array from individual bubbles.

⚠️ WARNING: CURSOR MUST BE FULLY CLOSED BEFORE RUNNING THIS SCRIPT!

Usage: python3 step6_fix_bubbles.py <conversation_id>
"""

import sqlite3
import json
import sys
from pathlib import Path
from datetime import datetime

GLOBAL_DB_PATH = Path.home() / "Library/Application Support/Cursor/User/globalStorage/state.vscdb"

def get_timestamp_value(ts):
    """Get sortable timestamp value (milliseconds)."""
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
    print("CURSOR BUBBLE HEADERS REPAIR SCRIPT")
    print("=" * 80)
    print()
    
    print("⚠️  WARNING: Make sure Cursor is COMPLETELY CLOSED!")
    print()
    
    if len(sys.argv) < 2:
        print("Usage: python3 step6_fix_bubbles.py <conversation_id>")
        print()
        print("Example:")
        print("  python3 step6_fix_bubbles.py conv-id-here")
        return
    
    conversation_id = sys.argv[1]
    
    if not GLOBAL_DB_PATH.exists():
        print(f"ERROR: Global database not found at:")
        print(f"  {GLOBAL_DB_PATH}")
        return
    
    print(f"Global DB: {GLOBAL_DB_PATH}")
    print(f"Conversation ID: {conversation_id}")
    print()
    
    conn = sqlite3.connect(str(GLOBAL_DB_PATH))
    cursor = conn.cursor()
    
    # Step 1: Get all bubble entries for this conversation
    print("Step 1: Querying bubble entries...")
    
    cursor.execute(
        "SELECT key, value FROM cursorDiskKV WHERE key LIKE ?",
        (f"bubbleId:{conversation_id}:%",)
    )
    bubble_rows = cursor.fetchall()
    
    print(f"  Found {len(bubble_rows)} bubble entries")
    
    if len(bubble_rows) == 0:
        print("  ERROR: No bubbles found for this conversation!")
        print("  The conversation data may be lost or corrupted.")
        conn.close()
        return
    
    # Step 2: Parse bubbles and build headers
    print()
    print("Step 2: Parsing bubble data...")
    
    bubbles = []
    for key, value in bubble_rows:
        bubble_id = key.split(':')[-1]  # Get the bubble ID from key
        try:
            data = json.loads(value)
            
            # Build header entry from bubble data
            header = {
                'bubbleId': bubble_id,
                'type': data.get('type', 'unknown'),
                'createdAt': data.get('createdAt'),
                'text': data.get('text', ''),
            }
            
            # Include additional fields if present
            for field in ['role', 'status', 'modelType', 'modelId', 'tokenCount']:
                if field in data:
                    header[field] = data[field]
            
            bubbles.append({
                'header': header,
                'created_at': get_timestamp_value(data.get('createdAt')),
                'raw': data
            })
            
        except json.JSONDecodeError as e:
            print(f"  Warning: Could not parse bubble {bubble_id}: {e}")
    
    print(f"  Successfully parsed {len(bubbles)} bubbles")
    
    # Sort by createdAt
    bubbles.sort(key=lambda x: x['created_at'])
    
    # Build headers array
    headers_only = [b['header'] for b in bubbles]
    
    print()
    print("Step 3: Bubble summary (first 5 and last 5):")
    print("-" * 60)
    
    for i, b in enumerate(bubbles[:5]):
        text_preview = b['header'].get('text', '')[:50].replace('\n', ' ')
        btype = b['header'].get('type', '?')
        print(f"  {i+1}. [{btype}] {text_preview}...")
    
    if len(bubbles) > 10:
        print("  ...")
    
    for i, b in enumerate(bubbles[-5:]):
        idx = len(bubbles) - 5 + i
        text_preview = b['header'].get('text', '')[:50].replace('\n', ' ')
        btype = b['header'].get('type', '?')
        print(f"  {idx+1}. [{btype}] {text_preview}...")
    
    # Step 3: Read current composerData
    print()
    print("Step 4: Updating composerData entry...")
    
    cursor.execute(
        "SELECT value FROM cursorDiskKV WHERE key = ?",
        (f"composerData:{conversation_id}",)
    )
    row = cursor.fetchone()
    
    if not row:
        print("  ERROR: composerData not found for this conversation!")
        conn.close()
        return
    
    try:
        conv_data = json.loads(row[0])
    except json.JSONDecodeError as e:
        print(f"  ERROR: Could not parse composerData: {e}")
        conn.close()
        return
    
    # Update the headers
    old_headers_count = len(conv_data.get('fullConversationHeadersOnly', []))
    conv_data['fullConversationHeadersOnly'] = headers_only
    conv_data['status'] = 'completed'
    
    # Also update nested conversation object if present
    if 'conversation' in conv_data:
        conv_data['conversation']['fullConversationHeadersOnly'] = headers_only
        conv_data['conversation']['status'] = 'completed'
    
    # Serialize and update
    new_value = json.dumps(conv_data, separators=(',', ':'))
    
    cursor.execute(
        "UPDATE cursorDiskKV SET value = ? WHERE key = ?",
        (new_value, f"composerData:{conversation_id}")
    )
    
    conn.commit()
    conn.close()
    
    print()
    print("=" * 80)
    print("✅ SUCCESS: Bubble headers repaired!")
    print("=" * 80)
    print()
    print(f"  Previous header count: {old_headers_count}")
    print(f"  New header count: {len(headers_only)}")
    print(f"  Status set to: completed")
    print()
    print("Now open Cursor - your messages should appear in the conversation.")

if __name__ == "__main__":
    main()
