#!/usr/bin/env python3
"""
Save Manager - Cloud backup solution with Telegram integration.

A desktop application for backing up files and directories to Telegram.
Features include:
- Track multiple directories
- One-click backup to Telegram
- Automatic scheduled backups
- Backup history and restore
- Modern CustomTkinter GUI

Usage:
    python main.py

Requirements:
    - Python 3.9+
    - See requirements.txt for dependencies
"""

import sys
import os

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.main_window import main

if __name__ == "__main__":
    main()
