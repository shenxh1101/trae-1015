import click
from datetime import datetime
from typing import Optional, List

from pmcli.storage import storage
from pmcli.utils import (
    generate_id,
    parse_date,
    format_date,
    print_table,
    print_success,
    print_error,
    print_info,
    get_status_color,
    get_priority_color,
    console
)


@click.group()
def sprint():
    """迭代管理命令"""
    pass


def get_current_project_id() -> Optional[str]:
    config = storage.load("config")
    return config.get("current_project_id")


@sprint.command()
@click.argument("name")
@click.option("--start-date", "-s", help="开始日期 (YYYY-MM-DD)")
@click.option("--end-date", "-e", help="结束日期 (YYYY-MM-DD)")
@click.option("--goal", "-g", help="迭代目标")
@click.option("--project-id", help="项目ID，不指定则使用当前项目")
def create(name: str, start_date: Optional[str], end_date: Optional[str],
           goal: Optional[str], project_id: Optional[str]):
    """创建新迭代"""
    if not project_id:
        project_id = get_current_project_id()
        if not project_id:
            print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
            return
    
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    sprints = storage.filter("sprints", project_id=project_id)
    for s in sprints:
        if s["name"] == name:
            print_error(f"迭代 '{name}' 已存在")
            return
    
    parsed_start = parse_date(start_date) if start_date else datetime.now().strftime("%Y-%m-%d")
    parsed_end = parse_date(end_date) if end_date else None
    
    if parsed_start and parsed_end:
        if parsed_start > parsed_end:
            print_error("开始日期不能晚于结束日期")
            return
    
    sprint_data = {
        "id": generate_id(),
        "name": name,
        "project_id": project_id,
        "start_date": parsed_start,
        "end_date": parsed_end,
        "goal": goal or "",
        "status": "active",
        "task_ids": [],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    storage.append("sprints", sprint_data)
    print_success(f"迭代 '{name}' 创建成功，ID: {sprint_data['id']}")


@sprint.command("list")
@click.option("--project-id", help="项目ID，不指定则使用当前项目")
@click.option("--status", "-s", help="按状态筛选 (active/closed)")
@click.option("--all", "-A", is_flag=True, help="显示所有项目的迭代")
def list_sprints(project_id: Optional[str], status: Optional[str], all: bool):
    """列出迭代"""
    sprints = storage.load("sprints")
    
    if not all:
        if not project_id:
            project_id = get_current_project_id()
            if not project_id:
                print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
                return
        sprints = [s for s in sprints if s.get("project_id") == project_id]
    
    if status:
        sprints = [s for s in sprints if s.get("status", "").lower() == status.lower()]
    
    if not sprints:
        print_info("暂无迭代")
        return
    
    sprints.sort(key=lambda s: s.get("start_date", ""), reverse=True)
    
    rows = []
    for s in sprints:
        tasks = [storage.get("tasks", tid) for tid in s.get("task_ids", [])]
        tasks = [t for t in tasks if t]
        done_tasks = [t for t in tasks if t.get("status") == "done"]
        completion = f"{len(done_tasks)}/{len(tasks)}" if tasks else "-"
        
        status_color = "green" if s.get("status") == "active" else "dim"
        status_str = f"[{status_color}]{s.get('status')}[/{status_color}]"
        
        rows.append([
            s["id"],
            s["name"],
            status_str,
            format_date(s.get("start_date")),
            format_date(s.get("end_date")),
            completion,
            len(tasks),
            s.get("goal", "-") or "-"
        ])
    
    headers = ["ID", "名称", "状态", "开始日期", "结束日期", "完成度", "任务数", "目标"]
    print_table(headers, rows, "迭代列表")


@sprint.command()
@click.argument("sprint_id")
def show(sprint_id: str):
    """显示迭代详情"""
    sprint = storage.get("sprints", sprint_id)
    if not sprint:
        print_error(f"迭代 ID '{sprint_id}' 不存在")
        return
    
    project = storage.get("projects", sprint["project_id"])
    tasks = [storage.get("tasks", tid) for tid in sprint.get("task_ids", [])]
    tasks = [t for t in tasks if t]
    
    console.print(f"\n[bold blue]迭代:[/bold blue] {sprint['name']}")
    console.print(f"[bold]ID:[/bold] {sprint['id']}")
    console.print(f"[bold]项目:[/bold] {project['name'] if project else '-'}")
    console.print(f"[bold]状态:[/bold] {sprint.get('status', '-')}")
    console.print(f"[bold]开始日期:[/bold] {format_date(sprint.get('start_date'))}")
    console.print(f"[bold]结束日期:[/bold] {format_date(sprint.get('end_date'))}")
    console.print(f"[bold]目标:[/bold] {sprint.get('goal') or '-'}")
    console.print(f"[bold]任务数:[/bold] {len(tasks)}")
    
    if tasks:
        console.print("\n[bold]任务列表:[/bold]")
        rows = []
        for t in tasks:
            priority_str = f"[{get_priority_color(t['priority'])}]{t['priority']}[/{get_priority_color(t['priority'])}]"
            status_str = f"[{get_status_color(t['status'])}]{t['status']}[/{get_status_color(t['status'])}]"
            rows.append([
                str(t.get("order", "-")),
                t["id"],
                t["title"],
                t.get("assignee", "-") or "-",
                priority_str,
                status_str
            ])
        
        headers = ["顺序", "ID", "标题", "指派人", "优先级", "状态"]
        print_table(headers, rows)
        
        done_count = len([t for t in tasks if t.get("status") == "done"])
        console.print(f"\n[bold]完成进度:[/bold] {done_count}/{len(tasks)} ({int(done_count/len(tasks)*100) if tasks else 0}%)")


@sprint.command("task-add")
@click.argument("sprint_id")
@click.argument("task_id")
def add_task(sprint_id: str, task_id: str):
    """添加任务到迭代"""
    sprint = storage.get("sprints", sprint_id)
    if not sprint:
        print_error(f"迭代 ID '{sprint_id}' 不存在")
        return
    
    if sprint.get("status") == "closed":
        print_error("迭代已关闭，无法添加任务")
        return
    
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    if task.get("project_id") != sprint.get("project_id"):
        print_error("任务和迭代不属于同一个项目")
        return
    
    task_ids = sprint.get("task_ids", [])
    if task_id in task_ids:
        print_error(f"任务 '{task['title']}' 已在迭代中")
        return
    
    task_ids.append(task_id)
    storage.update("sprints", sprint_id, {"task_ids": task_ids})
    
    if task.get("sprint_id") != sprint_id:
        storage.update("tasks", task_id, {
            "sprint_id": sprint_id,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    
    print_success(f"已将任务 '{task['title']}' 添加到迭代 '{sprint['name']}'")


@sprint.command("task-remove")
@click.argument("sprint_id")
@click.argument("task_id")
def remove_task(sprint_id: str, task_id: str):
    """从迭代移除任务"""
    sprint = storage.get("sprints", sprint_id)
    if not sprint:
        print_error(f"迭代 ID '{sprint_id}' 不存在")
        return
    
    if sprint.get("status") == "closed":
        print_error("迭代已关闭，无法移除任务")
        return
    
    task = storage.get("tasks", task_id)
    if not task:
        print_error(f"任务 ID '{task_id}' 不存在")
        return
    
    task_ids = sprint.get("task_ids", [])
    if task_id not in task_ids:
        print_error(f"任务 '{task['title']}' 不在迭代中")
        return
    
    task_ids.remove(task_id)
    storage.update("sprints", sprint_id, {"task_ids": task_ids})
    
    if task.get("sprint_id") == sprint_id:
        storage.update("tasks", task_id, {
            "sprint_id": None,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    
    print_success(f"已从迭代 '{sprint['name']}' 移除任务 '{task['title']}'")


@sprint.command("reorder")
@click.argument("sprint_id")
@click.argument("task_id")
@click.argument("new_position", type=int)
def reorder_task(sprint_id: str, task_id: str, new_position: int):
    """调整迭代内任务顺序"""
    sprint = storage.get("sprints", sprint_id)
    if not sprint:
        print_error(f"迭代 ID '{sprint_id}' 不存在")
        return
    
    if sprint.get("status") == "closed":
        print_error("迭代已关闭，无法调整顺序")
        return
    
    task_ids = sprint.get("task_ids", [])
    if task_id not in task_ids:
        print_error(f"任务 ID '{task_id}' 不在迭代中")
        return
    
    new_position = max(1, min(new_position, len(task_ids)))
    old_position = task_ids.index(task_id) + 1
    
    if old_position == new_position:
        print_info("顺序未改变")
        return
    
    task_ids.remove(task_id)
    task_ids.insert(new_position - 1, task_id)
    
    storage.update("sprints", sprint_id, {"task_ids": task_ids})
    
    for i, tid in enumerate(task_ids):
        task = storage.get("tasks", tid)
        if task:
            storage.update("tasks", tid, {
                "order": i + 1,
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
    
    print_success(f"任务顺序已调整: 位置 {old_position} -> {new_position}")


@sprint.command()
@click.argument("sprint_id")
def close(sprint_id: str):
    """关闭迭代"""
    sprint = storage.get("sprints", sprint_id)
    if not sprint:
        print_error(f"迭代 ID '{sprint_id}' 不存在")
        return
    
    if sprint.get("status") == "closed":
        print_info("迭代已关闭")
        return
    
    click.confirm(f"确定要关闭迭代 '{sprint['name']}' 吗？", abort=True)
    
    storage.update("sprints", sprint_id, {"status": "closed"})
    
    unfinished_tasks = []
    for tid in sprint.get("task_ids", []):
        task = storage.get("tasks", tid)
        if task and task.get("status") != "done":
            unfinished_tasks.append(task)
            storage.update("tasks", tid, {
                "sprint_id": None,
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
    
    print_success(f"迭代 '{sprint['name']}' 已关闭")
    
    if unfinished_tasks:
        console.print(f"\n[yellow]以下未完成任务已移出迭代:[/yellow]")
        for t in unfinished_tasks:
            console.print(f"  - {t['title']} ({t['id']})")


@sprint.command()
@click.argument("sprint_id")
def delete(sprint_id: str):
    """删除迭代"""
    sprint = storage.get("sprints", sprint_id)
    if not sprint:
        print_error(f"迭代 ID '{sprint_id}' 不存在")
        return
    
    click.confirm(f"确定要删除迭代 '{sprint['name']}' 吗？", abort=True)
    
    for tid in sprint.get("task_ids", []):
        task = storage.get("tasks", tid)
        if task and task.get("sprint_id") == sprint_id:
            storage.update("tasks", tid, {
                "sprint_id": None,
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
    
    storage.delete("sprints", sprint_id)
    print_success(f"迭代 '{sprint['name']}' 已删除")
