# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A Python CLI task tracker. Tasks have three statuses: `todo`, `in-progress`, `done`. All data is persisted in `tasks.json` (created automatically in the working directory). No external dependencies — stdlib only.

## Running

```bash
source venv/bin/activate
python main.py <command> [args]
```

## Commands

```
python main.py add "description"
python main.py update <id> "new description"
python main.py delete <id>
python main.py mark-in-progress <id>
python main.py mark-done <id>
python main.py list
python main.py list done
python main.py list todo
python main.py list in-progress
```

## Architecture

- **`task.py`** — `Task` dataclass; `Task.create()` for new tasks, `to_dict()`/`from_dict()` for serialization
- **`storage.py`** — `load_tasks()`, `save_tasks()`, `next_id()` operating on `tasks.json`
- **`main.py`** — argparse CLI, one `cmd_*` function per command

## Data Model

```json
[{ "id": 1, "description": "...", "status": "todo", "createdAt": "...", "updatedAt": "..." }]
```
