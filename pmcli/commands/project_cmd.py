import click
from datetime import datetime
from typing import Optional

from pmcli.storage import storage
from pmcli.utils import (
    generate_id,
    print_table,
    print_success,
    print_error,
    print_info,
    get_priority_color,
    console
)


@click.group()
def project():
    """项目管理命令"""
    pass


@project.command()
@click.argument("name")
@click.option("--description", "-d", help="项目描述")
def create(name: str, description: Optional[str]):
    """创建新项目"""
    projects = storage.load("projects")
    for p in projects:
        if p["name"] == name:
            print_error(f"项目 '{name}' 已存在")
            return
    
    project_data = {
        "id": generate_id(),
        "name": name,
        "description": description or "",
        "members": [],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    storage.append("projects", project_data)
    
    config = storage.load("config")
    if config.get("current_project_id") is None:
        config["current_project_id"] = project_data["id"]
        storage.save("config", config)
        print_success(f"项目 '{name}' 创建成功，已设为当前项目")
    else:
        print_success(f"项目 '{name}' 创建成功")


@project.command("list")
def list_projects():
    """列出所有项目"""
    projects = storage.load("projects")
    if not projects:
        print_info("暂无项目，使用 'pm project create <name>' 创建第一个项目")
        return
    
    config = storage.load("config")
    current_id = config.get("current_project_id")
    
    rows = []
    for p in projects:
        prefix = "● " if p["id"] == current_id else "  "
        name = f"{prefix}{p['name']}"
        members = ", ".join(p["members"]) if p["members"] else "-"
        rows.append([
            p["id"],
            name,
            p["description"] or "-",
            members,
            len(p["members"]),
            p["created_at"]
        ])
    
    headers = ["ID", "名称", "描述", "成员", "成员数", "创建时间"]
    print_table(headers, rows, "项目列表")


@project.command()
@click.argument("project_id")
def switch(project_id: str):
    """切换当前项目"""
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    config = storage.load("config")
    config["current_project_id"] = project_id
    storage.save("config", config)
    print_success(f"已切换到项目 '{project['name']}'")


@project.command()
@click.option("--project-id", "-p", help="项目ID，不指定则使用当前项目")
def show(project_id: Optional[str]):
    """显示项目详情"""
    if not project_id:
        config = storage.load("config")
        project_id = config.get("current_project_id")
        if not project_id:
            print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
            return
    
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    tasks = storage.filter("tasks", project_id=project_id)
    sprints = storage.filter("sprints", project_id=project_id)
    
    console.print(f"\n[bold blue]项目:[/bold blue] {project['name']}")
    console.print(f"[bold]ID:[/bold] {project['id']}")
    console.print(f"[bold]描述:[/bold] {project['description'] or '-'}")
    console.print(f"[bold]创建时间:[/bold] {project['created_at']}")
    console.print(f"[bold]成员:[/bold] {', '.join(project['members']) if project['members'] else '-'}")
    console.print(f"[bold]任务数:[/bold] {len(tasks)}")
    console.print(f"[bold]迭代数:[/bold] {len(sprints)}")
    
    if tasks:
        status_counts = {}
        for t in tasks:
            status = t.get("status", "todo")
            status_counts[status] = status_counts.get(status, 0) + 1
        
        console.print("\n[bold]任务状态统计:[/bold]")
        for status, count in status_counts.items():
            color = get_priority_color(status) if status in ["high", "medium", "low"] else "blue"
            console.print(f"  [{color}]{status}: {count}[/{color}]")


@project.command("member-add")
@click.argument("member")
@click.option("--project-id", "-p", help="项目ID，不指定则使用当前项目")
def add_member(member: str, project_id: Optional[str]):
    """添加项目成员"""
    if not project_id:
        config = storage.load("config")
        project_id = config.get("current_project_id")
        if not project_id:
            print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
            return
    
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    if member in project["members"]:
        print_error(f"成员 '{member}' 已在项目中")
        return
    
    project["members"].append(member)
    storage.update("projects", project_id, {"members": project["members"]})
    print_success(f"已添加成员 '{member}' 到项目 '{project['name']}'")


@project.command("member-remove")
@click.argument("member")
@click.option("--project-id", "-p", help="项目ID，不指定则使用当前项目")
def remove_member(member: str, project_id: Optional[str]):
    """移除项目成员"""
    if not project_id:
        config = storage.load("config")
        project_id = config.get("current_project_id")
        if not project_id:
            print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
            return
    
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    if member not in project["members"]:
        print_error(f"成员 '{member}' 不在项目中")
        return
    
    project["members"].remove(member)
    storage.update("projects", project_id, {"members": project["members"]})
    print_success(f"已从项目 '{project['name']}' 移除成员 '{member}'")


@project.command("member-list")
@click.option("--project-id", "-p", help="项目ID，不指定则使用当前项目")
def list_members(project_id: Optional[str]):
    """列出项目成员"""
    if not project_id:
        config = storage.load("config")
        project_id = config.get("current_project_id")
        if not project_id:
            print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
            return
    
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    if not project["members"]:
        print_info("项目暂无成员")
        return
    
    tasks = storage.filter("tasks", project_id=project_id)
    
    rows = []
    for member in project["members"]:
        member_tasks = [t for t in tasks if t.get("assignee") == member]
        doing_tasks = [t for t in member_tasks if t.get("status") != "done"]
        rows.append([
            member,
            len(member_tasks),
            len(doing_tasks)
        ])
    
    headers = ["成员", "总任务数", "进行中任务"]
    print_table(headers, rows, f"项目 '{project['name']}' 成员列表")


@project.command()
@click.argument("project_id")
def delete(project_id: str):
    """删除项目"""
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    click.confirm(f"确定要删除项目 '{project['name']}' 吗？相关任务和迭代也将被删除", abort=True)
    
    tasks = storage.filter("tasks", project_id=project_id)
    for task in tasks:
        storage.delete("tasks", task["id"])
    
    sprints = storage.filter("sprints", project_id=project_id)
    for sprint in sprints:
        storage.delete("sprints", sprint["id"])
    
    storage.delete("projects", project_id)
    
    config = storage.load("config")
    if config.get("current_project_id") == project_id:
        projects = storage.load("projects")
        config["current_project_id"] = projects[0]["id"] if projects else None
        storage.save("config", config)
    
    print_success(f"项目 '{project['name']}' 已删除")
