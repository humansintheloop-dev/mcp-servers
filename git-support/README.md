# Git Support MCP Server

An MCP (Model Context Protocol) server that provides Git version control operations for Claude Code.

## Features

### Available Tools

#### `commit_changes`
Commits staged changes in a Git repository.

**Parameters:**
- `root_directory` (string, required): Root directory of the Git repository
- `commit_message` (string, required): Commit message describing the changes

**Features:**
- Automatically detects and commits staged changes
- Handles initial commits (when no HEAD exists)
- If no changes are staged, automatically stages all modified files
- Provides detailed commit information including SHA, author, date, and files changed
- Validates repository existence and status

## Installation

### Prerequisites
- Python 3.10 or higher
- Git installed and configured
- Claude Code CLI installed

### Quick Install

Run the installation script:
```bash
./install_mcp_server.sh
```

This will:
1. Create a Python virtual environment
2. Install required dependencies
3. Configure the MCP server with Claude Code
4. Make the server available for use

### Manual Installation

1. Create a virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Register with Claude Code:
```bash
claude mcp add git-support ./run-python.sh
```

## Usage

Once installed, the Git tools will be available in Claude Code conversations. Simply ask Claude to commit changes, and it will use the appropriate tool.

### Examples

```
"Commit the staged changes with message 'Add new feature'"
"Create a commit for all changes in /path/to/repo"
"Commit these modifications with a descriptive message"
```

## Testing

To test the server manually:

```bash
# Activate the virtual environment
source .venv/bin/activate

# Run the server
python server.py
```

## Dependencies

- `mcp>=0.9.0` - Model Context Protocol implementation
- `GitPython>=3.1.0` - Python Git library for repository operations

## Development

To add new Git-related tools:

1. Add the tool definition in the `handle_list_tools()` function
2. Implement the tool logic in the `handle_call_tool()` function
3. Update this README with the new tool documentation

## License

[Same as parent repository]