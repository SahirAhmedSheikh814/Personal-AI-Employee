"""
MCP Client Helper

Communicates with MCP servers (Gmail, LinkedIn) via stdio transport.
"""

import subprocess
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional


def publish_linkedin_post(content: str, hashtags: list, vault_path: str) -> bool:
    """Publish a LinkedIn post via MCP server.
    
    Args:
        content: Post content
        hashtags: List of hashtags
        vault_path: Path to vault
        
    Returns:
        True if successful
    """
    linkedin_mcp = Path(vault_path).parent / 'mcp-servers' / 'linkedin-mcp' / 'index.js'
    
    if not linkedin_mcp.exists():
        print(f"LinkedIn MCP server not found: {linkedin_mcp}", file=sys.stderr)
        return False
    
    try:
        # Start MCP server process
        process = subprocess.Popen(
            ['node', str(linkedin_mcp)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            encoding='utf-8'
        )
        
        # Wait for server to initialize
        time.sleep(3)
        
        # Send initialize message
        init_msg = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "ai-employee", "version": "1.0.0"}
            }
        }
        
        process.stdin.write(json.dumps(init_msg) + '\n')
        process.stdin.flush()
        
        # Read initialize response (skip any non-JSON lines)
        init_response = None
        for _ in range(10):
            line = process.stdout.readline().strip()
            if line.startswith('{'):
                try:
                    init_response = json.loads(line)
                    break
                except:
                    pass
            time.sleep(0.5)
        
        if not init_response:
            print("Failed to initialize MCP server", file=sys.stderr)
            process.terminate()
            return False
        
        # Format hashtags
        hashtag_list = [h if h.startswith('#') else f'#{h}' for h in hashtags]
        
        # Send tool call directly (skip tools/list)
        tool_msg = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "publish_post",
                "arguments": {
                    "content": content[:2800],  # LinkedIn limit
                    "hashtags": hashtag_list
                }
            }
        }
        
        process.stdin.write(json.dumps(tool_msg) + '\n')
        process.stdin.flush()
        
        # Read tool response with timeout
        response = None
        print("Waiting for LinkedIn MCP to execute...", file=sys.stderr)
        
        for _ in range(120):  # Wait up to 120 seconds for LinkedIn to publish
            try:
                line = process.stdout.readline().strip()
                if line:
                    # Skip stderr messages from MCP server
                    if line.startswith('{"jsonrpc"'):
                        response = json.loads(line)
                        break
            except Exception as e:
                pass
            time.sleep(1)
        
        process.terminate()
        
        if response:
            if 'result' in response:
                print(f"LinkedIn post published successfully!", file=sys.stderr)
                return True
            elif 'error' in response:
                print(f"MCP error: {response['error']}", file=sys.stderr)
                return False
            else:
                print(f"Unexpected MCP response: {response}", file=sys.stderr)
                return False
        else:
            print("No response from MCP server (timeout)", file=sys.stderr)
            return False
            
    except Exception as e:
        print(f"Error publishing LinkedIn post: {e}", file=sys.stderr)
        return False


if __name__ == '__main__':
    # Test
    if len(sys.argv) < 4:
        print("Usage: python mcp_client.py <vault_path> <content> <hashtags>")
        sys.exit(1)
    
    vault_path = sys.argv[1]
    content = sys.argv[2]
    hashtags = sys.argv[3].split(',') if sys.argv[3] else []
    
    success = publish_linkedin_post(content, hashtags, vault_path)
    sys.exit(0 if success else 1)
