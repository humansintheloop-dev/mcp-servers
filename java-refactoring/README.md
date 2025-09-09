# MCP Java Refactoring Server

An MCP server that provides a tool for refactoring Java classes using a shell script.

## Installation

1. Install the Python dependencies:
```bash
pip install -r requirements.txt
```

2. Ensure the following scripts from https://github.com/cer/openrewrite-recipes are in your PATH:
   - `rename-class.sh`
   - `move-classes.sh`
   - `rename-subproject.sh`

## Usage

### With Claude Code

To use these tools with Claude Code, you need to configure the MCP server in your Claude Code settings. 

1. **Locate your Claude Code configuration file:**
   - On macOS: `~/Library/Application Support/Claude/claude_code_settings.json`
   - On Linux: `~/.config/Claude/claude_code_settings.json`
   - On Windows: `%APPDATA%\Claude\claude_code_settings.json`

2. **Add the MCP server configuration:**

Edit the configuration file and add the following to the `mcpServers` section:

```json
{
  "mcpServers": {
    "java-refactoring": {
      "command": "python",
      "args": ["path/to/mcp-refactoring/java-refactoring/server.py"]
    }
  }
}
```

If you don't have a `claude_code_settings.json` file yet, create one with this complete structure:

```json
{
  "mcpServers": {
    "java-refactoring": {
      "command": "python",
      "args": ["path/to/mcp-refactoring/java-refactoring/server.py"]
    }
  }
}
```

3. **Restart Claude Code** for the changes to take effect.

4. **Verify the configuration:**
   - Run `claude mcp` in your terminal to see the list of configured MCP servers
   - Run `claude /doctor` to check for any configuration issues

### With Claude Desktop

Add the server to your Claude Desktop configuration:

```json
{
  "mcpServers": {
    "java-refactoring": {
      "command": "python",
      "args": ["path/to/mcp-refactoring/java-refactoring/server.py"]
    }
  }
}
```

### Available Tools

#### refactor_java

Renames a single Java class and updates all references.

Parameters:
- `gradle_root`: Root directory of the Gradle project
- `old_class_name`: Existing fully qualified class name (e.g., `com.example.OldClass`)
- `new_class_name`: New fully qualified class name (e.g., `com.example.NewClass`)

Example usage in Claude:
```
Use the refactor_java tool to rename com.example.MyOldClass to com.example.MyNewClass in the project at /path/to/my-gradle-project
```

#### move_java_classes

Moves multiple Java classes to a target package.

Parameters:
- `gradle_root`: Root directory of the Gradle project
- `target_package`: Target package name (e.g., `com.example.newpackage`)
- `class_names`: List of fully qualified class names to move

Example usage in Claude:
```
Use the move_java_classes tool to move com.example.oldpackage.Class1 and com.example.oldpackage.Class2 to com.example.newpackage in the project at /path/to/my-gradle-project
```

#### rename_gradle_subproject

Renames a Gradle subproject (module) and updates all references in settings.gradle and build files.

Parameters:
- `gradle_root`: Root directory of the Gradle project
- `old_subproject_name`: Current name of the subproject/module to rename
- `new_subproject_name`: New name for the subproject/module

Example usage in Claude:
```
Use the rename_gradle_subproject tool to rename the subproject "old-module" to "new-module" in the project at /path/to/my-gradle-project
```

#### run_gradle_tests

Runs Gradle tests with optional test filtering.

Parameters:
- `gradle_root`: Root directory of the Gradle project
- `test_task`: Name of the Gradle test task to run (e.g., `test`, `integrationTest`)
- `tests`: (Optional) List of test patterns to run (corresponds to the `--tests` option)

The tool returns:
- `SUCCESS` if all tests pass
- `FAILURE` if tests fail, along with the absolute paths to JUnit XML test result files

Example usage in Claude:
```
Use the run_gradle_tests tool to run the "test" task in the project at /path/to/my-gradle-project

Use the run_gradle_tests tool to run integration tests for com.example.MyClassTest in the project at /path/to/my-gradle-project with test_task "integrationTest" and tests ["com.example.MyClassTest"]
```

## Shell Script Interface

The server uses three refactoring shell scripts:

### rename-class.sh

Script name: `rename-class.sh` (must be in PATH)

```bash
./rename-class.sh <old_class_name> <new_class_name>
```

### move-classes.sh

Script name: `move-classes.sh` (must be in PATH)

```bash
./move-classes.sh <target_package> <class_name1> [<class_name2> ...]
```

### rename-subproject.sh

Script name: `rename-subproject.sh` (must be in PATH)

```bash
./rename-subproject.sh <old-subproject-name> <new-subproject-name>
```

All scripts:
- Must be run from the root directory of the Gradle project (the server handles this automatically)
- Should exit with code 0 on success
- Should exit with non-zero code on failure
- Output any relevant information to stdout
- Output error messages to stderr

## Troubleshooting

### MCP Server Not Available in Claude Code

If the Java refactoring tools aren't showing up in Claude Code:

1. **Check your configuration file exists:**
   ```bash
   # macOS
   ls ~/Library/Application\ Support/Claude/claude_code_settings.json
   
   # Linux
   ls ~/.config/Claude/claude_code_settings.json
   
   # Windows (in PowerShell)
   Test-Path "$env:APPDATA\Claude\claude_code_settings.json"
   ```

2. **Verify the server path is correct:**
   - Ensure the server.py path is correct in your configuration
   - Update the path in the configuration if you've moved the server

3. **Check Python is available:**
   ```bash
   which python
   python --version
   ```
   If `python` doesn't work, try `python3` and update the configuration accordingly.

4. **Verify dependencies are installed:**
   ```bash
   cd /path/to/mcp-refactoring
   pip list | grep mcp
   ```
   You should see `mcp` package listed. If not, run `pip install -r requirements.txt`

5. **Check Claude Code logs:**
   - Run `claude /doctor` to diagnose configuration issues
   - Check if there are any error messages about MCP servers

### Tools Not Working as Expected

If the tools are available but not functioning properly:

1. **Ensure shell scripts are executable:**
   ```bash
   # Ensure scripts are in PATH and executable
   chmod +x rename-class.sh
   chmod +x move-classes.sh
   chmod +x rename-subproject.sh
   ```

2. **Test the scripts manually:**
   ```bash
   cd /path/to/your/gradle-project
   rename-class.sh com.example.OldClass com.example.NewClass
   ```

3. **Check Gradle project requirements:**
   - The tools require a valid Gradle project with a `build.gradle` or `build.gradle.kts` file
   - Java source files should be in the standard Maven/Gradle directory structure

### Getting Help

For more information about MCP and Claude Code:
- MCP Documentation: https://docs.anthropic.com/en/docs/claude-code/mcp
- Claude Code Documentation: https://docs.anthropic.com/en/docs/claude-code
- Report issues: https://github.com/anthropics/claude-code/issues