#!/usr/bin/env python3
"""Test server startup and imports"""

import sys

try:
    print("Testing imports...")
    from git import Repo
    print("✓ GitPython imported successfully")
    
    from mcp.server import Server, NotificationOptions
    print("✓ MCP server imports successful")
    
    import server
    print("✓ Server module imported successfully")
    
    # Test GitPython functionality
    import tempfile
    import os
    with tempfile.TemporaryDirectory() as tmpdir:
        repo = Repo.init(tmpdir)
        print("✓ GitPython can create repositories")
    
    print("\n✅ All imports and basic functionality work!")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit(1)