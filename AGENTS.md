# AGENTS.md

## Quick Start

```bash
# Start PikPak MCP server
python custom_mcp/pikpak/pikpak_mcp.py

# Run archive bot manually
python skills/archive-bot-downloads/scripts/archive_files.py --source "path" --target "path"
```

## Key Commands

- **Run tests**: `pytest` (from repo root)
- **Python path**: Scripts must add `sys.path.insert(0, os.getcwd())` to import `custom_mcp`

## Architecture

- **MCP Server**: `custom_mcp/pikpak/pikpak_mcp.py` (FastMCP, exposes pikpak_* tools)
- **Core operations**: `custom_mcp/pikpak/func/pikpak_operations.py` (retry logic, rclone backend)
- **Skills**: `skills/{archive-bot-downloads,file_archive,pikpak-sync}/SKILL.md` - each skill is self-contained with scripts and config
- **Specs**: `specs/{number}-{name}/` contains spec.md, plan.md, tasks.md for features

## Critical Config (custom_mcp/config/config.json)

- `pikpak.rclone_path`: `D:/software/rclone/rclone.exe`
- `pikpak.remote_name`: `mypikpak`
- `pikpak.default_local_dir`: `D:/Transfer/`
- MySQL datasource at `192.168.1.8:3306` (password: `YUyutian/1015`)

## Skills Execution Pattern

Skills that run Python scripts follow this pattern:
1. `where python` to find interpreter
2. `cd` to skill's `scripts/` directory
3. Execute `archive_files.py` with `--source`, `--target`, `--dry-run`

## Spec Workflow (speckit)

If using speckit-* skills:
1. `speckit-specify` - create spec.md from description
2. `speckit-plan` - generate plan.md
3. `speckit-tasks` - generate tasks.md
4. `speckit-implement` - execute tasks

## Important Conventions

- **File organization**: media→`media/yyyyMM/yyyyMMdd/`, ebooks→`ebook/` (UUID cleaned), other→`other/`
- **Ebook cleanup**: Removes UUIDs, timestamps, consecutive separators (e.g., `满唐华彩---8ce47b46...txt` → `满唐华彩.txt`)
- **Retry**: Default 10 retries with exponential backoff
- **Concurrency**: ThreadPoolExecutor with 5 max transfers

## Platform Notes

- Windows environment (PowerShell, backslash paths in config)
- rclone executable must exist at configured path or be in PATH

## User Preferences

- **Language**: Chinese (use Chinese for all responses)

使用 oh-my-opencode 的多代理模式，所有子代理回复和规划必须使用简体中文。
优先使用异步 sub-agents 处理并行任务。