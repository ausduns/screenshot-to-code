#!/usr/bin/env python3
"""
STEP 5: Restore Conversation to Sidebar
Reads conversation metadata from global DB and inserts it into the workspace
sidebar index (allComposers array).

⚠️ WARNING: CURSOR MUST BE FULLY CLOSED BEFORE RUNNING THIS SCRIPT!
Otherwise your changes will be silently reverted.

Usage: python3 step5_fix_sidebar.py <workspace_hash> <conversation_id>
"""

import sqlite3
import json
import sys
import os
from pathlib import Path
from datetime import datetime

GLOBAL_DB_PATH = Path.home() / "Library/Application Support/Cursor/User/globalStorage/state.vscdb"
WORKSPACE_STORAGE_PATH = Path.home() / "Library/Application Support/Cursor/User/workspaceStorage"

def check_cursor_running():
    """Check if Cursor is running (basic check via process name)."""
    try:
        import subprocess
        result = subprocess.run(['pgrep', '-f', 'Cursor'], capture_output=True, text=True)
        if result.stdout.strip():
            return True
    except:
        pass
    return False

def main():
    print("=" * 80)
    print("CURSOR SIDEBAR RESTORATION SCRIPT")
    print("=" * 80)
    print()
    
    # Warning banner
    print("⚠️  WARNING: Make sure Cursor is COMPLETELY CLOSED!")
    print("    Check Activity Monitor and quit Cursor if running.")
    print("    Changes made while Cursor is open will be reverted.")
    print()
    
    if len(sys.argv) < 3:
        print("Usage: python3 step5_fix_sidebar.py <workspace_hash> <conversation_id>")
        print()
        print("Example:")
        print("  python3 step5_fix_sidebar.py abc123def456 conv-id-here")
        return
    
    workspace_hash = sys.argv[1]
    conversation_id = sys.argv[2]
    
    workspace_db = WORKSPACE_STORAGE_PATH / workspace_hash / "state.vscdb"
    
    if not GLOBAL_DB_PATH.exists():
        print(f"ERROR: Global database not found at:")
        print(f"  {GLOBAL_DB_PATH}")
        return
    
    if not workspace_db.exists():
        print(f"ERROR: Workspace database not found at:")
        print(f"  {workspace_db}")
        return
    
    print(f"Global DB: {GLOBAL_DB_PATH}")
    print(f"Workspace DB: {workspace_db}")
    print(f"Conversation ID: {conversation_id}")
    print()
    
    # Step 1: Read conversation metadata from global DB
    print("Step 1: Reading conversation metadata from global DB...")
    
    global_conn = sqlite3.connect(str(GLOBAL_DB_PATH))
    global_cursor = global_conn.cursor()
    
    global_cursor.execute(
        "SELECT value FROM cursorDiskKV WHERE key = ?",
        (f"composerData:{conversation_id}",)
    )
    row = global_cursor.fetchone()
    
    if not row:
        print(f"ERROR: Conversation {conversation_id} not found in global DB!")
        global_conn.close()
        return
    
    try:
        conv_data = json.loads(row[0])
    except json.JSONDecodeError as e:
        print(f"ERROR: Could not parse conversation data: {e}")
        global_conn.close()
        return
    
    global_conn.close()
    
    # Extract fields for the head entry
    name = conv_data.get('name', conv_data.get('conversation', {}).get('name', 'Recovered Conversation'))
    last_updated = conv_data.get('lastUpdatedAt', conv_data.get('conversation', {}).get('lastUpdatedAt'))
    created_at = conv_data.get('createdAt', conv_data.get('conversation', {}).get('createdAt'))
    status = conv_data.get('status', conv_data.get('conversation', {}).get('status', 'completed'))
    unified_mode = conv_data.get('unifiedMode', conv_data.get('conversation', {}).get('unifiedMode'))
    force_mode = conv_data.get('forceMode', conv_data.get('conversation', {}).get('forceMode'))
    is_agentic = conv_data.get('isAgentic', conv_data.get('conversation', {}).get('isAgentic', False))
    subtitle = conv_data.get('subtitle', conv_data.get('conversation', {}).get('subtitle', ''))
    context_usage = conv_data.get('contextUsagePercent', conv_data.get('conversation', {}).get('contextUsagePercent', 0))
    
    print(f"  Found: {name}")
    print(f"  Status: {status}")
    print(f"  Is Agentic: {is_agentic}")
    print()
    
    # Step 2: Build the head entry for allComposers
    print("Step 2: Building sidebar entry...")
    
    head_entry = {
        'composerId': conversation_id,
        'name': name,
        'lastUpdatedAt': last_updated,
        'createdAt': created_at,
        'status': status,
        'subtitle': subtitle,
        'contextUsagePercent': context_usage,
        'isAgentic': is_agentic
    }
    
    # Add optional fields if present
    if unified_mode is not None:
        head_entry['unifiedMode'] = unified_mode
    if force_mode is not None:
        head_entry['forceMode'] = force_mode
    
    # Copy additional fields that might be needed
    for key in ['richText', 'textOnly', 'modelSelection', 'modelContext']:
        if key in conv_data:
            head_entry[key] = conv_data[key]
        elif 'conversation' in conv_data and key in conv_data['conversation']:
            head_entry[key] = conv_data['conversation'][key]
    
    print(f"  Entry built with {len(head_entry)} fields")
    print()
    
    # Step 3: Read and update workspace sidebar
    print("Step 3: Updating workspace sidebar index...")
    
    workspace_conn = sqlite3.connect(str(workspace_db))
    workspace_cursor = workspace_conn.cursor()
    
    workspace_cursor.execute("SELECT value FROM ItemTable WHERE key = 'composer.composerData'")
    row = workspace_cursor.fetchone()
    
    if row:
        sidebar_data = json.loads(row[0])
    else:
        # Create new sidebar structure if none exists
        sidebar_data = {
            'allComposers': [],
            'selectedComposerIds': [],
            'currentComposerId': None
        }
    
    all_composers = sidebar_data.get('allComposers', [])
    selected_ids = sidebar_data.get('selectedComposerIds', [])
    
    # Check if already present
    existing_ids = [c.get('composerId', c.get('id', '')) for c in all_composers]
    if conversation_id in existing_ids:
        print(f"  ⚠️ Conversation already exists in sidebar at index {existing_ids.index(conversation_id)}")
        print("  Removing old entry and re-adding at index 0...")
        idx = existing_ids.index(conversation_id)
        all_composers.pop(idx)
    
    # Insert at index 0 (top of sidebar)
    all_composers.insert(0, head_entry)
    
    # Add to selected if not present
    if conversation_id not in selected_ids:
        selected_ids.insert(0, conversation_id)
    
    # Set as current
    sidebar_data['allComposers'] = all_composers
    sidebar_data['selectedComposerIds'] = selected_ids
    sidebar_data['currentComposerId'] = conversation_id
    
    # Serialize with compact JSON (Cursor's format)
    new_value = json.dumps(sidebar_data, separators=(',', ':'))
    
    # Update the database
    if row:
        workspace_cursor.execute(
            "UPDATE ItemTable SET value = ? WHERE key = 'composer.composerData'",
            (new_value,)
        )
    else:
        workspace_cursor.execute(
            "INSERT INTO ItemTable (key, value) VALUES ('composer.composerData', ?)",
            (new_value,)
        )
    
    workspace_conn.commit()
    workspace_conn.close()
    
    print()
    print("=" * 80)
    print("✅ SUCCESS: Conversation restored to sidebar!")
    print("=" * 80)
    print()
    print(f"  Conversation: {name}")
    print(f"  ID: {conversation_id}")
    print(f"  Total conversations in sidebar: {len(all_composers)}")
    print()
    print("Next steps:")
    print("  1. Open Cursor")
    print("  2. Check the sidebar - your conversation should appear at the top")
    print("  3. If messages don't appear, run step6_fix_bubbles.py")

if __name__ == "__main__":
    main()
