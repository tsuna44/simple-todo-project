import click
from datetime import date
from .models import Task
from .storage import load, save


@click.group()
def cli():
    pass


@cli.command()
@click.argument("title")
@click.option("--due-date", "due_date", default=None, help="期限日 YYYY-MM-DD")
def add(title: str, due_date: str | None) -> None:
    """タスクを追加する。"""
    parsed_due: date | None = None
    if due_date is not None:
        try:
            parsed_due = date.fromisoformat(due_date)
        except ValueError:
            raise click.ClickException("期限日は YYYY-MM-DD 形式で指定してください")
        if parsed_due < date.today():
            raise click.ClickException("期限日には本日以降の日付を入力してください")
    tasks = load()
    new_id = max((t.id for t in tasks), default=0) + 1
    tasks.append(Task(id=new_id, title=title, due_date=parsed_due))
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
        due_suffix = f" (due: {t.due_date.isoformat()})" if t.due_date is not None else ""
        overdue_prefix = "[OVERDUE] " if t.is_overdue() else ""
        click.echo(f"{overdue_prefix}[{status}] {t.id}: {t.title}{due_suffix}")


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


@cli.command()
def overdue() -> None:
    """期限切れ（due_date < today かつ done=False）のタスクを一覧表示する。"""
    tasks = load()
    overdue_tasks = [t for t in tasks if t.is_overdue()]
    if not overdue_tasks:
        click.echo("期限切れのタスクはありません。")
        return
    for t in overdue_tasks:
        click.echo(f"[OVERDUE] [ ] {t.id}: {t.title} (due: {t.due_date})")
