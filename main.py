import argparse
import sys
from datetime import datetime

from storage import load_tasks, save_tasks, next_id
from task import Task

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


if __name__ == "__main__":
    main()
