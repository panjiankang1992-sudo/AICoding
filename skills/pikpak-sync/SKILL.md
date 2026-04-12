---
name: pikpak-sync
description: 这是一个专门用于将 PikPak 云端数据**异步同步**到本地存储的高级技能。它不仅负责下载文件，还负责在下载完成后自动将云端文件移动到备份目录，实现“下载+归档”的一站式处理。
---
# Skill: PikPak Sync

##  触发条件
当用户的输入包含以下任一意图时，**必须**激活此技能：

1.  **关键词触发**：
    -   包含“同步PikPak” (Sync)
    -   包含“备份PikPak” (Backup)
    -   包含“PikPak同步” (Sync)
    -   包含“PikPak备份” (Backup)
    -   包含“下载并移动PikPak” (Download and move)
2.  **场景触发**：
    -   用户希望把云盘的某个文件夹完整复制到本地。
    -   用户提到“下完记得归档”或“下完移到备份”。

##  工作流

### 1.提取构造参数

#### cloud_path (云端路径) - [必填]
-   **提取逻辑**：识别用户提到的云端文件夹名称。
-   **示例**：
    -   “同步 **My Twitter**...” -> `cloud_path = "/My Twitter"`
    -   “把 **Movies/Action** 备份...” -> `cloud_path = "/Movies/Action"`
-   **缺失处理**：如果用户未指定云端路径，**必须追问**用户：“请告诉我您想同步云盘里的哪个文件夹？”

#### download_path (本地路径) - [可选/默认]
-   **提取逻辑**：识别用户提到的本地 Windows 路径。
-   **示例**：
    -   “...到 **D:/Transfer/**” -> `download_path = "D:/Transfer/"`
-   **默认值**：如果用户未指定本地路径，**默认使用** `"D:/Transfer/"` (或者你可以设定为你常用的路径)，**不要**询问用户，直接执行以体现智能。

#### max_transfers (并发数) - [可选]
-   **默认值**：`4`
-   **智能调整**：
    -   如果用户提到“快一点”、“极速”、“全速” -> 设置为 `8` 或 `10`。
    -   如果用户提到“网络不好”、“慢速” -> 设置为 `2`。

#### retries (重试次数) - [可选]
-   **默认值**：`10` (考虑到云下载的不稳定性，默认给较高的重试次数)。
-   **智能调整**：
    -   如果用户提到“网络很差”、“多试几次” -> 设置为 `20`。

### 2. 执行同步操作
-   **唯一工具**：仅调用 `pikpak_sync_item`。

```bash
python D:/MyCode/AICoding/funciton/pikpak_rclone_auto.py --cloud-dir {cloud_path} --local-dir {download_path} --max-transfers {max_transfers} --retries {retries}
```

- 样例:
```bash
python D:/MyCode/AICoding/funciton/pikpak_rclone_auto.py --cloud-dir "/My Pack" --local-dir "D:/Transfer/" --max-transfers 4 --retries 10
```


##  对话示例

**用户**：帮我把 `My Twitter` 同步到 `E:/Backup/`。
**AI (思考)**：检测到“同步”意图。提取 `cloud_path="My Twitter"`, `download_path="E:/Backup/"`。使用默认并发。
**AI (行动)**：调用 `pikpak_sync_item(cloud_path="My Twitter", download_path="E:/Backup/")`
**AI (回复)**：好的，已启动后台同步任务，正在将 `My Twitter` 下载到 `E:/Backup/` 并进行归档。

**用户**：我想备份云盘里的电影，快点下。
**AI (思考)**：检测到“备份”意图。用户未指定具体文件夹（缺失 `cloud_path`）。
**AI (回复)**：没问题。请问您想备份云盘里的哪个文件夹？（例如 "Movies" 或 "My Pack"？）

**用户**：把 `Anime` 目录镜像到本地，网络不太好，稳一点。
**AI (思考)**：检测到“镜像”意图。`cloud_path="Anime"`。用户要求“稳一点”，设置 `retries=20`, `max_transfers=2`。
**AI (行动)**：调用 `pikpak_sync_item(cloud_path="Anime", download_path="D:/Transfer/", max_transfers=2, retries=20)`
>
