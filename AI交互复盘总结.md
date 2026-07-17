# 🤖 AI 交互复盘总结

> 项目：轻量级 GPU/节点状态巡检小助手
> 作者：KC | 时间：2026-07-17

---

## 一、踩过的坑（AI 交互中的真实问题）

### 坑 1：Prompt 太模糊，AI 给出了"万能模板"而非针对性方案

**问题描述：**
最初只说"帮我写一个 GPU 巡检脚本推送到工作群"，没有指定平台和系统。AI 给出了一个同时支持 Linux/Windows/macOS、飞书/钉钉/企业微信/Slack 的"大而全"方案，代码超过 500 行，逻辑复杂，反而不好用。

**根本原因：**
Prompt 缺少两个关键约束：
- 目标平台（WPS 协作）
- 运行环境（Windows）

**怎么掰回来的：**
追加了明确的约束条件：
> "只需要支持 Windows，推送到 WPS 协作群机器人 Webhook，不需要兼容其他平台"

AI 立刻收窄了方案，代码从 500 行缩减到 3 个清晰模块，每个模块职责单一。

---

### 坑 2：AI 默认假设有 NVIDIA GPU，生成了依赖 `nvidia-smi` 的代码

**问题描述：**
AI 在没有确认 GPU 类型的情况下，直接生成了调用 `nvidia-smi` 的代码。实际运行时报错：
```
nvidia-smi : 无法将"nvidia-smi"项识别为 cmdlet、函数、脚本文件或可运行程序的名称
```

**根本原因：**
本机是 Intel Iris Xe 集成显卡，没有 NVIDIA 驱动，`nvidia-smi` 根本不存在。AI 没有主动询问 GPU 类型，直接做了错误假设。

**怎么掰回来的：**
把完整报错信息喂给 AI：
> "运行报错如下：[粘贴报错] 我的机器是 Intel 集成显卡，没有 NVIDIA GPU，请修改方案"

AI 立刻给出了双路方案：
1. **优先尝试 `nvidia-smi`**（有 NVIDIA GPU 时自动使用）
2. **回退到 WMI**（Windows 通用，适配 Intel/AMD/NVIDIA）

这个方案反而比原来更健壮，能自动适配不同 GPU 类型。

---

### 坑 3：WPS Webhook 消息格式与 AI 预设不符，导致 400 错误

**问题描述：**
AI 按照企业微信 Webhook 的格式生成了消息体：
```json
{
  "msgtype": "markdown",
  "markdown": { "content": "..." }
}
```
实际推送时 WPS 返回：
```
400 Bad Request: {"result":"InvalidArgument","msg":"Markdown message is empty"}
```

**根本原因：**
WPS 协作的 Webhook API 与企业微信格式相似但不完全相同：
- 企业微信用 `markdown.content`
- WPS 协作用 `markdown.text`

AI 没有 WPS 协作 Webhook 的准确文档，套用了企业微信的格式。

**怎么掰回来的：**
用"探测法"让 AI 帮我写测试脚本，逐步排查：
```python
# 先测 text 类型
payload = {"msgtype": "text", "text": {"content": "测试"}}
# → 200 OK，说明 URL 和网络没问题

# 再测 markdown，换字段名
payload = {"msgtype": "markdown", "markdown": {"text": "## 测试"}}
# → 200 OK，找到正确字段名！
```

把测试结果告诉 AI，AI 立刻定位到问题并修复了 `notifier.py` 中的字段名。

---

### 坑 4：成功响应判断逻辑写错

**问题描述：**
AI 生成的成功判断代码是：
```python
if result.get("errcode", -1) == 0 or result.get("code", -1) == 0:
```
但 WPS 协作成功时返回的是：
```json
{"result": "ok"}
```
导致推送实际成功了，但程序打印"推送失败"。

**怎么掰回来的：**
把实际响应体告诉 AI，AI 补充了 WPS 的判断条件：
```python
if result.get("result") == "ok" or result.get("errcode", -1) == 0:
```

---

## 二、哪次 Prompt 没写好，AI 开始"胡说八道"

**最典型的一次：**

❌ **糟糕的 Prompt：**
> "帮我写一个监控脚本，把 GPU 状态发到群里"

