#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
归档bot下载文件技能
支持归档图片、视频、电子书和其他文件类型
"""

import os
import sys
import json
import shutil
import argparse
import re
from datetime import datetime
from pathlib import Path

def load_config(config_path):
    """加载配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"配置文件 {config_path} 不存在")
        return None
    except json.JSONDecodeError as e:
        print(f"配置文件格式错误: {e}")
        return None

def get_file_type(file_path):
    """根据文件扩展名判断文件类型"""
    ext = file_path.suffix.lower()
    
    # 图片类型
    image_exts = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.svg'}
    # 视频类型
    video_exts = {'.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv', '.webm', '.m4v'}
    # 电子书类型
    ebook_exts = {'.pdf', '.epub', '.mobi', '.azw', '.azw3', '.txt', '.doc', '.docx'}
    
    if ext in image_exts:
        return 'image'
    elif ext in video_exts:
        return 'video'
    elif ext in ebook_exts:
        return 'ebook'
    else:
        return 'other'

def clean_ebook_filename(filename):
    """
    清理电子书文件名 - 专门处理你提到的样例
    样例：满唐华彩---8ce47b46-20ce-4a1a-a833-b4fe3fd67977.txt -> 满唐华彩.txt
    """
    # 分离文件名和扩展名
    name_parts = filename.rsplit('.', 1)
    if len(name_parts) == 2:
        base_name, ext = name_parts
        ext = '.' + ext
    else:
        base_name = filename
        ext = ''
    
    if not base_name:
        return 'ebook' + ext
    
    # 创建工作副本
    cleaned_base = base_name
    
    # 1. 移除标准UUID格式 (带连字符的)
    uuid_pattern = r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
    cleaned_base = re.sub(uuid_pattern, '', cleaned_base)
    
    # 2. 移除连续的分隔符（如 ---, ___, 等）
    cleaned_base = re.sub(r'[-_]{2,}', ' ', cleaned_base)
    
    # 3. 移除日期格式 (YYYY-MM-DD, YYYYMMDD)
    cleaned_base = re.sub(r'\d{4}-\d{2}-\d{2}', '', cleaned_base)
    cleaned_base = re.sub(r'\d{8}', '', cleaned_base)
    
    # 4. 移除时间格式 (HH:MM:SS)
    cleaned_base = re.sub(r'\d{2}:\d{2}:\d{2}', '', cleaned_base)
    
    # 5. 移除独立的长数字序列（可能是时间戳）
    cleaned_base = re.sub(r'\b\d{8,}\b', '', cleaned_base)
    
    # 6. 移除特殊符号，但保留字母、数字、中文、空格
    cleaned_base = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', cleaned_base, flags=re.UNICODE)
    
    # 7. 合并多个空格为单个空格
    cleaned_base = re.sub(r'\s+', ' ', cleaned_base)
    cleaned_base = cleaned_base.strip()
    
    # 8. 移除开头和结尾的非文字字符
    cleaned_base = re.sub(r'^[^a-zA-Z0-9\u4e00-\u9fff]+|[^a-zA-Z0-9\u4e00-\u9fff]+$', '', cleaned_base)
    
    # 如果清理后为空，则使用默认名称
    if not cleaned_base:
        cleaned_base = 'ebook'
    
    return cleaned_base + ext

def create_target_path(base_path, file_type, timestamp):
    """根据文件类型和时间戳创建目标路径"""
    if file_type in ['image', 'video']:
        # 图片和视频：先确保 media 目录存在，然后创建年月/yyyyMM/日期/yyyyMMdd
        media_path = base_path / 'media'
        year_month = timestamp.strftime('%Y%m')
        date_str = timestamp.strftime('%Y%m%d')
        return media_path / year_month / date_str
    elif file_type == 'ebook':
        # 电子书：ebook目录
        return base_path / 'ebook'
    else:
        # 其他文件：other目录
        return base_path / 'other'

def get_unique_filename(target_dir, filename, timestamp):
    """
    获取唯一的文件名，如果文件已存在则添加日期后缀
    """
    target_file = target_dir / filename
    counter = 1
    
    while target_file.exists():
        # 分离文件名和扩展名
        name_parts = filename.rsplit('.', 1)
        if len(name_parts) == 2:
            base_name, ext = name_parts
            ext = '.' + ext
        else:
            base_name = filename
            ext = ''
        
        # 添加日期字符串作为后缀
        date_suffix = timestamp.strftime('%Y%m%d')
        if counter == 1:
            new_filename = f"{base_name}_{date_suffix}{ext}"
        else:
            new_filename = f"{base_name}_{date_suffix}_{counter}{ext}"
        
        target_file = target_dir / new_filename
        counter += 1
    
    return target_file

