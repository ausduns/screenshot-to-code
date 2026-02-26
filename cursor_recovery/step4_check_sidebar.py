#!/usr/bin/env python3
"""
STEP 4: Check Sidebar Index in Workspace Database
Reads composer.composerData from the workspace DB and reports:
- How many entries are in allComposers
- Whether a specific conversation ID is present or missing

Usage: python3 step4_check_sidebar.py <workspace_hash> <conversation_id>
"""

import sqlite3
import json
import sys
from pathlib import Path

WORKSPACE_STORAGE_PATH = Path.home() / "Library/Application Support/Cursor/User/workspaceStorage"

def main():
    print("=" * 80)
    print("CURSOR SIDEBAR INDEX CHECKER")
    print("=" * 80)
    print()
    
    if len(sys.argv) < 3:
        print("Usage: python3 step4_check_sidebar.py <workspace_hash> <conversation_id>")
        print()
        print("Example:")
        print("  python3 step4_check_sidebar.py abc123def456 conv-id-here")
        print()
        print("Get workspace_hash from step3_list_workspaces.py")
        print("Get conversation_id from step2_find_lost_conversation.py")
        return
    
    workspace_hash = sys.argv[1]
    conversation_id = sys.argv[2]
    
    workspace_db = WORKSPACE_STORAGE_PATH / workspace_hash / "state.vscdb"
    
    if not workspace_db.exists():
        print(f"ERROR: Workspace database not found at:")
        print(f"  {workspace_db}")
        return
    
    print(f"Workspace DB: {workspace_db}")
    print(f"Looking for conversation: {conversation_id}")
    print()
    
    # Connect to workspace database
    conn = sqlite3.connect(str(workspace_db))
    cursor = conn.cursor()
    
    # Query composer.composerData from ItemTable
    cursor.execute("SELECT value FROM ItemTable WHERE key = 'composer.composerData'")
    row = cursor.fetchone()
    
    if not row:
        print("ERROR: No composer.composerData found in workspace database.")
        print("The sidebar index may be empty or corrupted.")
        conn.close()
        return
    
    try:
        data = json.loads(row[0])
    except json.JSONDecodeError as e:
        print(f"ERROR: Could not parse sidebar data: {e}")
        conn.close()
        return
    
    all_composers = data.get('allComposers', [])
    selected_ids = data.get('selectedComposerIds', [])
    current_id = data.get('currentComposerId')
    
    print(f"Sidebar Index Status:")
    print(f"  Total conversations (allComposers): {len(all_composers)}")
    print(f"  Selected conversations: {len(selected_ids)}")
    print(f"  Current conversation ID: {current_id}")
    print()
    
    # Check if conversation is present
    found = False
    found_index = -1
    
    for i, composer in enumerate(all_composers):
        composer_id = composer.get('composerId', composer.get('id', ''))
        if composer_id == conversation_id:
            found = True
            found_index = i
            break
    
    print("-" * 80)
    
    if found:
        print(f"✅ FOUND: Conversation IS present in sidebar at index {found_index}")
        print()
        print("The conversation should be visible in your Cursor sidebar.")
        print("If it's not showing, try restarting Cursor.")
    else:
        print(f"❌ MISSING: Conversation is NOT in the sidebar index!")
        print()
        print("This confirms the conversation needs to be restored.")
        print("Proceed to step5_fix_sidebar.py after closing Cursor completely.")
    
    print()
    print("-" * 80)
    print("First 10 conversations in sidebar:")
    print("-" * 80)
    
    for i, composer in enumerate(all_composers[:10]):
        name = composer.get('name', 'Untitled')
        cid = composer.get('composerId', composer.get('id', 'Unknown'))
        print(f"  {i+1}. {name[:40]:<40} [{cid[:20]}...]")
    
    conn.close()

if __name__ == "__main__":
    main()
