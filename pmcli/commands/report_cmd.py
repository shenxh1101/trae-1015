import click
import json
import csv
from datetime import datetime, date, timedelta
from typing import Optional, Dict, List
from io import StringIO

from pmcli.storage import storage
from pmcli.utils import (
    format_date,
    is_overdue,
    print_table,
    print_panel,
    print_success,
    print_error,
    print_info,
    get_status_color,
    get_priority_color,
    progress_bar,
    console
)


@click.group()
def report():
    """报表命令"""
    pass


def get_current_project_id() -> Optional[str]:
    config = storage.load("config")
    return config.get("current_project_id")


def export_data(data: Dict, filename: str, format: str):
    config = storage.load("config")
    export_format = format or config.get("export_format", "json")
    
    if export_format == "json":
        with open(f"{filename}.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print_success(f"数据已导出到 {filename}.json")
    elif export_format == "csv":
        if isinstance(data, list):
            with open(f"{filename}.csv", "w", encoding="utf-8-sig", newline="") as f:
                if data:
                    writer = csv.DictWriter(f, fieldnames=data[0].keys())
                    writer.writeheader()
                    writer.writerows(data)
        print_success(f"数据已导出到 {filename}.csv")
    elif export_format == "md":
        with open(f"{filename}.md", "w", encoding="utf-8") as f:
            f.write(f"# {filename}\n\n")
            if isinstance(data, list) and data:
                headers = "| " + " | ".join(data[0].keys()) + " |\n"
                separator = "| " + " | ".join(["---"] * len(data[0])) + " |\n"
                f.write(headers)
                f.write(separator)
                for row in data:
                    f.write("| " + " | ".join([str(v) for v in row.values()]) + " |\n")
        print_success(f"数据已导出到 {filename}.md")


@report.command("my-todo")
@click.option("--assignee", "-a", help="成员名称，不指定则显示所有未完成任务")
@click.option("--project-id", help="项目ID，不指定则使用当前项目")
@click.option("--export", "-e", help="导出格式 (json/csv/md)")
def my_todo(assignee: Optional[str], project_id: Optional[str], export: Optional[str]):
    """个人待办清单"""
    if not project_id:
        project_id = get_current_project_id()
    
    tasks = storage.load("tasks")
    if project_id:
        tasks = [t for t in tasks if t.get("project_id") == project_id]
    
    if assignee:
        tasks = [t for t in tasks if t.get("assignee", "").lower() == assignee.lower()]
    
    tasks = [t for t in tasks if t.get("status") != "done"]
    
    if not tasks:
        print_info("暂无待办任务")
        return
    
    tasks.sort(key=lambda t: (
        {"urgent": 0, "high": 1, "medium": 2, "low": 3}.get(t.get("priority", "medium"), 2),
        t.get("due_date") or "9999-12-31"
    ))
    
    rows = []
    export_data_list = []
    for t in tasks:
        project = storage.get("projects", t["project_id"])
        priority_color = get_priority_color(t["priority"])
        status_color = get_status_color(t["status"])
        
        due_date = format_date(t.get("due_date"))
        overdue = is_overdue(t.get("due_date"))
        if overdue:
            due_date = f"[red]{due_date} (逾期)[/red]"
        
        priority_str = f"[{priority_color}]{t['priority']}[/{priority_color}]"
        status_str = f"[{status_color}]{t['status']}[/{status_color}]"
        
        rows.append([
            t["id"],
            project["name"] if project else "-",
            t["title"],
            priority_str,
            status_str,
            due_date,
            ", ".join(t.get("tags", [])) if t.get("tags") else "-"
        ])
        
        export_data_list.append({
            "ID": t["id"],
            "项目": project["name"] if project else "-",
            "标题": t["title"],
            "指派人": t.get("assignee", "-"),
            "优先级": t["priority"],
            "状态": t["status"],
            "截止日期": format_date(t.get("due_date")),
            "标签": ", ".join(t.get("tags", [])) if t.get("tags") else "-"
        })
    
    headers = ["ID", "项目", "标题", "优先级", "状态", "截止日期", "标签"]
    title = f"{assignee + ' 的' if assignee else ''}待办清单 (共 {len(tasks)} 个)"
    print_table(headers, rows, title)
    
    if export:
        export_data(export_data_list, f"todo_{datetime.now().strftime('%Y%m%d')}", export)


@report.command("overdue")
@click.option("--project-id", help="项目ID，不指定则使用当前项目")
@click.option("--assignee", "-a", help="按指派人筛选")
@click.option("--export", "-e", help="导出格式 (json/csv/md)")
def overdue(project_id: Optional[str], assignee: Optional[str], export: Optional[str]):
    """逾期任务清单"""
    if not project_id:
        project_id = get_current_project_id()
    
    tasks = storage.load("tasks")
    if project_id:
        tasks = [t for t in tasks if t.get("project_id") == project_id]
    
    if assignee:
        tasks = [t for t in tasks if t.get("assignee", "").lower() == assignee.lower()]
    
    overdue_tasks = [t for t in tasks if is_overdue(t.get("due_date")) and t.get("status") != "done"]
    
    if not overdue_tasks:
        print_success("没有逾期任务 🎉")
        return
    
    overdue_tasks.sort(key=lambda t: t.get("due_date", ""))
    
    rows = []
    export_data_list = []
    today = date.today()
    
    for t in overdue_tasks:
        project = storage.get("projects", t["project_id"])
        due_date = datetime.strptime(t["due_date"], "%Y-%m-%d").date()
        days_overdue = (today - due_date).days
        
        priority_color = get_priority_color(t["priority"])
        status_color = get_status_color(t["status"])
        
        priority_str = f"[{priority_color}]{t['priority']}[/{priority_color}]"
        status_str = f"[{status_color}]{t['status']}[/{status_color}]"
        
        rows.append([
            t["id"],
            project["name"] if project else "-",
            t["title"],
            t.get("assignee", "-") or "-",
            priority_str,
            status_str,
            format_date(t.get("due_date")),
            f"[red]{days_overdue} 天[/red]"
        ])
        
        export_data_list.append({
            "ID": t["id"],
            "项目": project["name"] if project else "-",
            "标题": t["title"],
            "指派人": t.get("assignee", "-"),
            "优先级": t["priority"],
            "状态": t["status"],
            "截止日期": format_date(t.get("due_date")),
            "逾期天数": days_overdue
        })
    
    headers = ["ID", "项目", "标题", "指派人", "优先级", "状态", "截止日期", "逾期天数"]
    title = f"逾期任务清单 (共 {len(overdue_tasks)} 个)"
    print_table(headers, rows, title)
    
    if export:
        export_data(export_data_list, f"overdue_{datetime.now().strftime('%Y%m%d')}", export)


@report.command("burndown")
@click.option("--sprint-id", "-s", help="迭代ID，不指定则使用当前活动迭代")
@click.option("--project-id", help="项目ID，不指定则使用当前项目")
def burndown(sprint_id: Optional[str], project_id: Optional[str]):
    """燃尽概览"""
    if not project_id:
        project_id = get_current_project_id()
        if not project_id:
            print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
            return
    
    if not sprint_id:
        sprints = storage.filter("sprints", project_id=project_id, status="active")
        if sprints:
            sprint_id = sprints[0]["id"]
        else:
            print_error("没有活动迭代，请指定迭代ID")
            return
    
    sprint = storage.get("sprints", sprint_id)
    if not sprint:
        print_error(f"迭代 ID '{sprint_id}' 不存在")
        return
    
    task_ids = sprint.get("task_ids", [])
    tasks = [storage.get("tasks", tid) for tid in task_ids]
    tasks = [t for t in tasks if t]
    
    if not tasks:
        print_info("迭代中暂无任务")
        return
    
    total_tasks = len(tasks)
    done_tasks = len([t for t in tasks if t.get("status") == "done"])
    remaining_tasks = total_tasks - done_tasks
    
    start_date = datetime.strptime(sprint.get("start_date"), "%Y-%m-%d").date() if sprint.get("start_date") else date.today()
    end_date = datetime.strptime(sprint.get("end_date"), "%Y-%m-%d").date() if sprint.get("end_date") else start_date + timedelta(days=14)
    today = date.today()
    
    total_days = (end_date - start_date).days + 1
    days_passed = (today - start_date).days + 1
    days_remaining = (end_date - today).days
    
    if days_passed < 0:
        days_passed = 0
    if days_remaining < 0:
        days_remaining = 0
    
    ideal_burn_rate = total_tasks / total_days if total_days > 0 else 0
    actual_burn_rate = done_tasks / days_passed if days_passed > 0 else 0
    projected_completion = remaining_tasks / actual_burn_rate if actual_burn_rate > 0 else 999
    
    console.print(f"\n[bold blue]迭代:[/bold blue] {sprint['name']}")
    console.print(f"[bold]周期:[/bold] {format_date(sprint.get('start_date'))} ~ {format_date(sprint.get('end_date'))}")
    console.print(f"[bold]已过天数:[/bold] {days_passed} / {total_days} 天")
    console.print(f"[bold]剩余天数:[/bold] {days_remaining} 天\n")
    
    console.print("[bold]任务进度:[/bold]")
    progress_bar(total_tasks, done_tasks, "完成进度")
    
    console.print(f"\n[bold]燃尽分析:[/bold]")
    console.print(f"  总任务数: {total_tasks}")
    console.print(f"  已完成: [green]{done_tasks}[/green]")
    console.print(f"  剩余: [yellow]{remaining_tasks}[/yellow]")
    console.print(f"  理想燃尽率: {ideal_burn_rate:.2f} 任务/天")
    console.print(f"  实际燃尽率: {actual_burn_rate:.2f} 任务/天")
    
    if actual_burn_rate >= ideal_burn_rate:
        console.print(f"  进度状态: [green][OK] 进度正常[/green]")
    else:
        delay_days = projected_completion - days_remaining
        console.print(f"  进度状态: [red][X] 进度滞后[/red]")
        if delay_days > 0:
            console.print(f"  预计延期: [red]{delay_days:.0f} 天[/red]")
    
    console.print("\n[bold]按状态统计:[/bold]")
    status_counts = {}
    for t in tasks:
        status = t.get("status", "todo")
        status_counts[status] = status_counts.get(status, 0) + 1
    
    for status, count in status_counts.items():
        color = get_status_color(status)
        console.print(f"  [{color}]{status}: {count}[/{color}] ({count/total_tasks*100:.0f}%)")
    
    console.print("\n[bold]按优先级统计:[/bold]")
    priority_counts = {}
    for t in tasks:
        priority = t.get("priority", "medium")
        priority_counts[priority] = priority_counts.get(priority, 0) + 1
    
    priority_order = ["urgent", "high", "medium", "low"]
    for priority in priority_order:
        if priority in priority_counts:
            count = priority_counts[priority]
            color = get_priority_color(priority)
            console.print(f"  [{color}]{priority}: {count}[/{color}] ({count/total_tasks*100:.0f}%)")


@report.command("completion")
@click.option("--project-id", help="项目ID，不指定则使用当前项目")
@click.option("--by", "-b", type=click.Choice(["member", "status", "priority", "sprint"]), default="member", help="按什么维度统计")
@click.option("--export", "-e", help="导出格式 (json/csv/md)")
def completion(project_id: Optional[str], by: str, export: Optional[str]):
    """完成率统计"""
    if not project_id:
        project_id = get_current_project_id()
        if not project_id:
            print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
            return
    
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    tasks = storage.filter("tasks", project_id=project_id)
    
    if not tasks:
        print_info("项目暂无任务")
        return
    
    total_tasks = len(tasks)
    done_tasks = len([t for t in tasks if t.get("status") == "done"])
    overall_rate = done_tasks / total_tasks * 100 if total_tasks > 0 else 0
    
    console.print(f"\n[bold blue]项目:[/bold blue] {project['name']}")
    console.print(f"[bold]总任务数:[/bold] {total_tasks}")
    console.print(f"[bold]已完成:[/bold] {done_tasks}")
    console.print(f"[bold]进行中:[/bold] {len([t for t in tasks if t.get('status') == 'doing'])}")
    console.print(f"[bold]总体完成率:[/bold] [green]{overall_rate:.1f}%[/green]\n")
    
    if by == "member":
        members = project["members"]
        if not members:
            print_info("项目暂无成员")
            return
        
        rows = []
        export_data_list = []
        for member in members:
            member_tasks = [t for t in tasks if t.get("assignee") == member]
            if not member_tasks:
                continue
            member_done = len([t for t in member_tasks if t.get("status") == "done"])
            rate = member_done / len(member_tasks) * 100
            rate_color = "green" if rate >= 70 else "yellow" if rate >= 40 else "red"
            
            rows.append([
                member,
                len(member_tasks),
                member_done,
                len(member_tasks) - member_done,
                f"[{rate_color}]{rate:.1f}%[/{rate_color}]"
            ])
            
            export_data_list.append({
                "成员": member,
                "总任务数": len(member_tasks),
                "已完成": member_done,
                "未完成": len(member_tasks) - member_done,
                "完成率": f"{rate:.1f}%"
            })
        
        headers = ["成员", "总任务", "已完成", "未完成", "完成率"]
        print_table(headers, rows, "按成员完成率统计")
        
    elif by == "status":
        status_counts = {}
        for t in tasks:
            status = t.get("status", "todo")
            status_counts[status] = status_counts.get(status, 0) + 1
        
        rows = []
        export_data_list = []
        for status, count in status_counts.items():
            color = get_status_color(status)
            rows.append([
                f"[{color}]{status}[/{color}]",
                count,
                f"{count/total_tasks*100:.1f}%"
            ])
            export_data_list.append({
                "状态": status,
                "数量": count,
                "占比": f"{count/total_tasks*100:.1f}%"
            })
        
        headers = ["状态", "数量", "占比"]
        print_table(headers, rows, "按状态统计")
        
    elif by == "priority":
        priority_counts = {}
        for t in tasks:
            priority = t.get("priority", "medium")
            priority_counts[priority] = priority_counts.get(priority, 0) + 1
        
        priority_order = ["urgent", "high", "medium", "low"]
        rows = []
        export_data_list = []
        for priority in priority_order:
            if priority in priority_counts:
                count = priority_counts[priority]
                color = get_priority_color(priority)
                priority_tasks = [t for t in tasks if t.get("priority") == priority]
                done_count = len([t for t in priority_tasks if t.get("status") == "done"])
                rate = done_count / count * 100 if count > 0 else 0
                
                rows.append([
                    f"[{color}]{priority}[/{color}]",
                    count,
                    done_count,
                    f"{rate:.1f}%"
                ])
                export_data_list.append({
                    "优先级": priority,
                    "总数": count,
                    "已完成": done_count,
                    "完成率": f"{rate:.1f}%"
                })
        
        headers = ["优先级", "总数", "已完成", "完成率"]
        print_table(headers, rows, "按优先级完成率统计")
        
    elif by == "sprint":
        sprints = storage.filter("sprints", project_id=project_id)
        if not sprints:
            print_info("项目暂无迭代")
            return
        
        rows = []
        export_data_list = []
        for sprint in sprints:
            sprint_tasks = [storage.get("tasks", tid) for tid in sprint.get("task_ids", [])]
            sprint_tasks = [t for t in sprint_tasks if t]
            if not sprint_tasks:
                continue
            
            done_count = len([t for t in sprint_tasks if t.get("status") == "done"])
            rate = done_count / len(sprint_tasks) * 100
            status_color = "green" if sprint.get("status") == "active" else "dim"
            rate_color = "green" if rate >= 70 else "yellow" if rate >= 40 else "red"
            
            rows.append([
                sprint["name"],
                f"[{status_color}]{sprint.get('status')}[/{status_color}]",
                len(sprint_tasks),
                done_count,
                f"[{rate_color}]{rate:.1f}%[/{rate_color}]"
            ])
            export_data_list.append({
                "迭代": sprint["name"],
                "状态": sprint.get("status"),
                "总任务": len(sprint_tasks),
                "已完成": done_count,
                "完成率": f"{rate:.1f}%"
            })
        
        headers = ["迭代", "状态", "总任务", "已完成", "完成率"]
        print_table(headers, rows, "按迭代完成率统计")
    
    if export and export_data_list:
        export_data(export_data_list, f"completion_{by}_{datetime.now().strftime('%Y%m%d')}", export)


@report.command("daily")
@click.option("--assignee", "-a", help="成员名称")
@click.option("--project-id", help="项目ID，不指定则使用当前项目")
@click.option("--export", "-e", help="导出格式 (json/csv/md)")
def daily(assignee: Optional[str], project_id: Optional[str], export: Optional[str]):
    """每日站会报表"""
    if not project_id:
        project_id = get_current_project_id()
        if not project_id:
            print_error("没有当前项目，请先使用 'pm project switch <id>' 切换")
            return
    
    project = storage.get("projects", project_id)
    if not project:
        print_error(f"项目 ID '{project_id}' 不存在")
        return
    
    tasks = storage.filter("tasks", project_id=project_id)
    today = date.today()
    
    console.print(f"\n[bold blue]每日站会报表 - {today.strftime('%Y-%m-%d')}[/bold blue]")
    console.print(f"[bold]项目:[/bold] {project['name']}\n")
    
    members = project["members"]
    if assignee:
        members = [m for m in members if m.lower() == assignee.lower()]
    
    if not members:
        members = list(set([t.get("assignee") for t in tasks if t.get("assignee")]))
    
    export_data_list = []
    
    for member in members:
        if not member:
            continue
        
        member_tasks = [t for t in tasks if t.get("assignee") == member]
        done_yesterday = [t for t in member_tasks if t.get("status") == "done"]
        doing_today = [t for t in member_tasks if t.get("status") in ["doing", "review"]]
        blocked = [t for t in member_tasks if t.get("status") == "blocked"]
        todo = [t for t in member_tasks if t.get("status") == "todo"]
        
        console.print(f"[bold]{member}:[/bold]")
        
        if done_yesterday:
            console.print(f"  [green][OK] 昨日完成:[/green]")
            for t in done_yesterday:
                console.print(f"    - {t['title']}")
        
        if doing_today:
            console.print(f"  [blue]-> 今日计划:[/blue]")
            for t in doing_today:
                console.print(f"    - {t['title']}")
        
        if blocked:
            console.print(f"  [red][X] 阻塞:[/red]")
            for t in blocked:
                console.print(f"    - {t['title']}")
        
        if not done_yesterday and not doing_today and not blocked:
            console.print(f"  [dim]暂无任务[/dim]")
        
        console.print()
        
        export_data_list.append({
            "成员": member,
            "昨日完成": ", ".join([t['title'] for t in done_yesterday]),
            "今日计划": ", ".join([t['title'] for t in doing_today]),
            "阻塞": ", ".join([t['title'] for t in blocked]),
            "待办": len(todo)
        })
    
    if export and export_data_list:
        export_data(export_data_list, f"daily_{today.strftime('%Y%m%d')}", export)
