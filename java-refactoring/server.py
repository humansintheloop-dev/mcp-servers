#!/usr/bin/env python3
import asyncio
import subprocess
import os
import re
import tempfile
import time
from pathlib import Path
from typing import Any, List, Dict, Tuple, Optional
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types


server = Server("java-refactoring")


def find_gradle_projects(root_dir: str) -> List[Path]:
    """Find all Gradle projects (directories containing build.gradle or build.gradle.kts)."""
    root_path = Path(root_dir)
    gradle_projects = set()
    
    # Find all build.gradle and build.gradle.kts files
    for gradle_file in root_path.glob("**/build.gradle"):
        gradle_projects.add(gradle_file.parent)
    for gradle_file in root_path.glob("**/build.gradle.kts"):
        gradle_projects.add(gradle_file.parent)
    
    # Remove nested projects if a parent project contains them
    # This ensures we handle multi-module projects correctly
    projects_to_remove = set()
    for project in gradle_projects:
        for other_project in gradle_projects:
            if project != other_project and project.is_relative_to(other_project):
                # Keep the more specific (nested) project
                projects_to_remove.add(other_project)
    
    return sorted(list(gradle_projects - projects_to_remove))


def find_java_files_in_project(project_dir: Path, test_configurations: List[str]) -> Tuple[List[Path], List[Path]]:
    """Find all Java source files and test files in a specific Gradle project."""
    production_files = []
    test_files = []
    
    # Common source directories
    src_patterns = ['src/main/java', 'src/main/kotlin']
    test_patterns = []
    
    # Build test patterns from configurations
    for config in test_configurations:
        if config == "test":
            test_patterns.extend(['src/test/java', 'src/test/kotlin'])
        elif config == "integrationTest":
            test_patterns.extend(['src/integrationTest/java', 'src/integrationTest/kotlin',
                                'src/integration-test/java', 'src/integration-test/kotlin'])
        elif config == "endToEndTest":
            test_patterns.extend(['src/endToEndTest/java', 'src/endToEndTest/kotlin',
                                'src/end-to-end-test/java', 'src/end-to-end-test/kotlin',
                                'src/e2eTest/java', 'src/e2eTest/kotlin'])
    
    # Search for production files within this project only
    for pattern in src_patterns:
        src_dir = project_dir / pattern
        if src_dir.exists():
            for java_file in src_dir.glob("**/*.java"):
                production_files.append(java_file)
    
    # Search for test files within this project only
    for pattern in test_patterns:
        test_dir = project_dir / pattern
        if test_dir.exists():
            for java_file in test_dir.glob("**/*.java"):
                test_files.append(java_file)
    
    return production_files, test_files


def extract_class_info(file_path: Path) -> Tuple[str, str]:
    """Extract package and class name from a Java file."""
    content = file_path.read_text(encoding='utf-8')
    
    # Extract package
    package_match = re.search(r'^\s*package\s+([\w.]+)\s*;', content, re.MULTILINE)
    package = package_match.group(1) if package_match else ""
    
    # Extract class name - look for public class first, then any class
    class_match = re.search(r'^\s*public\s+(?:abstract\s+)?(?:final\s+)?class\s+(\w+)', content, re.MULTILINE)
    if not class_match:
        class_match = re.search(r'^\s*(?:abstract\s+)?(?:final\s+)?class\s+(\w+)', content, re.MULTILINE)
    
    class_name = class_match.group(1) if class_match else file_path.stem
    
    return package, class_name


def find_junit_test_results(gradle_root: Path, timestamp_file: Optional[Path] = None) -> List[Path]:
    """Find JUnit test result XML files newer than a timestamp file."""
    test_result_files = []
    
    # Common test result directories in Gradle projects
    result_patterns = [
        "**/build/test-results/**/TEST-*.xml",
        "**/build/reports/tests/**/TEST-*.xml"
    ]
    
    for pattern in result_patterns:
        for xml_file in gradle_root.glob(pattern):
            # If we have a timestamp file, only include files newer than it
            if timestamp_file and timestamp_file.exists():
                if xml_file.stat().st_mtime > timestamp_file.stat().st_mtime:
                    test_result_files.append(xml_file)
            else:
                test_result_files.append(xml_file)
    
    return test_result_files


def find_test_class_for_production(production_class: str, test_files: List[Tuple[Path, str, str]]) -> List[Tuple[Path, str, str]]:
    """Find test classes that might be testing the given production class."""
    class_name = production_class.split('.')[-1]
    matching_tests = []
    
    # Common test class naming patterns
    test_patterns = [
        f"{class_name}Test",
        f"{class_name}Tests",
        f"{class_name}IT",
        f"{class_name}IntegrationTest",
        f"{class_name}E2ETest",
        f"{class_name}EndToEndTest",
        f"Test{class_name}",
    ]
    
    for test_file, test_package, test_class in test_files:
        if test_class in test_patterns:
            matching_tests.append((test_file, test_package, test_class))
    
    return matching_tests


