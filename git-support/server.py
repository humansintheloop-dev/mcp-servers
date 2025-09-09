#!/usr/bin/env python3
"""
Git Support MCP Server

An MCP server that provides Git-related tools for version control operations.
"""

import asyncio
import os
from typing import Any
from git import Repo
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

# Initialize the MCP server
server = Server("git-support")

@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """List all available Git tools."""
    return [
        types.Tool(
            name="commit_changes",
            description="Commit staged changes in a Git repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "root_directory": {
                        "type": "string",
                        "description": "Root directory of the Git repository"
                    },
                    "commit_message": {
                        "type": "string",
                        "description": "Commit message describing the changes"
                    }
                },
                "required": ["root_directory", "commit_message"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict[str, Any] | None
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    """Handle tool execution requests."""
    
    if not arguments:
        raise ValueError("No arguments provided")
    
    if name == "commit_changes":
        root_directory = arguments.get("root_directory")
        commit_message = arguments.get("commit_message")
        
        if not root_directory:
            raise ValueError("root_directory is required")
        if not commit_message:
            raise ValueError("commit_message is required")
        
        # Validate the directory exists
        if not os.path.exists(root_directory):
            return [types.TextContent(
                type="text",
                text=f"Error: Directory '{root_directory}' does not exist"
            )]
        
        try:
            repo = Repo(root_directory, search_parent_directories=True)
            
            # Check if the repository is valid
            if repo.bare:
                return [types.TextContent(
                    type="text",
                    text="Error: The specified directory is a bare repository"
                )]
            
            # Check if there are staged changes
            staged_changes = []
            
            # Handle initial commit case (no HEAD yet)
            is_initial_commit = False
            try:
                # Try to access HEAD - will fail if no commits exist
                _ = repo.head.commit
                
                # Normal case - we have commits
                staged_files = repo.index.diff("HEAD")
                
                # Get modified files
                for item in staged_files:
                    staged_changes.append(f"modified: {item.a_path}")
                
                # Get newly added files
                for item in repo.index.diff(None):
                    if item.change_type == 'A':
                        staged_changes.append(f"new file: {item.a_path}")
                
                # Check if there's nothing to commit
                if not staged_changes and not repo.untracked_files:
                    if not repo.is_dirty():
                        return [types.TextContent(
                            type="text",
                            text="No changes to commit. Working directory is clean."
                        )]
            except:
                # Initial commit - no HEAD exists yet
                is_initial_commit = True
                # Get all files in the index as new files
                for (path, stage), entry in repo.index.entries.items():
                    if stage == 0:  # Normal stage
                        staged_changes.append(f"new file: {path}")
            
            # If no staged changes, stage all modified files
            if not staged_changes:
                # Stage all changes
                repo.git.add(A=True)
                staged_changes = []
                for item in repo.index.diff("HEAD"):
                    staged_changes.append(f"modified: {item.a_path}")
                for item in repo.untracked_files:
                    staged_changes.append(f"new file: {item}")
            
            # Perform the commit
            commit = repo.index.commit(commit_message)
            
            # Get commit details
            commit_info = f"Commit successful!\n\n"
            commit_info += f"Commit SHA: {commit.hexsha[:7]}\n"
            commit_info += f"Author: {commit.author}\n"
            commit_info += f"Date: {commit.committed_datetime}\n\n"
            commit_info += f"Message:\n{commit.message}\n\n"
            
            if staged_changes:
                commit_info += "Files committed:\n"
                for change in staged_changes:
                    commit_info += f"  {change}\n"
            
            return [types.TextContent(
                type="text",
                text=commit_info
            )]
            
        except Exception as e:
            return [types.TextContent(
                type="text",
                text=f"Error committing changes: {str(e)}"
            )]
    
    else:
        raise ValueError(f"Unknown tool: {name}")

async def main():
    # Run the server using stdin/stdout streams
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="git-support",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())