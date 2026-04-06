#!/usr/bin/env python3
"""Vox Agents Engine CLI — start, status, and task management."""

from __future__ import annotations

import argparse
import json
import sys

import httpx


def main():
    parser = argparse.ArgumentParser(
        prog="vox-engine",
        description="Vox Agents Engine — manage agent tasks from the command line",
    )
    sub = parser.add_subparsers(dest="command")

    # start
    start_p = sub.add_parser("start", help="Start the engine server")
    start_p.add_argument("--port", type=int, default=18900)
    start_p.add_argument("--host", default="127.0.0.1")

    # status
    sub.add_parser("status", help="Check engine health")

    # task create
    task_p = sub.add_parser("task", help="Create a task")
    task_p.add_argument("prompt", help="Task prompt / instruction")
    task_p.add_argument("--agent", "-a", default="claude-code", help="Agent ID")
    task_p.add_argument("--title", "-t", help="Task title (default: first 50 chars of prompt)")
    task_p.add_argument("--priority", "-p", type=int, default=1, choices=[0, 1, 2, 3])
    task_p.add_argument("--provider", default="claude")

    # task list
    list_p = sub.add_parser("tasks", help="List tasks")
    list_p.add_argument("--agent", "-a", help="Filter by agent ID")
    list_p.add_argument("--status", "-s", help="Filter by status")

    # task cancel
    cancel_p = sub.add_parser("cancel", help="Cancel a task")
    cancel_p.add_argument("task_id", help="Task ID to cancel")

    # tools
    sub.add_parser("tools", help="List registered tools")

    # skills
    sub.add_parser("skills", help="List loaded skills")

    # agents
    sub.add_parser("agents", help="List registered agents")

    # stats
    sub.add_parser("stats", help="Show task execution statistics")

    # export
    export_p = sub.add_parser("export", help="Export task history to Obsidian")
    export_p.add_argument("--days", type=int, default=7, help="Number of days to export")

    # watch (WebSocket client)
    watch_p = sub.add_parser("watch", help="Watch real-time engine events")
    watch_p.add_argument("--task", help="Create a task and watch execution")
    watch_p.add_argument("--agent", "-a", default="claude-code")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    if args.command == "start":
        _start_server(args)
    else:
        _run_client_command(args)


def _start_server(args):
    import uvicorn
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(message)s",
    )

    print(f"Starting Vox Agents Engine on {args.host}:{args.port}")
    print(f"  WebSocket: ws://{args.host}:{args.port}/ws")
    print(f"  REST API:  http://{args.host}:{args.port}/v1/")
    print(f"  Docs:      http://{args.host}:{args.port}/docs")
    print()

    from engine.server import app

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


def _run_client_command(args):
    base = "http://127.0.0.1:18900"

    try:
        if args.command == "status":
            r = httpx.get(f"{base}/health", timeout=3)
            data = r.json()
            print(f"Engine: {data['status']}")
            print(f"Active tasks: {data.get('active_tasks', 0)}")

        elif args.command == "task":
            title = args.title or args.prompt[:50]
            r = httpx.post(f"{base}/v1/tasks", json={
                "agent_id": args.agent,
                "title": title,
                "prompt": args.prompt,
                "priority": args.priority,
                "provider": args.provider,
            }, timeout=10)
            data = r.json()
            print(f"Task created: {data['task_id']}")
            print(f"Status: {data['status']}")
            print(f"Agent: {args.agent}")

        elif args.command == "tasks":
            params = {}
            if getattr(args, "agent", None):
                params["agent_id"] = args.agent
            if getattr(args, "status", None):
                params["status"] = args.status
            r = httpx.get(f"{base}/v1/tasks", params=params, timeout=5)
            tasks = r.json()
            if not tasks:
                print("No tasks found.")
                return
            for t in tasks:
                emoji = {"draft": "📝", "running": "🔄", "completed": "✅",
                         "failed": "❌", "cancelled": "🗑️"}.get(t["status"], "📋")
                print(f"  {emoji} [{t['id'][:8]}] {t['title']} → {t['agent_id']} ({t['status']})")

        elif args.command == "cancel":
            r = httpx.post(f"{base}/v1/tasks/{args.task_id}/cancel", timeout=5)
            if r.status_code == 200:
                print(f"Task {args.task_id} cancelled.")
            else:
                print(f"Cannot cancel: {r.json()}")

        elif args.command == "tools":
            r = httpx.get(f"{base}/v1/tools", timeout=3)
            for t in r.json():
                print(f"  {t['name']:15s} {t['description']}")

        elif args.command == "skills":
            r = httpx.get(f"{base}/v1/skills", timeout=3)
            skills = r.json()
            if not skills:
                print("No skills loaded.")
                return
            for s in skills:
                tools = ", ".join(s.get("tools", []))
                print(f"  {s['name']:20s} {s['description'][:50]}  [{tools}]")

        elif args.command == "agents":
            r = httpx.get(f"{base}/v1/agents", timeout=3)
            agents = r.json()
            if not agents:
                print("No agents found. Check ~/.osborn/config/agents/")
                return
            for a in agents:
                parent = f" (child of {a['parent_id']})" if a.get("parent_id") else ""
                ext = f" [{a['external_system']}]" if a.get("external_system") else ""
                print(f"  {a['emoji']} {a['name']:20s} {a['provider']:10s}{parent}{ext}")

        elif args.command == "stats":
            r = httpx.get(f"{base}/v1/analytics", timeout=5)
            data = r.json()
            print(f"Tasks: {data['total_tasks']} total | {data['completed']} completed | {data['failed']} failed")
            print(f"Today: {data['tasks_today']} | This week: {data['tasks_this_week']}")
            print(f"Active: {data['active']}")
            if data.get("agents"):
                print("\nPer agent:")
                for a in data["agents"]:
                    rate = f"{a['success_rate']*100:.0f}%" if a['total_tasks'] > 0 else "—"
                    dur = f"{a['avg_duration_sec']:.1f}s" if a['avg_duration_sec'] > 0 else "—"
                    print(f"  {a['agent_id']:20s} {a['total_tasks']:3d} tasks  {rate:>5s} success  {dur:>8s} avg")

        elif args.command == "export":
            r = httpx.post(f"{base}/v1/export/obsidian",
                           params={"days": args.days}, timeout=30)
            data = r.json()
            print(f"Exported {data['files_written']} files ({data['days']} days)")
            print(f"Target: ~/obsidian-vault/06-osborn/agent-logs/")

        elif args.command == "watch":
            import asyncio as _aio
            from engine.ws_client import main as ws_main
            # Re-parse with ws_client's parser
            sys.argv = ["ws_client", "--port", "18900"]
            if args.task:
                sys.argv += ["--task", args.task, "--agent", args.agent]
            _aio.run(ws_main())

    except httpx.ConnectError:
        print("Engine not running. Start with: vox-engine start")
        sys.exit(1)


if __name__ == "__main__":
    main()
