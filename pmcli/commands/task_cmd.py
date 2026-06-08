import click
from datetime import datetime
from typing import Optional, List

from pmcli.storage import storage
from pmcli.utils import (
    generate_id,
    parse_date,
    format_date,
    is_overdue,
    print_table,
    print_success,
    print_error,
    print_info,
    get_priority_color,
    get_status_color,
    console
)


@click.group()
def task():
    """任务管理命令"""
    pass


def get_current_project_id() -> Optional[str]:
    config = storage.load("config")
    return config.get("current_project_id")


@task.command()
@click.argument("title")
@click.option("--description", "-d", help="任务描述")
@click.option("--assignee", "-a", help="指派给")
@click.option("--priority", "-p", type=click.Choice(["low", "medium", "high", "urgent"]), default="medium", help="优先级")
@click.option("--due-date", "-D", help="截止日期 (YYYY-MM-DD)")
@click.option("--tags", "-t", help="标签，用逗号分隔")
@click.option("--project-id", help="项目ID，不指定则使用当前项目")
def add(title: str, description: Optional[str], assignee: Optional[str], priority: str,
        due_date: Optional[str], tags: Optional[str], project_id: Optional[str]):
    """新增任务"""
    if not project_id:
        project_id = get_current_project_id()
        if not project_id:
            print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
            return
    
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    if assignee and assignee not in project["members"]:
        print_warning = click.confirm(f"成员 '{assignee}' 不在项目中，是否继续？", default=True)
        if not print_warning:
            return
    
    parsed_due_date = parse_date(due_date) if due_date else None
    if due_date and not parsed_due_date:
        print_error(f"日期格式错误: {due_date}，请使用 YYYY-MM-DD 格式")
        return
    
    tag_list = [t.strip() for t in tags.split(",")] if tags else []
    
    tasks = storage.load("tasks")
    project_tasks = [t for t in tasks if t.get("project_id") == project_id]
    order = len(project_tasks) + 1
    
    task_data = {
        "id": generate_id(),
        "title": title,
        "description": description or "",
        "project_id": project_id,
        "assignee": assignee or "",
        "priority": priority,
        "due_date": parsed_due_date,
        "tags": tag_list,
        "status": "todo",
        "sprint_id": None,
        "order": order,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    storage.append("tasks", task_data)
    print_success(f"任务 '{title}' 创建成功，ID: {task_data['id']}")


@task.command("list")
@click.option("--status", "-s", help="按状态筛选")
@click.option("--assignee", "-a", help="按指派人筛选")
@click.option("--priority", "-p", help="按优先级筛选")
@click.option("--tag", "-t", help="按标签筛选")
@click.option("--project-id", help="项目ID，不指定则使用当前项目")
@click.option("--all", "-A", is_flag=True, help="显示所有项目的任务")
def list_tasks(status: Optional[str], assignee: Optional[str], priority: Optional[str],
               tag: Optional[str], project_id: Optional[str], all: bool):
    """列出任务"""
    tasks = storage.load("tasks")
    
    if not all:
        if not project_id:
            project_id = get_current_project_id()
            if not project_id:
                print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
                return
        tasks = [t for t in tasks if t.get("project_id") == project_id]
    
    if status:
        tasks = [t for t in tasks if t.get("status", "").lower() == status.lower()]
    if assignee:
        tasks = [t for t in tasks if t.get("assignee", "").lower() == assignee.lower()]
    if priority:
        tasks = [t for t in tasks if t.get("priority", "").lower() == priority.lower()]
    if tag:
        tasks = [t for t in tasks if tag.lower() in [x.lower() for x in t.get("tags", [])]]
    
    if not tasks:
        print_info("暂无任务")
        return
    
    tasks.sort(key=lambda t: (t.get("order", 999), t.get("created_at", "")))
    
    rows = []
    for t in tasks:
        priority_str = f"[{get_priority_color(t['priority'])}]{t['priority']}[/{get_priority_color(t['priority'])}]"
        status_str = f"[{get_status_color(t['status'])}]{t['status']}[/{get_status_color(t['status'])}]"
        due_date = format_date(t.get("due_date"))
        if is_overdue(t.get("due_date")) and t.get("status") != "done":
            due_date = f"[red]{due_date}[/red]"
        tags = ", ".join(t.get("tags", [])) if t.get("tags") else "-"
        
        rows.append([
            t["id"],
            t["title"],
            t.get("assignee", "-") or "-",
            priority_str,
            status_str,
            due_date,
            tags
        ])
    
    headers = ["ID", "标题", "指派人", "优先级", "状态", "截止日期", "标签"]
    title = "所有任务" if all else f"项目任务列表 (共 {len(tasks)} 个)"
    print_table(headers, rows, title)


@task.command()
@click.argument("task_id")
def show(task_id: str):
    """显示任务详情"""
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    project = storage.get("projects", task["project_id"])
    sprint = storage.get("sprints", task["sprint_id"]) if task.get("sprint_id") else None
    
    priority_color = get_priority_color(task["priority"])
    status_color = get_status_color(task["status"])
    
    console.print(f"\n[bold blue]任务:[/bold blue] {task['title']}")
    console.print(f"[bold]ID:[/bold] {task['id']}")
    console.print(f"[bold]项目:[/bold] {project['name'] if project else '-'}")
    console.print(f"[bold]描述:[/bold] {task['description'] or '-'}")
    console.print(f"[bold]指派人:[/bold] {task.get('assignee') or '-'}")
    console.print(f"[bold]优先级:[/bold] [{priority_color}]{task['priority']}[/{priority_color}]")
    console.print(f"[bold]状态:[/bold] [{status_color}]{task['status']}[/{status_color}]")
    console.print(f"[bold]截止日期:[/bold] {format_date(task.get('due_date'))}")
    console.print(f"[bold]标签:[/bold] {', '.join(task.get('tags', [])) if task.get('tags') else '-'}")
    console.print(f"[bold]迭代:[/bold] {sprint['name'] if sprint else '-'}")
    console.print(f"[bold]排序:[/bold] {task.get('order', '-')}")
    console.print(f"[bold]创建时间:[/bold] {task['created_at']}")
    console.print(f"[bold]更新时间:[/bold] {task['updated_at']}")


@task.command()
@click.argument("task_id")
@click.argument("assignee")
def assign(task_id: str, assignee: str):
    """指派任务"""
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    project = storage.get("projects", task["project_id"])
    if project and assignee not in project["members"]:
        confirm = click.confirm(f"成员 '{assignee}' 不在项目中，是否继续？", default=True)
        if not confirm:
            return
    
    storage.update("tasks", task_id, {
        "assignee": assignee,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    print_success(f"任务 '{task['title']}' 已指派给 '{assignee}'")


@task.command()
@click.argument("task_id")
@click.argument("status", type=click.Choice(["todo", "doing", "review", "done", "blocked"]))
def status(task_id: str, status: str):
    """更新任务状态"""
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    storage.update("tasks", task_id, {
        "status": status,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    
    status_color = get_status_color(status)
    print_success(f"任务 '{task['title']}' 状态已更新为 [{status_color}]{status}[/{status_color}]")


@task.command()
@click.argument("task_id")
@click.argument("priority", type=click.Choice(["low", "medium", "high", "urgent"]))
def priority(task_id: str, priority: str):
    """设置任务优先级"""
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    storage.update("tasks", task_id, {
        "priority": priority,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    
    priority_color = get_priority_color(priority)
    print_success(f"任务 '{task['title']}' 优先级已设置为 [{priority_color}]{priority}[/{priority_color}]")


@task.command("due-date")
@click.argument("task_id")
@click.argument("due_date")
def set_due_date(task_id: str, due_date: str):
    """设置任务截止日期"""
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    parsed_date = parse_date(due_date)
    if not parsed_date:
        print_error(f"日期格式错误: {due_date}，请使用 YYYY-MM-DD 格式")
        return
    
    storage.update("tasks", task_id, {
        "due_date": parsed_date,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    print_success(f"任务 '{task['title']}' 截止日期已设置为 {parsed_date}")


@task.command("tag-add")
@click.argument("task_id")
@click.argument("tag")
def add_tag(task_id: str, tag: str):
    """添加标签"""
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    tags = task.get("tags", [])
    if tag in tags:
        print_error(f"标签 '{tag}' 已存在")
        return
    
    tags.append(tag)
    storage.update("tasks", task_id, {
        "tags": tags,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    print_success(f"已为任务 '{task['title']}' 添加标签 '{tag}'")


@task.command("tag-remove")
@click.argument("task_id")
@click.argument("tag")
def remove_tag(task_id: str, tag: str):
    """移除标签"""
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    tags = task.get("tags", [])
    if tag not in tags:
        print_error(f"标签 '{tag}' 不存在")
        return
    
    tags.remove(tag)
    storage.update("tasks", task_id, {
        "tags": tags,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    print_success(f"已从任务 '{task['title']}' 移除标签 '{tag}'")


@task.command()
@click.argument("query")
@click.option("--project-id", help="项目ID，不指定则搜索所有项目")
def search(query: str, project_id: Optional[str]):
    """搜索任务"""
    tasks = storage.load("tasks")
    
    if project_id:
        tasks = [t for t in tasks if t.get("project_id") == project_id]
    
    query_lower = query.lower()
    results = []
    for t in tasks:
        if (query_lower in t["title"].lower() or
            query_lower in t.get("description", "").lower() or
            query_lower in [x.lower() for x in t.get("tags", [])] or
            query_lower in t.get("assignee", "").lower()):
            results.append(t)
    
    if not results:
        print_info(f"未找到包含 '{query}' 的任务")
        return
    
    rows = []
    for t in results:
        priority_str = f"[{get_priority_color(t['priority'])}]{t['priority']}[/{get_priority_color(t['priority'])}]"
        status_str = f"[{get_status_color(t['status'])}]{t['status']}[/{get_status_color(t['status'])}]"
        rows.append([
            t["id"],
            t["title"],
            t.get("assignee", "-") or "-",
            priority_str,
            status_str,
            format_date(t.get("due_date"))
        ])
    
    headers = ["ID", "标题", "指派人", "优先级", "状态", "截止日期"]
    print_table(headers, rows, f"搜索结果: '{query}' (共 {len(results)} 个)")


@task.command()
@click.argument("task_id")
@click.argument("new_order", type=int)
def reorder(task_id: str, new_order: int):
    """调整任务顺序"""
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    project_id = task["project_id"]
    tasks = storage.filter("tasks", project_id=project_id)
    tasks.sort(key=lambda t: t.get("order", 999))
    
    old_order = task.get("order", len(tasks))
    new_order = max(1, min(new_order, len(tasks)))
    
    if old_order == new_order:
        print_info("顺序未改变")
        return
    
    for t in tasks:
        if t["id"] == task_id:
            continue
        t_order = t.get("order", 0)
        if old_order < new_order:
            if old_order < t_order <= new_order:
                t["order"] = t_order - 1
                storage.update("tasks", t["id"], {"order": t["order"]})
        else:
            if new_order <= t_order < old_order:
                t["order"] = t_order + 1
                storage.update("tasks", t["id"], {"order": t["order"]})
    
    storage.update("tasks", task_id, {
        "order": new_order,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    print_success(f"任务 '{task['title']}' 顺序已从 {old_order} 调整为 {new_order}")


@task.command()
@click.argument("task_id")
def delete(task_id: str):
    """删除任务"""
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    click.confirm(f"确定要删除任务 '{task['title']}' 吗？", abort=True)
    
    if task.get("sprint_id"):
        sprint = storage.get("sprints", task["sprint_id"])
        if sprint and task_id in sprint.get("task_ids", []):
            sprint["task_ids"].remove(task_id)
            storage.update("sprints", task["sprint_id"], {"task_ids": sprint["task_ids"]})
    
    storage.delete("tasks", task_id)
    print_success(f"任务 '{task['title']}' 已删除")