def move_files(source_dirs, target_dir, dry_run=False):
    """移动文件并返回统计信息"""
    stats = {
        'total': 0,
        'image': 0,
        'video': 0,
        'ebook': 0,
        'other': 0
    }
    moved_files = []
    
    # 确保目标目录存在
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    
    # 处理每个源目录
    for source_dir in source_dirs:
        source_path = Path(source_dir)
        if not source_path.exists():
            print(f"源目录不存在: {source_dir}")
            continue
            
        # 遍历源目录中的所有文件
        for file_path in source_path.rglob('*'):
            if file_path.is_file():
                file_type = get_file_type(file_path)
                file_timestamp = datetime.fromtimestamp(file_path.stat().st_mtime)
                target_subdir = create_target_path(target_dir, file_type, file_timestamp)
                
                # 创建目标子目录（包括所有父目录）
                target_subdir.mkdir(parents=True, exist_ok=True)
                
                # 处理电子书文件名清理
                original_filename = file_path.name
                if file_type == 'ebook':
                    cleaned_filename = clean_ebook_filename(original_filename)
                    # 如果清理后的文件名与原文件名不同，显示清理信息
                    if cleaned_filename != original_filename:
                        print(f"清理电子书文件名: {original_filename} -> {cleaned_filename}")
                    target_filename = cleaned_filename
                else:
                    target_filename = original_filename
                
                # 获取唯一的目标文件路径（处理重复文件名）
                target_file = get_unique_filename(target_subdir, target_filename, file_timestamp)
                
                # 移动文件
                if not dry_run:
                    try:
                        shutil.move(str(file_path), str(target_file))
                        print(f"已移动: {file_path} -> {target_file}")
                    except Exception as e:
                        print(f"移动失败 {file_path}: {e}")
                        continue
                
                # 更新统计
                stats['total'] += 1
                stats[file_type] += 1
                moved_files.append({
                    'source': str(file_path),
                    'target': str(target_file),
                    'type': file_type,
                    'original_name': original_filename,
                    'cleaned_name': target_filename if file_type == 'ebook' else original_filename
                })
    
    return stats, moved_files

def main():
    parser = argparse.ArgumentParser(description='归档bot下载文件')
    parser.add_argument('--source', nargs='+', help='源目录列表（可选，不指定则使用配置文件）')
    parser.add_argument('--target', help='目标目录（可选，不指定则使用配置文件）')
    parser.add_argument('--config', help='配置文件路径')
    parser.add_argument('--dry-run', action='store_true', help='仅显示将要执行的操作，不实际移动文件')
    
    args = parser.parse_args()
    
    # 如果没有指定配置文件，则使用脚本所在目录下的 config.schema.json
    if args.config is None:
        script_dir = Path(__file__).parent
        config_path = script_dir / 'config.schema.json'
    else:
        config_path = Path(args.config)
    
    # 加载配置
    config = load_config(str(config_path))
    if not config:
        sys.exit(1)
    
    # 获取源目录和目标目录
    if args.source:
        source_dirs = args.source
    else:
        source_dirs = list(config['config']['source_directories'].values())
    
    target_dir = args.target if args.target else config['config']['target_directory']
    
    print(f"源目录: {source_dirs}")
    print(f"目标目录: {target_dir}")
    print(f"干运行模式: {'是' if args.dry_run else '否'}")
    print("-" * 50)
    
    # 执行移动操作
    stats, moved_files = move_files(source_dirs, target_dir, args.dry_run)
    
    # 输出总结
    print("\n" + "="*60)
    print("归档完成总结:")
    print(f"本次移动了 {stats['total']} 个文件，其中:")
    print(f"  - 图片: {stats['image']} 个")
    print(f"  - 视频: {stats['video']} 个")
    print(f"  - 电子书: {stats['ebook']} 个")
    print(f"  - 其他类型文件: {stats['other']} 个")
    
    if moved_files:
        print("\n移动的文件列表（按原文件夹目录排序）:")
        print("-" * 80)
        # 按源路径排序
        moved_files.sort(key=lambda x: x['source'])
        current_source_dir = ""
        for item in moved_files:
            source_dir = os.path.dirname(item['source'])
            if source_dir != current_source_dir:
                print(f"\n源目录: {source_dir}")
                current_source_dir = source_dir
            if item['type'] == 'ebook' and item['original_name'] != item['cleaned_name']:
                print(f"  {item['original_name']} -> {os.path.basename(item['target'])} (已清理)")
            else:
                print(f"  {os.path.basename(item['source'])} -> {item['target']}")
    
    print("="*60)

if __name__ == "__main__":
    main()