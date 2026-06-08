import click
from rich.console import Console
from pmcli import __version__
from pmcli.commands.project_cmd import project
from pmcli.commands.task_cmd import task
from pmcli.commands.sprint_cmd import sprint
from pmcli.commands.report_cmd import report
from pmcli.commands.config_cmd import config
from pmcli.storage import storage
from pmcli.utils import print_info, console

@click.group()
@click.version_option(__version__, "-v", "--version")
def cli():
    """项目管理命令行工具 - 为研发小团队设计的终端任务管理系统
    
    使用 'pm <command> --help' 查看各命令详细用法
    """
    pass

cli.add_command(project, name="project")
cli.add_command(task, name="task")
cli.add_command(sprint, name="sprint")
cli.add_command(report, name="report")
cli.add_command(config, name="config")

@cli.command()
def status():
    """显示当前状态概览"""
    config = storage.load("config")
    current_project_id = config.get("current_project_id")
    
    if not current_project_id:
        print_info("还没有设置当前项目，使用 'pm project create <name>' 创建第一个项目")
        return
    
    project = storage.get("projects", current_project_id)
    if not project:
        print_info("当前项目不存在，请使用 'pm project switch <id>' 切换到有效项目")
        return
    
    tasks = storage.filter("tasks", project_id=current_project_id)
    sprints = storage.filter("sprints", project_id=current_project_id, status="active")
    
    total_tasks = len(tasks)
    done_tasks = len([t for t in tasks if t.get("status") == "done"])
    doing_tasks = len([t for t in tasks if t.get("status") == "doing"])
    todo_tasks = len([t for t in tasks if t.get("status") == "todo"])
    blocked_tasks = len([t for t in tasks if t.get("status") == "blocked"])
    
    from pmcli.utils import is_overdue
    overdue_tasks = len([t for t in tasks if is_overdue(t.get("due_date")) and t.get("status") != "done"])
    
    console.print(f"\n[bold blue]当前项目:[/bold blue] {project['name']} ({project['id']})")
    console.print(f"[bold]描述:[/bold] {project['description'] or '-'}")
    console.print(f"[bold]成员:[/bold] {', '.join(project['members']) if project['members'] else '-'}")
    console.print()
    
    if sprints:
        sprint = sprints[0]
        sprint_tasks = [storage.get("tasks", tid) for tid in sprint.get("task_ids", [])]
        sprint_tasks = [t for t in sprint_tasks if t]
        sprint_done = len([t for t in sprint_tasks if t.get("status") == "done"])
        sprint_total = len(sprint_tasks)
        sprint_rate = sprint_done / sprint_total * 100 if sprint_total > 0 else 0
        
        console.print(f"[bold]当前迭代:[/bold] {sprint['name']}")
        console.print(f"[bold]迭代进度:[/bold] {sprint_done}/{sprint_total} ({sprint_rate:.0f}%)")
        console.print()
    
    console.print("[bold]任务统计:[/bold]")
    console.print(f"  总计: {total_tasks}")
    console.print(f"  [green]已完成: {done_tasks}[/green]")
    console.print(f"  [blue]进行中: {doing_tasks}[/blue]")
    console.print(f"  [dim]待办: {todo_tasks}[/dim]")
    console.print(f"  [red]阻塞: {blocked_tasks}[/red]")
    if overdue_tasks > 0:
        console.print(f"  [red]逾期: {overdue_tasks}[/red]")
    
    if total_tasks > 0:
        overall_rate = done_tasks / total_tasks * 100
        console.print(f"\n[bold]总体完成率:[/bold] [green]{overall_rate:.1f}%[/green]")
    
    console.print()

@cli.command()
def init():
    """初始化示例数据"""
    click.confirm("确定要初始化示例数据吗？这将清除现有数据。", abort=True)
    
    storage.save("projects", [])
    storage.save("tasks", [])
    storage.save("sprints", [])
    
    from pmcli.utils import generate_id
    from datetime import datetime, timedelta
    
    project_id = generate_id()
    project_data = {
        "id": project_id,
        "name": "示例项目",
        "description": "这是一个示例项目，用于演示 pm-cli 的功能",
        "members": ["张三", "李四", "王五"],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    storage.append("projects", project_data)
    
    config = storage.load("config")
    config["current_project_id"] = project_id
    storage.save("config", config)
    
    sprint_id = generate_id()
    today = datetime.now()
    sprint_data = {
        "id": sprint_id,
        "name": "Sprint 1",
        "project_id": project_id,
        "start_date": today.strftime("%Y-%m-%d"),
        "end_date": (today + timedelta(days=14)).strftime("%Y-%m-%d"),
        "goal": "完成核心功能开发",
        "status": "active",
        "task_ids": [],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    storage.append("sprints", sprint_data)
    
    sample_tasks = [
        ("完成用户登录模块", "张三", "high", (today + timedelta(days=3)).strftime("%Y-%m-%d"), ["backend", "auth"], "doing"),
        ("设计数据库架构", "李四", "urgent", (today + timedelta(days=1)).strftime("%Y-%m-%d"), ["database", "design"], "done"),
        ("编写API文档", "王五", "medium", (today + timedelta(days=5)).strftime("%Y-%m-%d"), ["docs"], "todo"),
        ("前端页面开发", "张三", "medium", (today + timedelta(days=7)).strftime("%Y-%m-%d"), ["frontend"], "todo"),
        ("修复登录bug", "李四", "high", (today - timedelta(days=1)).strftime("%Y-%m-%d"), ["bugfix"], "blocked"),
        ("代码审查", "王五", "low", (today + timedelta(days=10)).strftime("%Y-%m-%d"), ["review"], "todo"),
    ]
    
    for i, (title, assignee, priority, due_date, tags, status) in enumerate(sample_tasks):
        task_id = generate_id()
        task_data = {
            "id": task_id,
            "title": title,
            "description": f"这是任务 '{title}' 的描述信息",
            "project_id": project_id,
            "assignee": assignee,
            "priority": priority,
            "due_date": due_date,
            "tags": tags,
            "status": status,
            "sprint_id": sprint_id if i < 4 else None,
            "order": i + 1,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        storage.append("tasks", task_data)
        
        if i < 4:
            sprint = storage.get("sprints", sprint_id)
            sprint["task_ids"].append(task_id)
            storage.update("sprints", sprint_id, {"task_ids": sprint["task_ids"]})
    
    console.print("\n[green][OK] 示例数据初始化完成[/green]")
    console.print("\n现在可以尝试以下命令:")
    console.print("  pm status              # 查看当前状态")
    console.print("  pm project list        # 查看项目列表")
    console.print("  pm task list           # 查看任务列表")
    console.print("  pm sprint list         # 查看迭代列表")
    console.print("  pm report my-todo      # 查看待办清单")
    console.print("  pm report burndown     # 查看燃尽图")
    console.print("  pm config show         # 查看配置")

def main():
    cli()

if __name__ == "__main__":
    main()
