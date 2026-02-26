#!/bin/bash
# STEP 1: Backup Cursor global database files
# Run this FIRST before any recovery attempts

GLOBAL_DB_DIR="$HOME/Library/Application Support/Cursor/User/globalStorage"
BACKUP_DIR="$HOME/Desktop/cursor_backup"

echo "=== Cursor Database Backup Script ==="
echo ""

# Create backup directory
mkdir -p "$BACKUP_DIR"
echo "Created backup directory: $BACKUP_DIR"

# Check if source files exist
if [ ! -f "$GLOBAL_DB_DIR/state.vscdb" ]; then
    echo "ERROR: Global database not found at:"
    echo "  $GLOBAL_DB_DIR/state.vscdb"
    echo ""
    echo "Please verify Cursor is installed and has been used."
    exit 1
fi

# Backup all database files
echo ""
echo "Backing up database files..."

for file in state.vscdb state.vscdb-wal state.vscdb-shm; do
    src="$GLOBAL_DB_DIR/$file"
    dst="$BACKUP_DIR/$file.backup"
    if [ -f "$src" ]; then
        cp "$src" "$dst"
        echo "  ✓ Backed up: $file ($(du -h "$src" | cut -f1))"
    else
        echo "  - Skipped: $file (not present)"
    fi
done

echo ""
echo "=== Backup Complete ==="
echo "Backup location: $BACKUP_DIR"
echo ""
ls -la "$BACKUP_DIR"
