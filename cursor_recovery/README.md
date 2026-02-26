# Cursor Lost Chat Session Recovery Scripts

These scripts help recover lost chat sessions from Cursor's local SQLite databases on macOS.

## Prerequisites

- macOS with Cursor installed
- Python 3.8+ (comes pre-installed on macOS)
- The chat data must still exist in Cursor's global database

## Quick Start

1. **Download these scripts** to your Mac
2. **Close Cursor completely** (check Activity Monitor, quit all Cursor processes)
3. **Run the scripts in order** (see below)

## Script Usage

### Step 1: Backup (REQUIRED FIRST)

```bash
chmod +x step1_backup.sh
./step1_backup.sh
```

This backs up `state.vscdb`, `state.vscdb-wal`, and `state.vscdb-shm` to `~/Desktop/cursor_backup/`.

### Step 2: Find Lost Conversation

```bash
python3 step2_find_lost_conversation.py
```

Lists the 30 most recent conversations from the global database.
Highlights any containing "screenshot" or "code" in the name.
**Note the conversation ID** you want to recover.

### Step 3: List Workspaces

```bash
python3 step3_list_workspaces.py
```

Lists all workspace folders and their associated project paths.
**Note the workspace hash** for your project.

### Step 4: Check Sidebar Index

```bash
python3 step4_check_sidebar.py <workspace_hash> <conversation_id>
```

Verifies whether the conversation is missing from the sidebar index.

### Step 5: Restore to Sidebar (CURSOR MUST BE CLOSED!)

```bash
python3 step5_fix_sidebar.py <workspace_hash> <conversation_id>
```

⚠️ **CRITICAL**: Cursor must be completely closed before running this!

Adds the conversation to the sidebar index. After running:
1. Open Cursor
2. Check the sidebar - your conversation should be at the top

### Step 6: Fix Empty Messages (if needed)

If the conversation appears but shows no messages:

```bash
python3 step6_fix_bubbles.py <conversation_id>
```

⚠️ **CRITICAL**: Close Cursor again before running this!

## Troubleshooting

### "Database not found"
Verify Cursor is installed and the path is correct:
```bash
ls -la ~/Library/Application\ Support/Cursor/User/globalStorage/state.vscdb
```

### Changes don't persist
Cursor was likely still running. Check Activity Monitor for any "Cursor" processes and quit them all, then retry.

### Conversation still missing after restore
1. Restart Cursor completely
2. Check if the conversation ID is correct
3. Run step6_fix_bubbles.py if messages are empty

## How It Works

Cursor stores chat data in two locations:

1. **Global Database** (`~/Library/Application Support/Cursor/User/globalStorage/state.vscdb`)
   - Contains full conversation metadata and message content
   - Keys: `composerData:<conv-id>`, `bubbleId:<conv-id>:<msg-id>`

2. **Workspace Database** (`~/Library/Application Support/Cursor/User/workspaceStorage/<hash>/state.vscdb`)
   - Contains sidebar index (`composer.composerData` → `allComposers` array)
   - This is what controls what appears in your sidebar

When a conversation "disappears" from the sidebar, it's usually because:
- The `allComposers` array is missing the entry
- The data still exists in the global database

These scripts restore the link between the two.

## File Paths (macOS)

- Global DB: `~/Library/Application Support/Cursor/User/globalStorage/state.vscdb`
- Workspace Storage: `~/Library/Application Support/Cursor/User/workspaceStorage/`

## Safety Notes

- Always run Step 1 (backup) first
- Never modify databases while Cursor is running
- Scripts only INSERT/UPDATE, never DELETE data
- Test with a non-critical conversation first if unsure
