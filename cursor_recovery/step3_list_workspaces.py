#!/usr/bin/env python3
"""
STEP 3: List All Cursor Workspaces
Prints workspace.json contents for each workspace folder to help identify
which workspace hash corresponds to your project.
"""

import json
import os
from pathlib import Path

WORKSPACE_STORAGE_PATH = Path.home() / "Library/Application Support/Cursor/User/workspaceStorage"

def main():
    print("=" * 80)
    print("CURSOR WORKSPACE LISTING")
    print("=" * 80)
    print()
    
    if not WORKSPACE_STORAGE_PATH.exists():
        print(f"ERROR: Workspace storage not found at:")
        print(f"  {WORKSPACE_STORAGE_PATH}")
        return
    
    print(f"Workspace Storage: {WORKSPACE_STORAGE_PATH}")
    print()
    
    # List all workspace folders
    workspace_folders = [f for f in WORKSPACE_STORAGE_PATH.iterdir() if f.is_dir()]
    
    print(f"Found {len(workspace_folders)} workspace folders")
    print()
    print("-" * 80)
    
    workspaces = []
    
    for folder in workspace_folders:
        workspace_json = folder / "workspace.json"
        state_db = folder / "state.vscdb"
        
        workspace_info = {
            'hash': folder.name,
            'path': str(folder),
            'has_db': state_db.exists()
        }
        
        if workspace_json.exists():
            try:
                with open(workspace_json, 'r') as f:
                    data = json.load(f)
                    workspace_info['folder'] = data.get('folder', 'Unknown')
                    workspace_info['raw'] = data
            except (json.JSONDecodeError, IOError) as e:
                workspace_info['folder'] = f"Error reading: {e}"
                workspace_info['raw'] = None
        else:
            workspace_info['folder'] = "No workspace.json"
            workspace_info['raw'] = None
        
        workspaces.append(workspace_info)
    
    # Sort by folder path for easier reading
    workspaces.sort(key=lambda x: x.get('folder', ''))
    
    # Print each workspace
    for i, ws in enumerate(workspaces, 1):
        print()
        print(f"{i:3}. Hash: {ws['hash']}")
        print(f"     Folder: {ws['folder']}")
        print(f"     Has state.vscdb: {'Yes' if ws['has_db'] else 'No'}")
        
        # Highlight screenshot-to-code workspaces
        folder_lower = ws.get('folder', '').lower()
        if 'screenshot' in folder_lower or 'screenshot-to-code' in folder_lower:
            print(f"     ⭐ LIKELY MATCH - screenshot-to-code project!")
    
    print()
    print("=" * 80)
    print("Find the workspace hash for your screenshot-to-code project above.")
    print("Then run step4_check_sidebar.py with that hash.")
    print("=" * 80)

if __name__ == "__main__":
    main()
