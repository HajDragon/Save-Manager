"""
Build script for creating executable using PyInstaller.
"""

import PyInstaller.__main__
import os
import sys
import shutil
from pathlib import Path

def clean_build_folders():
    """Remove previous build artifacts."""
    folders_to_clean = ['build', 'dist']
    for folder in folders_to_clean:
        if os.path.exists(folder):
            print(f"Cleaning {folder}/ directory...")
            shutil.rmtree(folder)

def build_exe():
    """Build the executable."""
    print("Building Save Manager executable...")
    
    # PyInstaller arguments
    args = [
        'main.py',
        '--name=SaveManager',
        '--onefile',
        '--windowed',
        '--hidden-import=telegram',
        '--hidden-import=telegram.ext',
        '--hidden-import=telegram.error',
        '--hidden-import=customtkinter',
        '--hidden-import=PIL',
        '--hidden-import=PIL._tkinter_finder',
        '--hidden-import=packaging',
        '--hidden-import=packaging.version',
        '--collect-all=customtkinter',
        '--noconfirm',
    ]
    
    PyInstaller.__main__.run(args)
    print("\n✅ Build complete! Executable located in 'dist/' folder")
    print(f"   📁 Location: {os.path.abspath('dist/SaveManager.exe')}")
    print(f"   💾 Size: {os.path.getsize('dist/SaveManager.exe') / (1024*1024):.1f} MB")

if __name__ == '__main__':
    clean_build_folders()
    build_exe()
