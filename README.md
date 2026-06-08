# pm-cli - 项目管理命令行工具

为研发小团队设计的终端任务管理系统，支持项目、任务、迭代、报表和配置五大功能模块。

## 功能特性

### 📁 项目管理 (project)
- 创建、删除项目
- 切换当前项目
- 添加/移除项目成员
- 查看项目详情和成员列表

### ✅ 任务管理 (task)
- 新增任务，支持标题、描述、指派人、优先级、截止日期、标签
- 任务指派
- 优先级设置 (low/medium/high/urgent)
- 截止日期设置
- 标签管理
- 状态流转 (todo/doing/review/done/blocked)
- 任务搜索（按标题、描述、标签、指派人）
- 任务排序

### 🚀 迭代管理 (sprint)
- 创建迭代，支持名称、周期、目标
- 规划迭代范围（添加/移除任务）
- 调整迭代内任务顺序
- 关闭迭代（自动移出未完成任务）
- 查看迭代详情和进度

### 📊 报表统计 (report)
- **个人待办**: 查看指定成员的待办任务清单
- **逾期清单**: 查看所有逾期任务，支持按指派人筛选
- **燃尽概览**: 显示迭代燃尽分析、进度状态、按状态/优先级统计
- **完成率统计**: 按成员/状态/优先级/迭代维度统计完成率
- **每日站会**: 生成每日站会报表，显示各成员昨日完成、今日计划和阻塞项
- 支持 JSON/CSV/Markdown 格式导出

### ⚙️ 配置管理 (config)
- 设置默认视图 (list/kanban/board)
- 设置每日提醒时间
- 设置默认导出格式 (json/csv/md)
- 查看、导入、导出配置
- 重置配置为默认值

## 快速开始

### 安装

```bash
pip install -e .
```

### 初始化示例数据

```bash
pm init
```

### 查看状态

```bash
pm status
```

### 查看帮助

```bash
pm --help
pm project --help
pm task --help
pm sprint --help
pm report --help
pm config --help
```

## 数据存储

所有数据以 JSON 格式存储在用户目录下的 `.pmcli` 文件夹中：
- `projects.json` - 项目数据
- `tasks.json` - 任务数据
- `sprints.json` - 迭代数据
- `config.json` - 配置数据

## 常用命令示例

```bash
# 项目管理
pm project create "新项目" -d "项目描述"
pm project list
pm project switch <project_id>
pm project member-add "张三"
pm project member-list

# 任务管理
pm task add "完成登录功能" -a "张三" -p high -D 2024-01-31 -t "backend,auth"
pm task list
pm task list --status doing --assignee 张三
pm task show <task_id>
pm task assign <task_id> "李四"
pm task status <task_id> doing
pm task priority <task_id> urgent
pm task search "登录"
pm task reorder <task_id> 2

# 迭代管理
pm sprint create "Sprint 1" -s 2024-01-01 -e 2024-01-14 -g "完成核心功能"
pm sprint task-add <sprint_id> <task_id>
pm sprint reorder <sprint_id> <task_id> 1
pm sprint show <sprint_id>
pm sprint close <sprint_id>

# 报表统计
pm report my-todo -a "张三"
pm report overdue
pm report burndown
pm report completion --by member
pm report daily
pm report my-todo --export csv

# 配置管理
pm config show
pm config set default_view list
pm config reminder-time 09:30
pm config export-format md
```

## 许可证

MIT License
