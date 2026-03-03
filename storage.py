import json
import os
from typing import List

from task import Task

TASKS_FILE = "tasks.json"


def load_tasks() -> List[Task]:
    if not os.path.exists(TASKS_FILE):
        return []
    with open(TASKS_FILE, "r") as f:
        data = json.load(f)
    return [Task.from_dict(d) for d in data]


def save_tasks(tasks: List[Task]) -> None:
    with open(TASKS_FILE, "w") as f:
        json.dump([t.to_dict() for t in tasks], f, indent=2)


def next_id(tasks: List[Task]) -> int:
    return max((t.id for t in tasks), default=0) + 1
