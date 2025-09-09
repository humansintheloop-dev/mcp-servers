#!/bin/bash
# run-python.sh - Wrapper script to run the Git Support MCP server with virtual environment

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Activate virtual environment and run the server
source "$SCRIPT_DIR/.venv/bin/activate"
exec python "$SCRIPT_DIR/server.py"