import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.getcwd())

try:
    from custom_mcp.pikpak import PikPakOperations
    print("SUCCESS: Module imported correctly")
    
    # Test listing files
    ops = PikPakOperations()
    files = ops.list_files("/")
    print(f"Found {len(files)} items in root directory")
    
except Exception as e:
    print(f"ERROR: {e}")