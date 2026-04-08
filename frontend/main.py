#!/usr/bin/env python3
"""
File System Simulator - Main Entry Point
A modern file system simulator with C backend and Python GUI.
"""

import os
import sys

# Add project root and current directory to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from frontend.controller import FileSystemController
from frontend.gui import FileSystemGUI


def main():
    """Main entry point"""
    print("=" * 50)
    print("File System Simulator")
    print("=" * 50)
    
    # Initialize controller
    disk_path = os.path.join(os.path.dirname(__file__), "..", "disk.bin")
    controller = FileSystemController(disk_path)
    
    if not controller.is_loaded():
        print("\nERROR: Could not initialize backend!")
        input("\nPress Enter to exit...")
        sys.exit(1)
    
    print("Python backend loaded successfully!")
    
    # Check if disk exists, if not, format it
    disk_full_path = os.path.abspath(disk_path)
    if not os.path.exists(disk_full_path):
        print(f"\nNo disk found at: {disk_full_path}")
        print("Formatting new disk...")
        if controller.format():
            print("Disk formatted successfully!")
        else:
            print(f"Format failed: {controller.get_error()}")
            input("\nPress Enter to exit...")
            sys.exit(1)
    
    # Mount the filesystem
    print("\nMounting filesystem...")
    if controller.mount():
        print("Filesystem mounted successfully!")
    else:
        print(f"Mount failed: {controller.get_error()}")
        input("\nPress Enter to exit...")
        sys.exit(1)
    
    # Start GUI
    print("\nStarting GUI...")
    gui = FileSystemGUI(controller)
    gui.run()


if __name__ == "__main__":
    main()