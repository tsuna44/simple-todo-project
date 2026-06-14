import click
from datetime import date
from .models import Task
from .storage import load, save


def _is_overdue(task: Task, today: date) -> bool:
    """タスクが期限切れかどうかを判定する。

    due_date が None または完了済みの場合は False を返す。
    due_date が today より前の場合に True を返す（当日は猶予あり）。
    """
    if task.due_date is None or task.done:
        return False
    return date.fromisoformat(task.due_date) < today


@click.group()
def cli():
    pass


@cli.command()
@click.argument("title")
def add(title: str):
    """タスクを追加する。"""
    tasks = load()
    new_id = max((t.id for t in tasks), default=0) + 1
    tasks.append(Task(id=new_id, title=title))
    save(tasks)
    click.echo(f"Added: [{new_id}] {title}")


@cli.command(name="list")
def list_tasks():
    """タスク一覧を表示する。"""
    tasks = load()
    if not tasks:
        click.echo("No tasks.")
        return
    for t in tasks:
        status = "x" if t.done else " "
        click.echo(f"[{status}] {t.id}: {t.title}")


@cli.command()
@click.argument("task_id", type=int)
def done(task_id: int):
    """タスクを完了にする。"""
    tasks = load()
    for t in tasks:
        if t.id == task_id:
            t.done = True
            save(tasks)
            click.echo(f"Done: [{task_id}] {t.title}")
            return
    raise click.ClickException(f"Task {task_id} not found.")


@cli.command()
@click.argument("task_id", type=int)
def delete(task_id: int):
    """タスクを削除する。"""
    tasks = load()
    new_tasks = [t for t in tasks if t.id != task_id]
    if len(new_tasks) == len(tasks):
        raise click.ClickException(f"Task {task_id} not found.")
    save(new_tasks)
    click.echo(f"Deleted task {task_id}.")