AI 的回应：生成了一个基于 `prometheus` + `grafana` + `alertmanager` 的完整监控栈方案，还附带了 Docker Compose 配置，完全超出了"轻量级脚本"的范畴。

**问题分析：**
- 没有说明"轻量级"的具体含义
- 没有说明目标群平台
- 没有说明运行环境
- "监控"这个词让 AI 联想到了企业级监控方案

✅ **改进后的 Prompt：**
> "帮我写一个 Python 脚本（不依赖 Docker，不需要数据库），在 Windows 上采集 CPU/内存/磁盘/GPU 状态，通过 HTTP POST 推送到 WPS 协作群机器人 Webhook，代码分成采集、推送、配置三个文件"

改进点：
1. **明确技术栈**：Python 脚本，不用 Docker
2. **明确平台**：Windows + WPS 协作
3. **明确输出格式**：三个文件，职责分离
4. **明确范围**：不需要数据库、不需要持久化

---

## 三、最终实现用了哪些组件，为什么选它

### 组件清单

| 组件 | 用途 | 选择理由 |
|------|------|---------|
| `psutil` | 采集 CPU/内存/磁盘 | Python 跨平台系统信息库，API 简洁，无需管理员权限，Windows/Linux 通用 |
| `subprocess` + `nvidia-smi` | 采集 NVIDIA GPU 数据 | nvidia-smi 是 NVIDIA 官方工具，数据最权威，温度/利用率/功耗一次性获取 |
| `subprocess` + `PowerShell WMI` | 采集 Intel/AMD GPU 数据 | Windows 内置 WMI 接口，无需额外安装，能获取显卡型号和显存 |
| `subprocess` + `ping` | 网络连通性检测 | 系统内置命令，无需依赖，能获取延迟数据 |
| `requests` | HTTP 推送 Webhook | Python 最主流的 HTTP 库，接口简单，错误处理完善 |
| `argparse` | 命令行参数解析 | Python 标准库，支持 `--local` / `--loop` 参数，无需额外安装 |

### 为什么这套组合能说明白

**1. `psutil` 的选择逻辑：**
- 不用 `wmi` 库（需要额外安装且只支持 Windows）
- 不用 `ctypes` 直接调用 Win32 API（太底层，代码复杂）
- `psutil` 一行代码 `psutil.cpu_percent(interval=1)` 就能拿到 CPU 使用率，且在 Linux 上同样有效，方便后续扩展

**2. 双路 GPU 采集的设计逻辑：**
```
有 NVIDIA GPU → nvidia-smi（温度/利用率/显存/功耗，数据完整）
     ↓ 失败
无 NVIDIA GPU → WMI（型号/显存/驱动，基础信息）
```
这个设计让脚本在任何 Windows 机器上都能运行，不会因为没有 NVIDIA GPU 就崩溃。

**3. `requests` 而非 `urllib` 的选择逻辑：**
- `urllib` 是标准库，但处理 JSON、编码、错误需要写很多样板代码
- `requests` 让推送逻辑只需 5 行，且异常类型清晰（`ConnectionError` / `Timeout` / `HTTPError`），方便针对性提示用户

**4. 三文件模块化设计的逻辑：**
```
config.py   → 配置与业务逻辑解耦，用户只改这一个文件
collector.py → 采集与推送解耦，方便单独测试采集结果
notifier.py  → 推送逻辑集中，换平台只改这一个文件
main.py      → 流程编排，不含业务逻辑
```
这个设计让"排错"变得容易：推送失败时只看 `notifier.py`，数据不对时只看 `collector.py`。

---

## 四、经验总结

| 经验 | 具体做法 |
|------|---------|
| **Prompt 要有约束** | 明确说平台、系统、技术栈、输出格式，避免 AI 给"万能方案" |
| **报错要完整喂给 AI** | 把完整错误信息 + 环境说明一起给，AI 能精准定位问题 |
| **用探测法排查 API 问题** | 让 AI 写最小测试脚本，逐步缩小问题范围 |
| **不要一次要求太多** | 先跑通核心功能（采集+打印），再加推送，再加告警，分步验证 |
| **把 AI 的错误假设显式纠正** | "你假设我有 NVIDIA GPU，但实际是 Intel，请修改" |
