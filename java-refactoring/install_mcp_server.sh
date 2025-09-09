#!/bin/bash

# install_mcp_server.sh - Install the Java Refactoring MCP Server for Claude Code
# This script configures Claude Code to use the MCP server defined in this repository

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Java Refactoring MCP Server Installation for Claude Code${NC}"
echo "========================================================"
echo

# Get the absolute path of the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Check if server.py exists
if [ ! -f "$SCRIPT_DIR/server.py" ]; then
    echo -e "${RED}Error: server.py not found in $SCRIPT_DIR${NC}"
    exit 1
fi

# Check if claude command exists
if ! command -v claude &> /dev/null; then
    echo -e "${RED}Error: 'claude' command not found. Please ensure Claude Code is installed.${NC}"
    exit 1
fi

# Check if virtual environment exists, create if not
if [ ! -d "$SCRIPT_DIR/.venv" ]; then
    echo -e "${YELLOW}Creating Python virtual environment...${NC}"
    python3 -m venv "$SCRIPT_DIR/.venv"
fi

# Install dependencies
echo -e "${YELLOW}Installing Python dependencies...${NC}"
source "$SCRIPT_DIR/.venv/bin/activate"
pip install --quiet --upgrade pip
pip install --quiet -r "$SCRIPT_DIR/requirements.txt"
deactivate

# Check if java-refactoring server is already configured
echo -e "${YELLOW}Checking existing MCP servers...${NC}"
if claude mcp get java-refactoring &>/dev/null; then
    echo -e "${YELLOW}Removing existing java-refactoring server...${NC}"
    claude mcp remove java-refactoring
fi

# Make run-python.sh executable
chmod +x "$SCRIPT_DIR/run-python.sh"

# Add the MCP server using claude mcp add with the run-python.sh wrapper
echo -e "${YELLOW}Adding java-refactoring MCP server to Claude Code...${NC}"
claude mcp add java-refactoring "$SCRIPT_DIR/run-python.sh"

echo
echo -e "${GREEN}✅ Installation complete!${NC}"
echo
echo "The Java Refactoring MCP server has been configured for Claude Code."
echo
echo "Server details:"
echo "  - Name: java-refactoring"
echo "  - Path: $SCRIPT_DIR/server.py"
echo
echo "Available tools:"
echo "  - refactor_java: Rename Java classes and update references"
echo "  - move_java_classes: Move multiple Java classes to a target package"
echo "  - rename_gradle_subproject: Rename Gradle subprojects/modules"
echo "  - find_mispackaged_tests: Find test classes in wrong packages"
echo "  - run_gradle_tests: Run Gradle tests with optional filtering"
echo
echo -e "${YELLOW}⚠️  Please restart Claude Code for the changes to take effect.${NC}"
echo
echo "To use the MCP server in Claude Code:"
echo "1. Restart Claude Code"
echo "2. The tools will be available automatically in your conversations"
echo