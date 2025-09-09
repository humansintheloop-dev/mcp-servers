# MCP Servers Collection

[![Test MCP Servers](https://github.com/cer/mcp-refactoring/actions/workflows/test-mcp-servers.yml/badge.svg)](https://github.com/cer/mcp-refactoring/actions/workflows/test-mcp-servers.yml)

This repository contains multiple MCP (Model Context Protocol) servers for Claude Code.

## Available Servers

### 1. Java Refactoring Server (`java-refactoring/`)
A comprehensive MCP server for Java and Gradle project refactoring operations.

**Features:**
- Rename Java classes and update all references
- Move multiple Java classes to target packages  
- Rename Gradle subprojects/modules
- Find test classes in wrong packages
- Run Gradle tests with optional filtering

**Installation:**
```bash
cd java-refactoring
./install_mcp_server.sh
```

See [java-refactoring/README.md](java-refactoring/README.md) for detailed documentation.

### 2. Git Support Server (`git-support/`)
An MCP server providing Git version control operations.

**Features:**
- Commit staged changes with custom messages
- Handle initial commits and repository validation
- Automatic staging of modified files when needed

**Installation:**
```bash
cd git-support
./install_mcp_server.sh
```

See [git-support/README.md](git-support/README.md) for detailed documentation.

## Adding New Servers

To add a new MCP server to this collection:

1. Create a new subdirectory for your server
2. Implement your server following the MCP protocol
3. Add appropriate installation scripts
4. Update this README with your server's information

## Requirements

- Claude Code CLI installed and configured
- Python 3.8 or higher
- Git (for servers that use git operations)

## License

Each server may have its own license. Check the individual server directories for details.