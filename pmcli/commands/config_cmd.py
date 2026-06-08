import click
import json
import os
from typing import Optional

from pmcli.storage import storage
from pmcli.utils import print_success, print_error, print_info, console


@click.group()
def config():
    """配置管理命令"""
    pass


@config.command("show")
def show_config():
    """显示当前配置"""
    config = storage.load("config")
    
    console.print("\n[bold blue]当前配置:[/bold blue]")
    console.print(f"  默认视图: {config.get('default_view', 'list')}")
    console.print(f"  提醒时间: {config.get('reminder_time', '09:00')}")
    console.print(f"  导出格式: {config.get('export_format', 'json')}")
    
    current_project_id = config.get("current_project_id")
    if current_project_id:
        project = storage.get("projects", current_project_id)
        if project:
            console.print(f"  当前项目: {project['name']} ({current_project_id})")
        else:
            console.print(f"  当前项目: {current_project_id} (项目不存在)")
    else:
        console.print(f"  当前项目: 未设置")
    
    console.print(f"\n[dim]配置文件路径: {storage.files['config']}[/dim]")


@config.command("set")
@click.argument("key")
@click.argument("value")
def set_config(key: str, value: str):
    """设置配置项"""
    key = key.replace("-", "_")
    valid_keys = ["default_view", "reminder_time", "export_format"]
    
    if key not in valid_keys:
        print_error(f"无效的配置项: {key}。有效的配置项: {', '.join(valid_keys)}")
        return
    
    if key == "default_view" and value not in ["list", "kanban", "board"]:
        print_error(f"无效的视图: {value}。有效值: list, kanban, board")
        return
    
    if key == "export_format" and value not in ["json", "csv", "md"]:
        print_error(f"无效的导出格式: {value}。有效值: json, csv, md")
        return
    
    if key == "reminder_time":
        import re
        if not re.match(r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$", value):
            print_error(f"无效的时间格式: {value}。请使用 HH:MM 格式 (如 09:00)")
            return
    
    config = storage.load("config")
    config[key] = value
    storage.save("config", config)
    print_success(f"已设置 {key} = {value}")


@config.command("default-view")
@click.argument("view", type=click.Choice(["list", "kanban", "board"]))
def set_default_view(view: str):
    """设置默认视图"""
    config = storage.load("config")
    config["default_view"] = view
    storage.save("config", config)
    print_success(f"默认视图已设置为: {view}")


@config.command("reminder-time")
@click.argument("time")
def set_reminder_time(time: str):
    """设置每日提醒时间 (HH:MM 格式)"""
    import re
    if not re.match(r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$", time):
        print_error(f"无效的时间格式: {time}。请使用 HH:MM 格式 (如 09:00)")
        return
    
    config = storage.load("config")
    config["reminder_time"] = time
    storage.save("config", config)
    print_success(f"提醒时间已设置为: {time}")


@config.command("export-format")
@click.argument("format", type=click.Choice(["json", "csv", "md"]))
def set_export_format(format: str):
    """设置默认导出格式"""
    config = storage.load("config")
    config["export_format"] = format
    storage.save("config", config)
    print_success(f"默认导出格式已设置为: {format}")


@config.command("list")
def list_config():
    """列出所有配置项"""
    config = storage.load("config")
    
    rows = []
    for key, value in config.items():
        if key == "current_project_id" and value:
            project = storage.get("projects", value)
            display_value = f"{project['name']} ({value})" if project else value
        else:
            display_value = value or "-"
        rows.append([key, display_value])
    
    from pmcli.utils import print_table
    headers = ["配置项", "值"]
    print_table(headers, rows, "配置列表")


@config.command("reset")
@click.option("--force", "-f", is_flag=True, help="不提示直接重置")
def reset_config(force: bool):
    """重置配置为默认值"""
    if not force:
        click.confirm("确定要重置所有配置为默认值吗？", abort=True)
    
    default_config = {
        "default_view": "list",
        "reminder_time": "09:00",
        "export_format": "json",
        "current_project_id": None
    }
    
    storage.save("config", default_config)
    print_success("配置已重置为默认值")


@config.command("export")
@click.argument("file_path", required=False)
def export_config(file_path: Optional[str]):
    """导出配置"""
    config = storage.load("config")
    
    if not file_path:
        file_path = "pm_config.json"
    
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print_success(f"配置已导出到: {os.path.abspath(file_path)}")


@config.command("import")
@click.argument("file_path")
def import_config(file_path: str):
    """导入配置"""
    if not os.path.exists(file_path):
        print_error(f"文件不存在: {file_path}")
        return
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            new_config = json.load(f)
    except json.JSONDecodeError:
        print_error(f"无效的 JSON 文件: {file_path}")
        return
    
    valid_keys = ["default_view", "reminder_time", "export_format", "current_project_id"]
    filtered_config = {k: v for k, v in new_config.items() if k in valid_keys}
    
    click.confirm(f"确定要导入配置吗？将覆盖当前配置。", abort=True)
    
    current_config = storage.load("config")
    current_config.update(filtered_config)
    storage.save("config", current_config)
    
    print_success(f"配置已从 {file_path} 导入")
