# MCP Context Server

A Model Context Protocol (MCP) server that exposes contextual tools via stdio. Designed for LLM-based planner and behavior tree builder nodes to access domain knowledge during planning and tree generation.

## Overview

The MCP Context Server implements the Model Context Protocol, allowing MCP-compatible clients to query:

- **`get_capabilities()`** - Retrieve available skills/actions from a configuration file
- **`get_mission_snapshot()`** - Retrieve current mission state snapshot  
- **`get_failure_history(limit)`** - Retrieve historical failure entries for analysis

All communication happens via MCP JSON-RPC over stdio. Intended for use by:
- **Planner nodes**: Query capabilities and failure history to generate better plans
- **Behavior tree builder nodes**: Query mission snapshot and capabilities to generate appropriate tree structures

## Setup

### Configuration

Copy the default config file and customize for your environment:

```bash
cp config/default_context.yaml config/runtime_context.yaml
```

Then edit `config/runtime_context.yaml` with your paths:

```yaml
capabilities_path: "/path/to/skills.yaml"
mission_snapshot_path: "/path/to/mission_snapshot.json"
failure_history_path: "/path/to/failure_history.json"

default_skills: []
default_mission_snapshot: {}
default_failure_history: []
```

**Note:** `runtime_context.yaml` is ignored by git. Each environment must configure its own paths.

### Installation

```bash
cd /path/to/workspace
colcon build --packages-select mcp_context_server
source install/setup.bash
```

## Usage

### Start the Server

```bash
ros2 run mcp_context_server mcp_context_server
```

### Connect a Client

Any MCP client can spawn this server as a subprocess and communicate via stdio:

```python
import subprocess
import json

server_proc = subprocess.Popen(
    ["ros2", "run", "mcp_context_server", "mcp_context_server"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True
)

# Send MCP request (JSON-RPC 2.0)
request = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
        "name": "get_capabilities",
        "arguments": {}
    }
}

server_proc.stdin.write(json.dumps(request) + "\n")
server_proc.stdin.flush()

response = json.loads(server_proc.stdout.readline())
```

## Configuration Files

### default_context.yaml

Template configuration (checked into git). Contains no local paths. Copy and customize for your environment.

### runtime_context.yaml

Local configuration (ignored by git). Each environment fills in machine-specific paths and defaults.

## Files Structure

```
mcp_context_server/
├── README.md
├── package.xml
├── .gitignore
├── config/
│   ├── default_context.yaml    (template, in git)
│   └── runtime_context.yaml    (local, ignored)
├── mcp_context_server/
│   ├── __init__.py
│   └── mcp_context_server.py   (main server)
└── launch/
    └── mcp_context_server.launch.py
```

## Troubleshooting

- **No context returned**: Check that paths in `runtime_context.yaml` exist and are correct
- **Server crashes on startup**: Verify YAML syntax in `runtime_context.yaml`
- **MCP client can't connect**: Ensure the server process is running and stdio is not captured by other logging