@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="refactor_java",
            description="Refactor a Java class by renaming it and updating all references",
            inputSchema={
                "type": "object",
                "properties": {
                    "gradle_root": {
                        "type": "string",
                        "description": "Root directory of the Gradle project"
                    },
                    "old_class_name": {
                        "type": "string",
                        "description": "Existing fully qualified class name (e.g., com.example.OldClass)"
                    },
                    "new_class_name": {
                        "type": "string",
                        "description": "New fully qualified class name (e.g., com.example.NewClass)"
                    }
                },
                "required": ["gradle_root", "old_class_name", "new_class_name"]
            }
        ),
        types.Tool(
            name="move_java_classes",
            description="Move multiple Java classes to a target package. If you have to move production classes and test classes pass all of them in one go to this tool",
            inputSchema={
                "type": "object",
                "properties": {
                    "gradle_root": {
                        "type": "string",
                        "description": "Root directory of the Gradle project"
                    },
                    "target_package": {
                        "type": "string",
                        "description": "Target package name (e.g., com.example.newpackage)"
                    },
                    "class_names": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        },
                        "description": "List of fully qualified class names to move (e.g., [\"com.example.oldpackage.Class1\", \"com.example.oldpackage.Class2\"])"
                    }
                },
                "required": ["gradle_root", "target_package", "class_names"]
            }
        ),
        types.Tool(
            name="rename_gradle_subproject",
            description="Rename a Gradle subproject (module) and update all references",
            inputSchema={
                "type": "object",
                "properties": {
                    "gradle_root": {
                        "type": "string",
                        "description": "Root directory of the Gradle project"
                    },
                    "old_subproject_name": {
                        "type": "string",
                        "description": "Current name of the subproject/module to rename"
                    },
                    "new_subproject_name": {
                        "type": "string",
                        "description": "New name for the subproject/module"
                    }
                },
                "required": ["gradle_root", "old_subproject_name", "new_subproject_name"]
            }
        ),
        types.Tool(
            name="find_mispackaged_tests",
            description="Find classes whose tests are not in the same package and suggest renames for move_java_classes",
            inputSchema={
                "type": "object",
                "properties": {
                    "gradle_root": {
                        "type": "string",
                        "description": "Root directory of the Gradle project"
                    },
                    "test_configurations": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        },
                        "description": "Gradle test configurations to check (default: [\"test\", \"integrationTest\", \"endToEndTest\"])",
                        "default": ["test", "integrationTest", "endToEndTest"]
                    }
                },
                "required": ["gradle_root"]
            }
        ),
        types.Tool(
            name="run_gradle_tests",
            description="Run Gradle tests with optional test filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "gradle_root": {
                        "type": "string",
                        "description": "Root directory of the Gradle project"
                    },
                    "test_task": {
                        "type": "string",
                        "description": "Name of the Gradle test task to run (e.g., 'test', 'integrationTest')"
                    },
                    "tests": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        },
                        "description": "Optional list of test patterns to run (corresponds to --tests option)"
                    }
                },
                "required": ["gradle_root", "test_task"]
            }
        )
    ]


