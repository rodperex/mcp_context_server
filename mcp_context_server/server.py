#!/usr/bin/env python3

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import yaml


JSONRPC_VERSION = "2.0"
MCP_PROTOCOL_VERSION = "2024-11-05"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ContextStore:
    def __init__(self, config_path: str) -> None:
        self.config_path = Path(config_path)
        self.config = self._load_yaml_file(self.config_path, default={})

    @staticmethod
    def _load_yaml_file(path: Path, default: Any) -> Any:
        if not path or not path.exists():
            return default
        try:
            with path.open("r", encoding="utf-8") as f:
                return yaml.safe_load(f) or default
        except Exception:
            return default

    @staticmethod
    def _load_json_file(path: Path, default: Any) -> Any:
        if not path or not path.exists():
            return default
        try:
            with path.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default

    def _resolve_path(self, value: Any) -> Path:
        if not value:
            return Path("")
        raw = Path(str(value))
        if raw.is_absolute():
            return raw
        return (self.config_path.parent / raw).resolve()

    def get_capabilities(self, _args: Dict[str, Any]) -> Dict[str, Any]:
        capabilities_path = self._resolve_path(self.config.get("capabilities_path"))
        raw = self._load_yaml_file(capabilities_path, default={})

        skills = []
        bt_nodes: List[Dict[str, Any]] = []

        if isinstance(raw, dict):
            if isinstance(raw.get("skills"), list):
                skills = [str(s) for s in raw["skills"] if isinstance(s, (str, int, float))]
            if isinstance(raw.get("bt_nodes"), list):
                bt_nodes = [n for n in raw["bt_nodes"] if isinstance(n, dict)]

        if not skills:
            cfg_skills = self.config.get("default_skills", [])
            if isinstance(cfg_skills, list):
                skills = [str(s) for s in cfg_skills if isinstance(s, (str, int, float))]

        node_names = [str(n.get("name", "")) for n in bt_nodes if n.get("name")]

        return {
            "generated_at": _utc_now_iso(),
            "source": str(capabilities_path) if capabilities_path else "inline-default",
            "skills": skills,
            "bt_node_names": node_names,
            "bt_node_count": len(node_names),
        }

    def get_mission_snapshot(self, _args: Dict[str, Any]) -> Dict[str, Any]:
        snapshot_path = self._resolve_path(self.config.get("mission_snapshot_path"))
        snapshot = self._load_json_file(snapshot_path, default={})
        if not isinstance(snapshot, dict):
            snapshot = {}

        if not snapshot:
            cfg_snapshot = self.config.get("default_mission_snapshot", {})
            if isinstance(cfg_snapshot, dict):
                snapshot = cfg_snapshot

        return {
            "generated_at": _utc_now_iso(),
            "source": str(snapshot_path) if snapshot_path else "inline-default",
            "snapshot": snapshot,
        }

    def get_failure_history(self, args: Dict[str, Any]) -> Dict[str, Any]:
        history_path = self._resolve_path(self.config.get("failure_history_path"))
        history = self._load_json_file(history_path, default=[])
        if not isinstance(history, list):
            history = []

        if not history:
            cfg_history = self.config.get("default_failure_history", [])
            if isinstance(cfg_history, list):
                history = cfg_history

        limit = args.get("limit", 20)
        try:
            limit = int(limit)
        except Exception:
            limit = 20
        limit = max(1, min(limit, 200))

        return {
            "generated_at": _utc_now_iso(),
            "source": str(history_path) if history_path else "inline-default",
            "total": len(history),
            "items": history[-limit:],
        }

    def get_plan_failure_episodic_memory(self, args: Dict[str, Any]) -> Dict[str, Any]:
        failure_path_cfg = (
            self.config.get("plan_failure_episodic_memory_path")
            or self.config.get("failure_episodic_memory_path")
            or self.config.get("failure_case_base_path")
            or self.config.get("failure_history_path")
        )
        failure_memory_path = self._resolve_path(failure_path_cfg)
        failure_memory = self._load_json_file(failure_memory_path, default=[])
        if not isinstance(failure_memory, list):
            failure_memory = []

        if not failure_memory:
            cfg_cases = (
                self.config.get("default_plan_failure_episodic_memory", [])
                or self.config.get("default_failure_episodic_memory", [])
                or self.config.get("default_failure_history", [])
            )
            if isinstance(cfg_cases, list):
                failure_memory = cfg_cases

        limit = args.get("limit", 20)
        try:
            limit = int(limit)
        except Exception:
            limit = 20
        limit = max(1, min(limit, 300))

        return {
            "generated_at": _utc_now_iso(),
            "source": str(failure_memory_path) if failure_memory_path else "inline-default",
            "type": "plan_failure_episodic_memory",
            "total": len(failure_memory),
            "items": failure_memory[-limit:],
        }

    def get_bt_failure_episodic_memory(self, args: Dict[str, Any]) -> Dict[str, Any]:
        failure_path_cfg = (
            self.config.get("bt_failure_episodic_memory_path")
            or self.config.get("failure_episodic_memory_path")
            or self.config.get("failure_case_base_path")
            or self.config.get("failure_history_path")
        )
        failure_memory_path = self._resolve_path(failure_path_cfg)
        failure_memory = self._load_json_file(failure_memory_path, default=[])
        if not isinstance(failure_memory, list):
            failure_memory = []

        if not failure_memory:
            cfg_cases = (
                self.config.get("default_bt_failure_episodic_memory", [])
                or self.config.get("default_failure_episodic_memory", [])
                or self.config.get("default_failure_history", [])
            )
            if isinstance(cfg_cases, list):
                failure_memory = cfg_cases

        limit = args.get("limit", 20)
        try:
            limit = int(limit)
        except Exception:
            limit = 20
        limit = max(1, min(limit, 300))

        return {
            "generated_at": _utc_now_iso(),
            "source": str(failure_memory_path) if failure_memory_path else "inline-default",
            "type": "bt_failure_episodic_memory",
            "total": len(failure_memory),
            "items": failure_memory[-limit:],
        }

    def get_plan_success_episodic_memory(self, args: Dict[str, Any]) -> Dict[str, Any]:
        plan_path_cfg = (
            self.config.get("plan_success_episodic_memory_path")
            or self.config.get("plan_case_base_path")
        )
        plan_case_base_path = self._resolve_path(plan_path_cfg)
        plan_case_base = self._load_json_file(plan_case_base_path, default=[])
        if not isinstance(plan_case_base, list):
            plan_case_base = []

        if not plan_case_base:
            cfg_cases = (
                self.config.get("default_plan_success_episodic_memory", [])
                or self.config.get("default_plan_execution_cases", [])
            )
            if isinstance(cfg_cases, list):
                plan_case_base = cfg_cases

        limit = args.get("limit", 10)
        try:
            limit = int(limit)
        except Exception:
            limit = 10
        limit = max(1, min(limit, 100))

        return {
            "generated_at": _utc_now_iso(),
            "source": str(plan_case_base_path) if plan_case_base_path else "inline-default",
            "type": "plan_success_episodic_memory",
            "total": len(plan_case_base),
            "items": plan_case_base[-limit:],
        }

    def get_bt_success_episodic_memory(self, args: Dict[str, Any]) -> Dict[str, Any]:
        bt_path_cfg = (
            self.config.get("bt_success_episodic_memory_path")
            or self.config.get("bt_case_base_path")
        )
        bt_case_base_path = self._resolve_path(bt_path_cfg)
        bt_case_base = self._load_json_file(bt_case_base_path, default=[])
        if not isinstance(bt_case_base, list):
            bt_case_base = []

        if not bt_case_base:
            cfg_cases = (
                self.config.get("default_bt_success_episodic_memory", [])
                or self.config.get("default_bt_execution_cases", [])
            )
            if isinstance(cfg_cases, list):
                bt_case_base = cfg_cases

        limit = args.get("limit", 10)
        try:
            limit = int(limit)
        except Exception:
            limit = 10
        limit = max(1, min(limit, 100))

        return {
            "generated_at": _utc_now_iso(),
            "source": str(bt_case_base_path) if bt_case_base_path else "inline-default",
            "type": "bt_success_episodic_memory",
            "total": len(bt_case_base),
            "items": bt_case_base[-limit:],
        }


