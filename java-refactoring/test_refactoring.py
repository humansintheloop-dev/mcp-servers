#!/usr/bin/env python3
import os
import sys
import subprocess
import tempfile
import shutil
from pathlib import Path


def run_command(cmd, cwd=None):
    """Run a command and return success status, stdout, and stderr."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True
        )
        return True, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return False, e.stdout, e.stderr


def test_refactoring():
    """Test the Java class refactoring functionality."""
    print("Starting refactoring test...")
    
    # Get paths
    script_dir = Path(__file__).parent
    test_project_dir = script_dir / "test-project"
    refactor_script = "rename-class.sh"
    
    # Verify test project exists
    if not test_project_dir.exists():
        print(f"Error: Test project not found at {test_project_dir}")
        return False
    
    # Create temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_project = Path(temp_dir) / "test-project"
        
        # Copy test project to temp directory
        print(f"Copying test project to {temp_project}...")
        shutil.copytree(test_project_dir, temp_project)
        
        # Verify initial compilation
        print("Verifying initial compilation...")
        success, stdout, stderr = run_command(["./gradlew", "build"], cwd=temp_project)
        if not success:
            print("Initial compilation failed!")
            print(f"Stdout: {stdout}")
            print(f"Stderr: {stderr}")
            return False
        print("Initial compilation successful!")
        
        # Run refactoring
        print("Running refactoring: com.example.Foo -> com.example.Baz...")
        success, stdout, stderr = run_command(
            [str(refactor_script), "com.example.Foo", "com.example.Baz"],
            cwd=temp_project
        )
        if not success:
            print("Refactoring failed!")
            print(f"Stdout: {stdout}")
            print(f"Stderr: {stderr}")
            return False
        print("Refactoring completed!")
        print(f"Refactoring output: {stdout}")
        
        # Verify class files
        old_file = temp_project / "src/main/java/com/example/Foo.java"
        new_file = temp_project / "src/main/java/com/example/Baz.java"
        
        if old_file.exists():
            print(f"Error: Old file {old_file} still exists after refactoring!")
            return False
        
        if not new_file.exists():
            print(f"Error: New file {new_file} not found after refactoring!")
            return False
        
        print("File rename verified successfully!")
        
        # Check that Bar.java was updated
        bar_file = temp_project / "src/main/java/com/example/Bar.java"
        with open(bar_file, 'r') as f:
            bar_content = f.read()
        
        # Check for the class name Foo (not the variable name foo)
        import re
        if re.search(r'\bFoo\b', bar_content):
            print("Error: Bar.java still contains references to 'Foo' class!")
            print("Bar.java content:")
            print(bar_content)
            return False
        
        if "Baz" not in bar_content:
            print("Error: Bar.java doesn't contain references to 'Baz'!")
            print("Bar.java content:")
            print(bar_content)
            return False
        
        print("Bar.java references updated successfully!")
        
        # Clean and rebuild
        print("Cleaning and rebuilding project...")
        run_command(["./gradlew", "clean"], cwd=temp_project)
        success, stdout, stderr = run_command(["./gradlew", "build"], cwd=temp_project)
        if not success:
            print("Compilation failed after refactoring!")
            print(f"Stdout: {stdout}")
            print(f"Stderr: {stderr}")
            return False
        
        print("Project compiles successfully after refactoring!")
        
        # Run the application to verify it works
        print("Running the application...")
        success, stdout, stderr = run_command(["./gradlew", "run"], cwd=temp_project)
        if not success:
            print("Application failed to run!")
            print(f"Stdout: {stdout}")
            print(f"Stderr: {stderr}")
            return False
        
        print("Application runs successfully!")
        print(f"Application output: {stdout}")
        
        return True


if __name__ == "__main__":
    if test_refactoring():
        print("\n✅ All tests passed!")
        sys.exit(0)
    else:
        print("\n❌ Tests failed!")
        sys.exit(1)