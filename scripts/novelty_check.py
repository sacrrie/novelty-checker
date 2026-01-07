#!/usr/bin/env python3
import sys
import os
import asyncio
from pathlib import Path

# Add lib to sys.path
# Script is in scripts/, lib is in lib/
current_dir = Path(__file__).resolve().parent
root_dir = current_dir.parent
lib_dir = root_dir / "lib"
sys.path.append(str(lib_dir))

from novelty_checker import main

if __name__ == "__main__":
    asyncio.run(main())
