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
@click.option("--due", default=None, metavar="YYYY-MM-DD", help="期限日（YYYY-MM-DD）")
def add(title: str, due: str | None) -> None:
    """タスクを追加する。"""
    if due is not None:
        try:
            date.fromisoformat(due)
        except ValueError:
            raise click.BadParameter(
                f"'{due}' は有効な日付ではありません。YYYY-MM-DD 形式で入力してください。",
                param_hint="'--due'",
            )
    tasks = load()
    new_id = max((t.id for t in tasks), default=0) + 1
    tasks.append(Task(id=new_id, title=title, due_date=due))
    save(tasks)
    click.echo(f"Added: [{new_id}] {title}")


@cli.command(name="list")
def list_tasks():
    """タスク一覧を表示する。"""
    tasks = load()
    if not tasks:
        click.echo("No tasks.")
        return
    today = date.today()
    for t in tasks:
        status = "x" if t.done else " "
        line = f"[{status}] {t.id}: {t.title}"
        if t.due_date is not None:
            line += f"  due: {t.due_date}"
            if _is_overdue(t, today):
                line += " [OVERDUE]"
        click.echo(line)


@cli.command(name="overdue")
def overdue_tasks():
    """期限切れタスクを表示する。"""
    tasks = load()
    today = date.today()
    overdue = [t for t in tasks if _is_overdue(t, today)]
    if not overdue:
        click.echo("No overdue tasks.")
        return
    for t in overdue:
        status = "x" if t.done else " "
        line = f"[{status}] {t.id}: {t.title}  due: {t.due_date} [OVERDUE]"
        click.echo(line)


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
