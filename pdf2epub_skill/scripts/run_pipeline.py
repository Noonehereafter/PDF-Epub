#!/usr/bin/env python3
import sys
import os

# Add the root of the project to PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.pdf2epub.cli import main

if __name__ == "__main__":
    main()
