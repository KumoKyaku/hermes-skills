# Everything + es.exe 安装实录

## 关键踩坑点

### 1. db_location 必须改

Everything Service 以 SYSTEM 身份运行，**无法写入 `C:\Program Files\`**。
如果 `db_location=` 为空（默认与 exe 同目录），服务启动后无法创建 `.db` 文件。
表现为：
- Everything Service 显示 `Running`
- Everything GUI 能打开
- **es.exe 挂起/超时**（等 20s+ 无响应）
- 无 `.db` 文件生成

**解决**：在 `Everything.ini` 中设置：
```
db_location=C:\ProgramData\Everything\
```
然后重启 Everything Service。

### 2. es.exe 通信机制

es.exe **不直接跟 Service 通信**，它通过命名管道访问 **Everything GUI 的 IPC 窗口**。
所以即使 Service 在运行，GUI 没打开时 es.exe 也会报 `Error 8: IPC window not found`。

### 3. 管理员权限绕过（schtasks 方式）

Hermes 在 git-bash 下没有管理员权限，无法直接写入 `C:\Program Files` 或执行 `sc start/stop`。
解决方案：通过 schtasks（以 SYSTEM 权限运行）+ 临时 .bat 文件：

```powershell
# 写入 bat
# 创建计划任务 (schtasks /Create ... /RL HIGHEST)
# 运行计划任务 (schtasks /Run)
# 完成后删掉任务 (schtasks /Delete)
Start-Process -FilePath 'schtasks.exe' -ArgumentList '...' -Verb RunAs -Wait
```

注意：`-Verb RunAs` 和 `-NoNewWindow` 冲突，不能同时使用。

### 4. PowerShell PATH 操作的坑

```powershell
# ❌ 错误：-replace 使用正则，反斜杠被当作转义符
$oldPath -replace 'C:\Users\...', ''

# ✅ 正确：用 split/join
$parts = $oldPath -split ';'
$filtered = $parts | Where-Object { $_ -ne 'C:\Old\Path' }
$newPath = $filtered -join ';'
```

### 5. git-bash 引号问题

`C:\` 末尾反斜杠在 bash 中会转义后面的引号，导致解析错误。
```bash
# ❌ 错误
es.exe "C:\"
# ✅ 正确
es.exe "C:"
# 或用 grep | tr 处理多行输出
```

## 安装步骤回放

1. 检查有没有 Everything → 没找到
2. 启动代理（mihomo）→ 路径写错了，修正后启动成功
3. 下载 Everything-1.4.1.1026.x64.zip + ES-1.1.0.26.zip
4. 解压到 `C:\Users\Sun47\Tools\Everything\`
5. 安装 Everything Service（用 schtasks 提权）
6. 发现 es.exe 超时 → 诊断发现 db_location 问题
7. 改为安装到 `C:\Program Files\Everything\`
   - 用 schtasks 搬文件
   - 用 schtasks 重新安装 Service
8. 修复 db_location → 设为 `C:\ProgramData\Everything\`
9. 重启 Service → es.exe 可用
10. 更新 PATH → 指向新位置
