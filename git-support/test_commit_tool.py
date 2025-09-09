#!/usr/bin/env python3
"""Comprehensive test for the commit_changes tool"""

import asyncio
from server import handle_call_tool
import mcp.types as types
import tempfile
from pathlib import Path
from git import Repo

async def test_initial_commit():
    """Test commit_changes tool with an initial commit (no HEAD)"""
    print("Test 1: Initial commit (no HEAD)")
    print("-" * 40)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Initialize a git repository
        repo = Repo.init(tmpdir)
        
        # Configure git user for the test
        repo.config_writer().set_value("user", "name", "Test User").release()
        repo.config_writer().set_value("user", "email", "test@example.com").release()
        
        # Create a test file
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("Initial content")
        
        # Stage the file
        repo.index.add([str(test_file)])
        
        # Test the commit_changes tool
        result = await handle_call_tool(
            "commit_changes",
            {
                "root_directory": tmpdir,
                "commit_message": "Initial commit"
            }
        )
        
        # Check result
        if result and len(result) > 0:
            text = result[0].text
            if "Commit successful!" in text and "new file: test.txt" in text:
                print("✅ Initial commit successful")
                return True
            else:
                print(f"❌ Unexpected result: {text}")
                return False
        else:
            print("❌ No result returned")
            return False

async def test_subsequent_commit():
    """Test commit_changes tool with a subsequent commit"""
    print("\nTest 2: Subsequent commit")
    print("-" * 40)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Initialize a git repository
        repo = Repo.init(tmpdir)
        
        # Configure git user
        repo.config_writer().set_value("user", "name", "Test User").release()
        repo.config_writer().set_value("user", "email", "test@example.com").release()
        
        # Create and commit initial file
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("Initial content")
        repo.index.add([str(test_file)])
        repo.index.commit("Initial commit")
        
        # Modify the file
        test_file.write_text("Modified content")
        repo.index.add([str(test_file)])
        
        # Test the commit_changes tool
        result = await handle_call_tool(
            "commit_changes",
            {
                "root_directory": tmpdir,
                "commit_message": "Updated test file"
            }
        )
        
        # Check result
        if result and len(result) > 0:
            text = result[0].text
            if "Commit successful!" in text and "modified: test.txt" in text:
                print("✅ Subsequent commit successful")
                return True
            else:
                print(f"❌ Unexpected result: {text}")
                return False
        else:
            print("❌ No result returned")
            return False

async def test_no_changes():
    """Test commit_changes tool when there are no changes to commit"""
    print("\nTest 3: No changes to commit")
    print("-" * 40)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Initialize a git repository
        repo = Repo.init(tmpdir)
        
        # Configure git user
        repo.config_writer().set_value("user", "name", "Test User").release()
        repo.config_writer().set_value("user", "email", "test@example.com").release()
        
        # Create and commit a file
        test_file = Path(tmpdir) / "test.txt"
        test_file.write_text("Initial content")
        repo.index.add([str(test_file)])
        repo.index.commit("Initial commit")
        
        # Try to commit with no changes
        result = await handle_call_tool(
            "commit_changes",
            {
                "root_directory": tmpdir,
                "commit_message": "Nothing to commit"
            }
        )
        
        # Check result
        if result and len(result) > 0:
            text = result[0].text
            if "No changes to commit" in text or "Working directory is clean" in text:
                print("✅ Correctly detected no changes")
                return True
            else:
                print(f"❌ Unexpected result: {text}")
                return False
        else:
            print("❌ No result returned")
            return False

async def test_invalid_directory():
    """Test commit_changes tool with an invalid directory"""
    print("\nTest 4: Invalid directory")
    print("-" * 40)
    
    # Test with non-existent directory
    result = await handle_call_tool(
        "commit_changes",
        {
            "root_directory": "/non/existent/directory",
            "commit_message": "Test commit"
        }
    )
    
    # Check result
    if result and len(result) > 0:
        text = result[0].text
        if "Error" in text and "does not exist" in text:
            print("✅ Correctly handled invalid directory")
            return True
        else:
            print(f"❌ Unexpected result: {text}")
            return False
    else:
        print("❌ No result returned")
        return False

async def run_all_tests():
    """Run all test cases"""
    print("=" * 50)
    print("Running commit_changes tool tests")
    print("=" * 50)
    
    results = []
    results.append(await test_initial_commit())
    results.append(await test_subsequent_commit())
    results.append(await test_no_changes())
    results.append(await test_invalid_directory())
    
    print("\n" + "=" * 50)
    print("Test Results Summary")
    print("=" * 50)
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"✅ All {total} tests passed!")
    else:
        print(f"⚠️  {passed}/{total} tests passed")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(run_all_tests())