class MCPServer:
    def __init__(self, store: ContextStore) -> None:
        self.store = store
        self.initialized = False
        self.shutdown_requested = False
        self.tools = {
            "get_capabilities": {
                "description": "Returns available skills and BT node names/count.",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
                "handler": self.store.get_capabilities,
            },
            "get_mission_snapshot": {
                "description": "Returns current mission/runtime snapshot.",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
                "handler": self.store.get_mission_snapshot,
            },
            "get_failure_history": {
                "description": "Returns recent failure history.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "minimum": 1, "maximum": 200}
                    },
                    "additionalProperties": False,
                },
                "handler": self.store.get_failure_history,
            },
            "get_plan_failure_episodic_memory": {
                "description": "Returns plan failure episodic memory entries.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "minimum": 1, "maximum": 300}
                    },
                    "additionalProperties": False,
                },
                "handler": self.store.get_plan_failure_episodic_memory,
            },
            "get_bt_failure_episodic_memory": {
                "description": "Returns BT failure episodic memory entries.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "minimum": 1, "maximum": 300}
                    },
                    "additionalProperties": False,
                },
                "handler": self.store.get_bt_failure_episodic_memory,
            },
            "get_plan_success_episodic_memory": {
                "description": "Returns successful plan episodic memory entries.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "minimum": 1, "maximum": 100}
                    },
                    "additionalProperties": False,
                },
                "handler": self.store.get_plan_success_episodic_memory,
            },
            "get_bt_success_episodic_memory": {
                "description": "Returns successful BT episodic memory entries (per step).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "minimum": 1, "maximum": 100}
                    },
                    "additionalProperties": False,
                },
                "handler": self.store.get_bt_success_episodic_memory,
            },
        }

    def _write(self, payload: Dict[str, Any]) -> None:
        sys.stdout.write(json.dumps(payload, ensure_ascii=True) + "\n")
        sys.stdout.flush()

    def _ok(self, request_id: Any, result: Dict[str, Any]) -> None:
        self._write({"jsonrpc": JSONRPC_VERSION, "id": request_id, "result": result})

    def _err(self, request_id: Any, code: int, message: str) -> None:
        self._write({
            "jsonrpc": JSONRPC_VERSION,
            "id": request_id,
            "error": {"code": code, "message": message},
        })

    def _handle_initialize(self, request_id: Any, _params: Dict[str, Any]) -> None:
        self._ok(request_id, {
            "protocolVersion": MCP_PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {
                "name": "mcp_context_server",
                "version": "0.0.1",
            },
        })

    def _handle_tools_list(self, request_id: Any) -> None:
        tools_payload = []
        for name, data in self.tools.items():
            tools_payload.append({
                "name": name,
                "description": data["description"],
                "inputSchema": data["inputSchema"],
            })
        self._ok(request_id, {"tools": tools_payload})

    def _handle_tools_call(self, request_id: Any, params: Dict[str, Any]) -> None:
        if not isinstance(params, dict):
            self._err(request_id, -32602, "Invalid params")
            return

        name = params.get("name")
        args = params.get("arguments", {})
        if name not in self.tools:
            self._err(request_id, -32601, f"Unknown tool: {name}")
            return
        if not isinstance(args, dict):
            self._err(request_id, -32602, "Tool arguments must be an object")
            return

        try:
            structured = self.tools[name]["handler"](args)
            self._ok(request_id, {
                "content": [{"type": "text", "text": json.dumps(structured, ensure_ascii=True)}],
                "structuredContent": structured,
                "isError": False,
            })
        except Exception as exc:
            self._ok(request_id, {
                "content": [{"type": "text", "text": str(exc)}],
                "isError": True,
            })

    def _handle_shutdown(self, request_id: Any) -> None:
        self.shutdown_requested = True
        self._ok(request_id, {})

    def serve_stdio(self) -> None:
        for line in sys.stdin:
            raw = line.strip()
            if not raw:
                continue

            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                self._err(None, -32700, "Parse error")
                continue

            request_id = msg.get("id")
            method = msg.get("method")
            params = msg.get("params", {})

            if method == "initialize":
                self._handle_initialize(request_id, params if isinstance(params, dict) else {})
            elif method == "notifications/initialized":
                self.initialized = True
            elif method == "tools/list":
                if not self.initialized:
                    self._err(request_id, -32002, "Server not initialized")
                    continue
                self._handle_tools_list(request_id)
            elif method == "tools/call":
                if not self.initialized:
                    self._err(request_id, -32002, "Server not initialized")
                    continue
                self._handle_tools_call(request_id, params)
            elif method == "shutdown":
                self._handle_shutdown(request_id)
            elif method == "exit":
                # Per protocol lifecycle, client sends exit after shutdown.
                break
            elif method == "ping":
                if request_id is not None:
                    self._ok(request_id, {})
            else:
                if request_id is not None:
                    self._err(request_id, -32601, f"Method not found: {method}")

            if self.shutdown_requested:
                # Wait for explicit exit notification; continue processing until then.
                continue


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only MCP context server over stdio.")
    parser.add_argument(
        "--config",
        default=os.environ.get("MCP_CONTEXT_CONFIG", ""),
        help="Path to context config YAML. Defaults to package config or MCP_CONTEXT_CONFIG.",
    )
    args = parser.parse_args()

    config_path = args.config
    if not config_path:
        config_path = str((Path(__file__).resolve().parents[1] / "config" / "default_context.yaml").resolve())

    store = ContextStore(config_path)
    server = MCPServer(store)
    server.serve_stdio()


if __name__ == "__main__":
    main()
