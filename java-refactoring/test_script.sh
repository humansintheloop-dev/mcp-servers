#!/bin/bash
# Change to test-project directory relative to this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../test-project"
rename-class.sh com.example.Foo com.example.Baz