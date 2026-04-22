# MCP Context Server

A Model Context Protocol (MCP) server that exposes contextual tools via stdio. Designed for LLM-based planner and behavior tree builder nodes to access domain knowledge during planning and tree generation.

## Overview

The MCP Context Server implements the Model Context Protocol, allowing MCP-compatible clients to query:

- **`get_capabilities()`** - Retrieve available skills/actions from a configuration file
- **`get_mission_snapshot()`** - Retrieve current mission state snapshot  
- **`get_failure_history(limit)`** - Retrieve historical failure entries for analysis
- **`get_execution_cases(limit)`** - Retrieve successful execution cases (goal, plan, BT, duration) for case-based reasoning and experience replay

All communication happens via MCP JSON-RPC over stdio. Intended for use by:
- **Planner nodes**: Query capabilities, failure history, and successful cases to generate better plans
- **Behavior tree builder nodes**: Query mission snapshot, capabilities, and successful cases to generate appropriate tree structures

### Memory Types

1. **Failure History**: Records what went wrong and where
2. **Execution Cases**: Records successful missions with their goal, context, plan, tree, and execution time
   - Enables case-based reasoning: "similar goal succeeded before with this plan"
   - Reduces replanning time and improves recovery strategies

## Setup

### Configuration

**IMPORTANT:** The paths in `runtime_context.yaml` must match where the behavior orchestrator writes files.

Copy the default config file and customize for your environment:

```bash
cp config/default_context.yaml config/runtime_context.yaml
```

Then edit `config/runtime_context.yaml` with your paths. **Use absolute paths** to avoid synchronization issues:

```yaml
# Absolute paths ensure the server reads the same files written by the orchestrator
capabilities_path: "/full/path/to/skills.yaml"
mission_snapshot_path: "/full/path/to/exec/mcp_context/mission_snapshot.json"
failure_history_path: "/full/path/to/exec/mcp_context/failure_history.json"
case_base_path: "/full/path/to/exec/mcp_context/case_base.json"

default_skills: []
default_mission_snapshot: {}
default_failure_history: []
default_execution_cases: []
```

**Path Synchronization:**
- The behavior orchestrator writes `mission_snapshot.json` and `failure_history.json` to a directory defined in the mission configuration
- By default, orchestrator uses: `<exec_dir>/mcp_context/` where `<exec_dir>` comes from the mission YAML
- This MCP server must be configured to read from the **exact same directory**
- If paths don't match, the server will serve stale or empty data

**Example Flow:**
```
Mission YAML: exec_dir = "exec"
              ↓
Orchestrator: writes to "exec/mcp_context/mission_snapshot.json" (resolved relative to its cwd)
              ↓
runtime_context.yaml: must point to "/full/path/to/exec/mcp_context/mission_snapshot.json"
                      (use absolute path to avoid cwd issues)
```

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
        "name": "get_execution_cases",
        "arguments": {"limit": 5}
    }
}

server_proc.stdin.write(json.dumps(request) + "\n")
server_proc.stdin.flush()

response = json.loads(server_proc.stdout.readline())
# response["result"]["items"] contains successful past cases
```

### Episodic Memory: Execution Cases

The server maintains a **case base** of successful executions. Each case records:
- **Goal**: What was the mission
- **Context**: Environmental/mission context
- **Plan**: The YAML plan that was executed
- **BT**: The XML behavior tree that was generated
- **Duration**: How long it took
- **Status**: success/failure/timeout

**How it works:**
1. Behavior orchestrator executes a mission and generates a plan/BT
2. When execution succeeds, orchestrator calls `record_execution_success(plan_yaml, bt_xml)`
3. This saves the case to `case_base.json` (max 100 stored, oldest purged)
4. Planner/Builder query `get_execution_cases(limit=5)` to find similar past successes
5. They adapt the successful case instead of replanning from scratch

**Example usage in planner:**
```
Planner goal: "deliver water to kitchen"
Query: get_execution_cases(limit=5)
Response: [
  {goal: "deliver water to kitchen", context: "similar", plan: "...", bt: "...", duration: 45s},
  {goal: "deliver juice to kitchen", context: "similar", plan: "...", bt: "...", duration: 50s}
]
→ Planner adapts the best matching case instead of generating new plan
→ Faster + more reliable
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

### MCP server returns empty context

**Cause:** Paths in `runtime_context.yaml` don't match where the orchestrator writes files.

**Solution:**
1. Verify the orchestrator's `exec_dir` in your mission YAML
2. Check that `mission_snapshot.json` is actually being written: 
   ```bash
   tail -f /path/to/exec/mcp_context/mission_snapshot.json
   ```
3. Update `runtime_context.yaml` to use **absolute paths** matching the orchestrator's output directory
4. Always use absolute paths, not relative paths (to avoid issues with different process working directories)

### Server crashes on startup

- **Cause**: YAML syntax error or missing file paths
- **Solution**: Verify YAML syntax in `runtime_context.yaml` and ensure directories exist

### Orchestrator not writing context files

- **Cause**: Mission is not running or orchestrator is not in LLM mode
- **Verify**: 
  - Mission config has `orchestrator_type: "llm"` or `"mcp_llm"`
  - Check mission executor logs: `tail -f ~/.ros/log/latest/mission_executor/`
