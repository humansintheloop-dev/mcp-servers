#!/usr/bin/env python3
"""
Automated test that runs Claude CLI as a subprocess to test MCP tool invocation.
This test simulates what a user would do when using Claude Code with the MCP server.
"""

import subprocess
import tempfile
import json
import time
from pathlib import Path
from git import Repo
import sys

def run_claude_command(prompt, cwd=None, timeout=30):
    """Run a claude command and return the output."""
    # Use --print flag for non-interactive output
    # Explicitly allow the MCP tool for testing
    cmd = [
        "claude", "--print",
        "--allowed-tools", "mcp__git-support__commit_changes"
    ]
    
    print(f"   Running claude command via stdin...")
    
    try:
        result = subprocess.run(
            cmd,
            input=prompt,  # Send prompt via stdin
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=timeout
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return None, f"Command timed out after {timeout}s", 1
    except Exception as e:
        return None, str(e), 1

def test_commit_tool_via_claude():
    """Test the commit_changes tool by invoking it through Claude CLI."""
    
    print("=" * 60)
    print("Testing Git Support MCP commit_changes tool via Claude CLI")
    print("=" * 60)
    
    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"\n1. Setting up test repository in: {tmpdir}")
        
        # Initialize a git repository
        repo = Repo.init(tmpdir)
        
        # Configure git user
        with repo.config_writer() as config:
            config.set_value("user", "name", "Test User")
            config.set_value("user", "email", "test@example.com")
        
        # Create a test file
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("Hello from automated test!")
        
        # Stage the file
        repo.index.add([str(test_file)])
        print("   ✓ Created and staged test.txt")
        
        # Check that MCP server is configured
        print("\n2. Checking MCP server configuration...")
        
        # Use claude mcp list to check configuration
        result = subprocess.run(
            ["claude", "mcp", "list"],
            capture_output=True,
            text=True
        )
        
        if "git-support" not in result.stdout:
            print("   ⚠️  Warning: git-support server may not be configured")
            if result.stdout:
                print(f"   Available servers: {result.stdout.strip()}")
        else:
            print("   ✓ git-support server is configured")
        
        # Test 1: Use Claude to commit changes
        print("\n3. Testing commit via Claude CLI...")
        
        prompt = f'''Use the git-support MCP server's commit_changes tool to commit the staged changes in the directory "{tmpdir}" with the message "Automated test commit".

Just run the tool and tell me if it succeeded. Be concise.'''
        
        print("   Sending prompt to Claude...")
        # Run claude from the MCP server directory to ensure it can access the local MCP config
        import os
        script_dir = os.path.dirname(os.path.abspath(__file__))
        stdout, stderr, code = run_claude_command(prompt, cwd=script_dir, timeout=60)
        
        if code != 0:
            print(f"   ❌ Claude command failed with code {code}")
            if stderr:
                print(f"   Error: {stderr}")
            return False
        
        # Check if commit was successful
        if stdout:
            print("   Claude's response:")
            print("   " + "\n   ".join(stdout.split("\n")[:10]))  # First 10 lines
            
            # Verify the commit was actually created
            commits = list(repo.iter_commits())
            if len(commits) > 0:
                print(f"\n   ✅ Commit was created successfully!")
                print(f"   Commit message: {commits[0].message}")
                print(f"   Commit SHA: {commits[0].hexsha[:7]}")
                return True
            else:
                print("   ❌ No commit was created")
                return False
        else:
            print("   ❌ No output from Claude")
            return False

def test_invalid_directory_via_claude():
    """Test error handling when providing an invalid directory."""
    
    print("\n" + "=" * 60)
    print("Testing error handling via Claude CLI")
    print("=" * 60)
    
    print("\n1. Testing with non-existent directory...")
    
    prompt = '''Use the git-support MCP server's commit_changes tool to commit changes in the directory "/this/does/not/exist" with the message "Test commit".

Just tell me what error you get. Be concise.'''
    
    stdout, stderr, code = run_claude_command(prompt)
    
    if stdout and ("error" in stdout.lower() or "does not exist" in stdout.lower()):
        print("   ✓ Error was properly handled")
        print("   Claude's response:")
        print("   " + "\n   ".join(stdout.split("\n")[:5]))
        return True
    else:
        print("   ❌ Error was not properly communicated")
        if stdout:
            print(f"   Output: {stdout[:200]}")
        return False

def main():
    """Run all tests."""
    
    print("\n" + "🧪 " * 20)
    print("AUTOMATED CLAUDE MCP INTEGRATION TEST")
    print("🧪 " * 20)
    
    # Check if claude command is available
    try:
        result = subprocess.run(["claude", "--version"], capture_output=True, text=True)
        if result.returncode != 0:
            print("\n❌ Error: 'claude' command not found or not working")
            print("Please ensure Claude Code CLI is installed and in PATH")
            return 1
        print(f"\n✓ Claude CLI is available: {result.stdout.strip()}")
    except FileNotFoundError:
        print("\n❌ Error: 'claude' command not found")
        print("Please ensure Claude Code CLI is installed and in PATH")
        return 1
    
    # Run tests
    results = []
    
    try:
        results.append(("Commit via Claude", test_commit_tool_via_claude()))
        results.append(("Error handling", test_invalid_directory_via_claude()))
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        return 1
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())