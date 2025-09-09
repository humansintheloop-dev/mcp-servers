#!/usr/bin/env python3
"""Test script to verify all tools are properly registered in the MCP server"""

import asyncio
import json
from server import server, handle_list_tools

async def test_tools():
    print("Testing MCP Server Tool Registration")
    print("=" * 50)
    
    # Get the list of tools
    tools = await handle_list_tools()
    
    print(f"\nFound {len(tools)} tools:\n")
    
    for tool in tools:
        print(f"Tool: {tool.name}")
        print(f"  Description: {tool.description}")
        if hasattr(tool, 'inputSchema'):
            schema = tool.inputSchema
            if 'required' in schema:
                print(f"  Required parameters: {', '.join(schema['required'])}")
        print()
    
    # Verify expected tools are present
    tool_names = [tool.name for tool in tools]
    expected_tools = ['refactor_java', 'move_java_classes', 'rename_gradle_subproject', 
                      'find_mispackaged_tests', 'run_gradle_tests']
    
    for expected in expected_tools:
        if expected in tool_names:
            print(f"✅ {expected} tool is properly registered!")
        else:
            print(f"❌ {expected} tool is NOT found!")
    
    return tools

if __name__ == "__main__":
    tools = asyncio.run(test_tools())
    print(f"\nTotal tools registered: {len(tools)}")