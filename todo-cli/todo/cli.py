import datetime
import re
from typing import Optional

import click

from .models import Task
from .storage import load, save


@click.group()
def cli():
    pass


def _get_today() -> datetime.date:
    """実行日の datetime.date を返す。テスト時は mock.patch("todo.cli._get_today") で差し替え可能。"""
    return datetime.date.today()


def _validate_due_date(due_date: str) -> None:
    """due_date の3段階バリデーションを行う。失敗時は click.ClickException を raise する。
    (1) YYYY-MM-DD パターンマッチ
    (2) カレンダー上に存在する日付か（ValueError をキャッチ）
    (3) 本日以降の日付か（過去日付拒否）

    将来の update コマンド追加時（CRS §6 気づき#1）にも再利用可能なヘルパーとして分離している。
    """
    # 段階(1): YYYY-MM-DD 形式パターンマッチ
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_date) is None:
        raise click.ClickException(
            "期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）"
        )

    # 段階(2): カレンダー上に存在する日付か検証。parsed を段階(3)で再利用する
    try:
        parsed = datetime.date.fromisoformat(due_date)
    except ValueError:
        raise click.ClickException(
            "期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）"
        )

    # 段階(3): 過去日付拒否。当日（parsed == _get_today()）はエラーにしない（厳密な小なり比較）
    if parsed < _get_today():
        raise click.ClickException(
            "期限日には本日以降の日付を入力してください（例: 2026-06-15）"
        )


@cli.command()
@click.argument("title")
@click.option("--due-date", default=None, help="期限日 (YYYY-MM-DD)")
def add(title: str, due_date: Optional[str]) -> None:
    """タスクを追加する。"""
    # due_date が指定されている場合のみバリデーションを実行する（load() より前に実施）
    if due_date is not None:
        _validate_due_date(due_date)
    tasks = load()
    new_id = max((t.id for t in tasks), default=0) + 1
    tasks.append(Task(id=new_id, title=title, due_date=due_date))
    save(tasks)
    click.echo(f"Added: [{new_id}] {title}")


@cli.command(name="list")
def list_tasks() -> None:
    """タスク一覧を表示する。"""
    tasks = load()
    if not tasks:
        click.echo("No tasks.")
        return
    today = _get_today()
    for t in tasks:
        status = "x" if t.done else " "
        # 期限切れ判定: due_date あり かつ 未完了 かつ 期限日が本日より前
        if (
            t.due_date is not None
            and not t.done
            and datetime.date.fromisoformat(t.due_date) < today
        ):
            click.echo(f"[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})")
        elif t.due_date is not None:
            click.echo(f"[{status}] {t.id}: {t.title} (due: {t.due_date})")
        else:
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


@cli.command()
def overdue() -> None:
    """期限切れ（due_date < today かつ done=False）のタスクを一覧表示する。"""
    tasks = load()
    today = _get_today()
    overdue_tasks = [
        t
        for t in tasks
        if t.due_date is not None
        and not t.done
        and datetime.date.fromisoformat(t.due_date) < today
    ]
    if not overdue_tasks:
        click.echo("期限切れのタスクはありません。")
        return
    for t in overdue_tasks:
        # 絞り込み条件に done=False が含まれるため status は常に " " になる（仕様内動作）
        status = "x" if t.done else " "
        click.echo(f"[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})")
