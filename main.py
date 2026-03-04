import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from storage import load_tasks, save_tasks, next_id
from task import Task

CRON_MARKER = "# todo-cli daily report"

VALID_STATUSES = ("todo", "in-progress", "done")
STATUS_LABEL = {"todo": "Todo", "in-progress": "In Progress", "done": "Done"}


def cmd_add(args):
    tasks = load_tasks()
    task = Task.create(next_id(tasks), args.description)
    tasks.append(task)
    save_tasks(tasks)
    print(f"Task added (id: {task.id})")


def cmd_update(args):
    tasks = load_tasks()
    for task in tasks:
        if task.id == args.id:
            task.description = args.description
            task.updatedAt = datetime.now().isoformat(timespec="seconds")
            save_tasks(tasks)
            print(f"Task {task.id} updated.")
            return
    sys.exit(f"Error: task with id {args.id} not found.")


def cmd_delete(args):
    tasks = load_tasks()
    remaining = [t for t in tasks if t.id != args.id]
    if len(remaining) == len(tasks):
        sys.exit(f"Error: task with id {args.id} not found.")
    save_tasks(remaining)
    print(f"Task {args.id} deleted.")


def cmd_mark(args, status: str):
    tasks = load_tasks()
    for task in tasks:
        if task.id == args.id:
            task.status = status
            task.updatedAt = datetime.now().isoformat(timespec="seconds")
            save_tasks(tasks)
            print(f"Task {task.id} marked as {STATUS_LABEL[status]}.")
            return
    sys.exit(f"Error: task with id {args.id} not found.")


def cmd_list(args):
    filter_status = getattr(args, "status", None)
    if filter_status and filter_status not in VALID_STATUSES:
        sys.exit(f"Error: unknown status '{filter_status}'. Choose from: {', '.join(VALID_STATUSES)}")

    tasks = load_tasks()
    if filter_status:
        tasks = [t for t in tasks if t.status == filter_status]

    if not tasks:
        print("No tasks found.")
        return

    col_id = max(len("ID"), max(len(str(t.id)) for t in tasks))
    col_desc = max(len("Description"), max(len(t.description) for t in tasks))
    col_status = max(len("Status"), max(len(STATUS_LABEL[t.status]) for t in tasks))
    col_updated = len("Updated At")

    header = f"{'ID':<{col_id}}  {'Description':<{col_desc}}  {'Status':<{col_status}}  {'Updated At':<{col_updated}}"
    divider = "-" * len(header)
    print(header)
    print(divider)
    for t in tasks:
        print(f"{t.id:<{col_id}}  {t.description:<{col_desc}}  {STATUS_LABEL[t.status]:<{col_status}}  {t.updatedAt}")


def cmd_report(_args=None):
    tasks = load_tasks()
    today = datetime.now().strftime("%A, %B %d %Y")
    counts = {s: sum(1 for t in tasks if t.status == s) for s in ("todo", "in-progress", "done")}
    active = [t for t in tasks if t.status in ("todo", "in-progress")]

    print(f"Daily Todo Report — {today}")
    print("=" * 50)
    print(f"  Todo:        {counts['todo']}")
    print(f"  In Progress: {counts['in-progress']}")
    print(f"  Done:        {counts['done']}")
    print(f"  Total:       {len(tasks)}")

    if active:
        print()
        print("Active tasks:")
        print("-" * 50)
        for t in active:
            label = STATUS_LABEL[t.status]
            print(f"  [{label:11}] #{t.id}: {t.description}")
    else:
        print()
        print("No active tasks. Great work!")


def _cron_entry() -> str:
    python = sys.executable
    script = str(Path(__file__).resolve())
    cwd = str(Path(script).parent)
    log = str(Path.home() / "todo-daily.log")
    notify = (
        "osascript -e 'display notification "
        "\"Check your daily todo report\" "
        "with title \"Todo Report\"'"
    )
    cmd = f"cd {cwd} && {python} {script} report >> {log} 2>&1 && {notify}"
    return f"0 9 * * * {cmd} {CRON_MARKER}"


def cmd_schedule(_args=None):
    entry = _cron_entry()
    try:
        result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
        existing = result.stdout if result.returncode == 0 else ""
    except FileNotFoundError:
        sys.exit("Error: crontab not available on this system.")

    lines = [l for l in existing.splitlines() if CRON_MARKER not in l]
    lines.append(entry)
    new_crontab = "\n".join(lines) + "\n"
    subprocess.run(["crontab", "-"], input=new_crontab, text=True, check=True)
    print("Scheduled: daily report at 9:00 AM.")
    print(f"Output log: ~/todo-daily.log")


def cmd_unschedule(_args=None):
    try:
        result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit("Error: crontab not available on this system.")

    if result.returncode != 0 or CRON_MARKER not in result.stdout:
        print("No scheduled report found.")
        return

    lines = [l for l in result.stdout.splitlines() if CRON_MARKER not in l]
    new_crontab = "\n".join(lines) + "\n"
    subprocess.run(["crontab", "-"], input=new_crontab, text=True, check=True)
    print("Daily report unscheduled.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="todo", description="A simple CLI task tracker.")
    sub = parser.add_subparsers(dest="command", metavar="command")
    sub.required = True

    # add
    p_add = sub.add_parser("add", help="Add a new task.")
    p_add.add_argument("description", help="Task description.")

    # update
    p_update = sub.add_parser("update", help="Update a task's description.")
    p_update.add_argument("id", type=int, help="Task ID.")
    p_update.add_argument("description", help="New description.")

    # delete
    p_delete = sub.add_parser("delete", help="Delete a task.")
    p_delete.add_argument("id", type=int, help="Task ID.")

    # mark-in-progress
    p_mip = sub.add_parser("mark-in-progress", help="Mark a task as in progress.")
    p_mip.add_argument("id", type=int, help="Task ID.")

    # mark-done
    p_done = sub.add_parser("mark-done", help="Mark a task as done.")
    p_done.add_argument("id", type=int, help="Task ID.")

    # list
    p_list = sub.add_parser("list", help="List tasks. Optionally filter by status.")
    p_list.add_argument(
        "status",
        nargs="?",
        choices=VALID_STATUSES,
        metavar="status",
        help=f"Filter by status: {', '.join(VALID_STATUSES)}",
    )

    # report / schedule / unschedule
    sub.add_parser("report", help="Print a daily summary of tasks.")
    sub.add_parser("schedule", help="Schedule a daily report at 9:00 AM via cron.")
    sub.add_parser("unschedule", help="Remove the scheduled daily report.")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "add":
        cmd_add(args)
    elif args.command == "update":
        cmd_update(args)
    elif args.command == "delete":
        cmd_delete(args)
    elif args.command == "mark-in-progress":
        cmd_mark(args, "in-progress")
    elif args.command == "mark-done":
        cmd_mark(args, "done")
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "report":
        cmd_report(args)
    elif args.command == "schedule":
        cmd_schedule(args)
    elif args.command == "unschedule":
        cmd_unschedule(args)


if __name__ == "__main__":
    main()
