# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an AI-powered automation system that integrates with PikPak cloud storage and rclone for automated file management. The system consists of MCP (Model Context Protocol) services and OpenClaw agent skills for managing cloud downloads, file synchronization, and archiving. The architecture is built around a modular design that enables AI models to interact with PikPak cloud storage through standardized tools.

## Architecture

### Core Components

1. **MCP Server** (`custom_mcp/pikpak/pikpak_mcp.py`): Main MCP server that exposes cloud management tools to AI models (consolidated with tools)
2. **PikPak Core Operations** (`custom_mcp/pikpak/func/pikpak_operations.py`): Comprehensive cloud management operations using rclone backend
3. **RClone Adapter** (`custom_mcp/pikpak/func/rclone_adapter.py`): Low-level integration layer for rclone operations
4. **File Sync Manager** (`custom_mcp/pikpak/func/file_sync_manager.py`): Asynchronous file synchronization management
5. **Configuration System** (`custom_mcp/config/`): Centralized configuration management for the application
6. **Logging System** (`custom_mcp/log/`): Universal logging infrastructure with rotation and formatting

### Skills Architecture

The project implements three main automation skills in the `skills/` directory:

1. **Archive Bot Downloads** (`skills/archive-bot-downloads/`): Automatically archives files downloaded by Telegram/QQ bots with intelligent classification
2. **Auto Downloader by PikPak** (`skills/auto-downloader-by-pikpak/`): Handles magnet/HTTP links and adds them to cloud downloads
3. **PikPak Sync** (`skills/pikpak-sync/`): Synchronizes cloud data to local storage with automatic archiving

### Key Technologies

- **MCP (Model Context Protocol)**: For exposing tools to AI models
- **FastMCP**: Fast implementation of Model Context Protocol
- **rclone**: As the backend for cloud storage operations
- **PikPak Cloud Storage**: Primary cloud platform for downloads and sync
- **Concurrent Processing**: ThreadPoolExecutor for parallel operations

## Development Guidelines

### Running the System

To start the MCP server:
```bash
python custom_mcp/pikpak/pikpak_mcp.py
```

To run individual components:
```bash
python -c "from custom_mcp.pikpak.func.pikpak_operations import PikPakOperations; from custom_mcp.config.config import ConfigHandler; config = ConfigHandler(); ops = PikPakOperations(config)"
```

To run the archive bot:
```bash
python skills/archive-bot-downloads/scripts/archive_files.py --source "/path/to/source" --target "/path/to/target"
```

### Key Configuration

- **rclone executable path**: Located at `D:\software\rclone\rclone.exe` (fallback to system PATH)
- **rclone remote name**: Default is `mypikpak`
- **Cloud backup directory**: `/backup`
- **Local transfer directory**: `D:/Transfer/`
- **Max concurrent transfers**: 5 threads
- **Retry attempts**: 10 times
- **Max file size for sync**: As per rclone configuration

### Available Tools

The MCP server exposes these key tools (defined in `custom_mcp/pikpak/pikpak_mcp.py`):

- `pikpak_list_files`: Query file lists from cloud storage
- `pikpak_get_file_details`: Get detailed information about files/folders
- `pikpak_move_item`: Move files/folders in cloud storage
- `pikpak_delete_item`: Delete files/folders from cloud storage
- `pikpak_cloud_download`: Initiate cloud downloads from URLs
- `pikpak_sync_to_local`: Asynchronously sync cloud data to local with automatic archiving

### File Organization

The system intelligently categorizes files:
- **Images/Video**: Stored in `media/yyyyMM/yyyyMMdd/` structure
- **Ebooks**: Cleaned of UUIDs/time stamps and stored in `ebook/` directory
- **Other files**: Stored in `other/` directory

## Module Structure

```
custom_mcp/
├── __init__.py
├── config/
│   ├── __init__.py
│   └── config.py                 # Configuration management system
├── log/
│   ├── __init__.py
│   └── logger.py                 # Universal logging infrastructure
└── pikpak/
    ├── __init__.py
    ├── pikpak_mcp.py            # MCP server with all tools consolidated
    └── func/
        ├── __init__.py
        ├── pikpak_operations.py  # Core operations implementation
        ├── rclone_adapter.py     # rclone integration layer
        ├── file_sync_manager.py  # Concurrent sync operations
        └── exceptions.py         # Custom exception classes
```

## Common Development Tasks

### Adding New MCP Tools

1. Implement the core functionality in `custom_mcp/pikpak/func/pikpak_operations.py`
2. Add a new tool function decorated with `@mcp.tool()` in `custom_mcp/pikpak/pikpak_mcp.py`
3. Follow the existing patterns for error handling and logging
4. Ensure the function signature accepts `params: Dict[str, Any]` and returns `Dict[str, Any]`

### Modifying Cloud Operations

- Core operations logic is in `custom_mcp/pikpak/func/pikpak_operations.py`
- File sync management is in `custom_mcp/pikpak/func/file_sync_manager.py`
- RClone integration is in `custom_mcp/pikpak/func/rclone_adapter.py`
- MCP tools are in `custom_mcp/pikpak/pikpak_mcp.py`
- Update configuration options in the config module to ensure consistency

### Configuration Management

- Configuration system is in `custom_mcp/config/config.py`
- All components use the centralized config handler
- Update configuration options in the config module to ensure consistency
- Configuration loading supports fallback values and validation

### Archive Logic

The archive system includes sophisticated filename cleaning for ebooks, removing UUIDs, timestamps, and consecutive separators while preserving meaningful content in the skills directory.

## Error Handling & Retry Logic

The system implements robust error handling with:
- Automatic retry mechanism with configurable attempts (default: 10)
- Exponential backoff strategy for temporary failures
- Proper classification of permanent vs. transient errors
- Comprehensive logging of all operations and failures
- Connection timeout handling and graceful degradation

## Logging System

- Uses project-wide logging infrastructure from `custom_mcp/log/logger.py`
- Log rotation with 2MB size limit and 10 file retention
- Structured logging with timestamps and component identification
- Separate loggers for different system components
- Detailed operation logging with context information

## Key Files

- `custom_mcp/pikpak/pikpak_mcp.py` - Main MCP server with all exposed tools (single file implementation)
- `custom_mcp/pikpak/func/pikpak_operations.py` - Core cloud operations implementation with retry logic
- `custom_mcp/pikpak/func/rclone_adapter.py` - Direct rclone interaction layer with error handling
- `custom_mcp/pikpak/func/file_sync_manager.py` - Asynchronous sync management with thread pooling
- `custom_mcp/config/config.py` - Centralized configuration management
- `custom_mcp/log/logger.py` - Universal logging system with rotation