@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict[str, Any]
) -> list[types.TextContent]:
    # All tools use gradle_root
    gradle_root = arguments["gradle_root"]
    
    # Validate gradle_root exists
    if not os.path.isdir(gradle_root):
        return [types.TextContent(
            type="text",
            text=f"Error: Gradle root directory '{gradle_root}' does not exist"
        )]
    
    if name == "refactor_java":
        old_class_name = arguments["old_class_name"]
        new_class_name = arguments["new_class_name"]
        
        try:
            # Execute the shell script from the gradle root directory
            result = subprocess.run(
                ["rename-class.sh", old_class_name, new_class_name],
                capture_output=True,
                text=True,
                check=True,
                cwd=gradle_root
            )
            
            return [types.TextContent(
                type="text",
                text=f"Refactoring successful!\n\nOutput:\n{result.stdout}"
            )]
            
        except subprocess.CalledProcessError as e:
            error_msg = f"Refactoring failed with exit code {e.returncode}\n"
            if e.stdout:
                error_msg += f"\nStdout:\n{e.stdout}"
            if e.stderr:
                error_msg += f"\nStderr:\n{e.stderr}"
            
            return [types.TextContent(
                type="text",
                text=error_msg
            )]
        except Exception as e:
            return [types.TextContent(
                type="text",
                text=f"Error executing refactoring script: {str(e)}"
            )]
    
    elif name == "move_java_classes":
        target_package = arguments["target_package"]
        class_names = arguments["class_names"]
        
        if not class_names:
            return [types.TextContent(
                type="text",
                text="Error: No class names provided to move"
            )]
        
        try:
            # Execute the shell script from the gradle root directory
            # First argument is target package, followed by all class names
            result = subprocess.run(
                ["move-classes.sh", target_package] + class_names,
                capture_output=True,
                text=True,
                check=True,
                cwd=gradle_root
            )
            
            return [types.TextContent(
                type="text",
                text=f"Move classes successful!\n\nOutput:\n{result.stdout}"
            )]
            
        except subprocess.CalledProcessError as e:
            error_msg = f"Move classes failed with exit code {e.returncode}\n"
            if e.stdout:
                error_msg += f"\nStdout:\n{e.stdout}"
            if e.stderr:
                error_msg += f"\nStderr:\n{e.stderr}"
            
            return [types.TextContent(
                type="text",
                text=error_msg
            )]
        except Exception as e:
            return [types.TextContent(
                type="text",
                text=f"Error executing move classes script: {str(e)}"
            )]
    
    elif name == "rename_gradle_subproject":
        old_subproject_name = arguments["old_subproject_name"]
        new_subproject_name = arguments["new_subproject_name"]
        
        try:
            # Execute the shell script from the gradle root directory
            result = subprocess.run(
                ["rename-subproject.sh", old_subproject_name, new_subproject_name],
                capture_output=True,
                text=True,
                check=True,
                cwd=gradle_root
            )
            
            return [types.TextContent(
                type="text",
                text=f"Subproject rename successful!\n\nOutput:\n{result.stdout}"
            )]
            
        except subprocess.CalledProcessError as e:
            error_msg = f"Subproject rename failed with exit code {e.returncode}\n"
            if e.stdout:
                error_msg += f"\nStdout:\n{e.stdout}"
            if e.stderr:
                error_msg += f"\nStderr:\n{e.stderr}"
            
            return [types.TextContent(
                type="text",
                text=error_msg
            )]
        except Exception as e:
            return [types.TextContent(
                type="text",
                text=f"Error executing rename subproject script: {str(e)}"
            )]
    
    elif name == "run_gradle_tests":
        test_task = arguments["test_task"]
        tests = arguments.get("tests", [])
        
        try:
            gradle_root_path = Path(gradle_root)
            
            # Create a temporary file to track test execution time
            with tempfile.NamedTemporaryFile(delete=False, suffix=".timestamp") as tmp_file:
                timestamp_file = Path(tmp_file.name)
            
            # Touch the timestamp file to set its modification time
            timestamp_file.touch()
            time.sleep(0.1)  # Small delay to ensure filesystem has updated
            
            # Build the gradlew command
            gradlew_path = gradle_root_path / "gradlew"
            if not gradlew_path.exists():
                # Try Windows version
                gradlew_path = gradle_root_path / "gradlew.bat"
                if not gradlew_path.exists():
                    return [types.TextContent(
                        type="text",
                        text="Error: No gradlew or gradlew.bat found in the Gradle root directory"
                    )]
            
            # Build command
            cmd = [str(gradlew_path), test_task]
            
            # Add test filters if specified
            for test_pattern in tests:
                cmd.extend(["--tests", test_pattern])
            
            # Execute the Gradle test command
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=gradle_root
            )
            
            # Check if tests passed or failed
            if result.returncode == 0:
                # Clean up timestamp file
                timestamp_file.unlink(missing_ok=True)
                
                return [types.TextContent(
                    type="text",
                    text=f"SUCCESS: All tests passed\n\nCommand executed: {' '.join(cmd)}\n\nOutput:\n{result.stdout}"
                )]
            else:
                # Find test result XML files created after our timestamp
                test_result_files = find_junit_test_results(gradle_root_path, timestamp_file)
                
                # Clean up timestamp file
                timestamp_file.unlink(missing_ok=True)
                
                # Format the failure response
                failure_msg = f"FAILURE: Tests failed with exit code {result.returncode}\n\n"
                failure_msg += f"Command executed: {' '.join(cmd)}\n\n"
                
                if test_result_files:
                    failure_msg += "JUnit test result files:\n"
                    for xml_file in test_result_files:
                        failure_msg += f"  - {xml_file.absolute()}\n"
                else:
                    failure_msg += "No JUnit test result XML files found.\n"
                
                failure_msg += f"\nStdout:\n{result.stdout}"
                
                if result.stderr:
                    failure_msg += f"\n\nStderr:\n{result.stderr}"
                
                return [types.TextContent(
                    type="text",
                    text=failure_msg
                )]
                
        except Exception as e:
            # Clean up timestamp file if it exists
            if 'timestamp_file' in locals():
                timestamp_file.unlink(missing_ok=True)
            
            return [types.TextContent(
                type="text",
                text=f"Error running Gradle tests: {str(e)}"
            )]
    
    elif name == "find_mispackaged_tests":
        test_configurations = arguments.get("test_configurations", ["test", "integrationTest", "endToEndTest"])
        
        try:
            # Find all Gradle projects
            gradle_projects = find_gradle_projects(gradle_root)
            
            if not gradle_projects:
                # If no Gradle projects found, treat the root as a single project
                gradle_projects = [Path(gradle_root)]
            
            all_mispackaged_tests = []
            
            # Process each Gradle project separately
            for project_dir in gradle_projects:
                # Find Java files in this project
                production_files, test_files = find_java_files_in_project(project_dir, test_configurations)
                
                # Extract class information
                production_classes = []
                test_classes = []
                
                for file_path in production_files:
                    try:
                        package, class_name = extract_class_info(file_path)
                        if package and class_name:
                            full_name = f"{package}.{class_name}"
                            production_classes.append((file_path, package, class_name, full_name))
                    except Exception as e:
                        # Skip files that can't be parsed
                        continue
                
                for file_path in test_files:
                    try:
                        package, class_name = extract_class_info(file_path)
                        if package and class_name:
                            test_classes.append((file_path, package, class_name))
                    except Exception as e:
                        # Skip files that can't be parsed
                        continue
                
                # Find mispackaged tests within this project
                for prod_file, prod_package, prod_class_name, prod_full_name in production_classes:
                    matching_tests = find_test_class_for_production(prod_full_name, test_classes)
                    
                    for test_file, test_package, test_class_name in matching_tests:
                        if test_package != prod_package:
                            test_full_name = f"{test_package}.{test_class_name}"
                            suggested_name = f"{prod_package}.{test_class_name}"
                            all_mispackaged_tests.append({
                                "production_class": prod_full_name,
                                "test_class": test_full_name,
                                "test_file": str(test_file),
                                "current_package": test_package,
                                "expected_package": prod_package,
                                "suggested_rename": suggested_name,
                                "project": str(project_dir.relative_to(gradle_root))
                            })
            
            # Format output
            if not all_mispackaged_tests:
                return [types.TextContent(
                    type="text",
                    text="No mispackaged tests found. All test classes are in the same package as their corresponding production classes."
                )]
            
            # Generate output with suggested move_java_classes commands
            output = f"Found {len(all_mispackaged_tests)} mispackaged test(s):\n\n"
            
            # Group by project and then by expected package
            tests_by_project_and_package = {}
            for test in all_mispackaged_tests:
                project = test["project"]
                target_pkg = test["expected_package"]
                
                if project not in tests_by_project_and_package:
                    tests_by_project_and_package[project] = {}
                if target_pkg not in tests_by_project_and_package[project]:
                    tests_by_project_and_package[project][target_pkg] = []
                
                tests_by_project_and_package[project][target_pkg].append(test["test_class"])
            
            # Generate individual test details
            current_project = None
            for i, test in enumerate(all_mispackaged_tests, 1):
                if test["project"] != current_project:
                    current_project = test["project"]
                    output += f"\n## Project: {current_project}\n\n"
                
                output += f"{i}. Test: {test['test_class']}\n"
                output += f"   Production class: {test['production_class']}\n"
                output += f"   Current package: {test['current_package']}\n"
                output += f"   Expected package: {test['expected_package']}\n"
                output += f"   File: {test['test_file']}\n\n"
            
            # Generate move_java_classes commands
            output += "\nSuggested move_java_classes commands:\n\n"
            
            for project, packages in tests_by_project_and_package.items():
                if project != ".":
                    output += f"## Project: {project}\n\n"
                
                for target_package, class_names in packages.items():
                    output += f"# Move tests to package {target_package}:\n"
                    output += "{\n"
                    output += f'  "gradle_root": "{gradle_root}",\n'
                    output += f'  "target_package": "{target_package}",\n'
                    output += '  "class_names": [\n'
                    for i, class_name in enumerate(class_names):
                        comma = "," if i < len(class_names) - 1 else ""
                        output += f'    "{class_name}"{comma}\n'
                    output += '  ]\n'
                    output += '}\n\n'
            
            return [types.TextContent(
                type="text",
                text=output
            )]
            
        except Exception as e:
            return [types.TextContent(
                type="text",
                text=f"Error finding mispackaged tests: {str(e)}"
            )]
    
    else:
        raise ValueError(f"Unknown tool: {name}")


async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="java-refactoring",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())