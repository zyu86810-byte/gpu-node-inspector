# gpu-node-inspector

> 轻量级 GPU / 节点状态巡检小助手 · Windows · 企业协作群 Webhook 推送

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows)](https://www.microsoft.com/windows)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## 📖 项目简介

`gpu-node-inspector` 是一个用 Python 编写的轻量级节点状态巡检工具。它无需数据库、无需 Docker，只需一条命令即可：

- 自动采集本机 **CPU、内存、磁盘、GPU、网络** 关键指标
- 对超阈值指标自动触发 **告警标记**
- 通过 **企业协作群机器人 Webhook** 将格式化报告推送到工作群，实现运维闭环

本项目采用 AI 辅助开发，完整记录了需求拆解、Prompt 设计、错误排查的全过程，可作为 **AI 驱动开发实践** 的参考案例。

---

## ✨ 功能特性

| 功能 | 说明 |
|------|------|
| ⚡ CPU 监控 | 实时使用率、逻辑核心数、当前频率 |
| 💾 内存监控 | 使用率、已用/总计/可用容量 |
| 🗄️ 磁盘监控 | 所有分区使用率和容量 |
| 🎮 GPU 监控 | NVIDIA：温度/利用率/显存/功耗；Intel/AMD：型号/显存/驱动版本 |
| 🌐 网络检测 | 多目标 Ping 连通性 + 延迟（ms） |
| 🚨 智能告警 | 超阈值自动标红，汇总告警详情 |
| 📨 Webhook 推送 | Markdown 格式消息推送到企业协作群 |
| 🔄 循环巡检 | 支持定时循环模式（`--loop N` 秒） |

---

## 🖥️ 运行环境

- **操作系统**：Windows 10 / 11
- **Python**：3.8 及以上
- **GPU 支持**：
  - NVIDIA GPU：需安装 NVIDIA 驱动（`nvidia-smi` 可用）
  - Intel / AMD GPU：无需额外安装，自动通过 WMI 采集

---

## 📦 安装依赖

```bash
pip install psutil requests
```

> 仅需两个第三方库，其余均为 Python 标准库。

---

## ⚙️ 配置

编辑 `config.py`，填入你的企业协作群机器人 Webhook 地址：

```python
# 协作群机器人 Webhook URL
WEBHOOK_URL = "https://your-webhook-endpoint/send?key=YOUR_KEY_HERE"

# 节点名称（显示在推送消息中）
NODE_NAME = "我的工作站"

# 告警阈值
ALERT_CPU_PERCENT  = 90   # CPU 使用率 (%)
ALERT_MEM_PERCENT  = 90   # 内存使用率 (%)
ALERT_DISK_PERCENT = 85   # 磁盘使用率 (%)
ALERT_GPU_TEMP     = 80   # GPU 温度 (°C)，仅 NVIDIA
ALERT_GPU_UTIL     = 95   # GPU 利用率 (%)，仅 NVIDIA

# Ping 检测目标
PING_TARGETS = [
    {"name": "百度",    "host": "www.baidu.com"},
    {"name": "阿里云DNS","host": "223.5.5.5"},
    {"name": "本地网关", "host": "192.168.1.1"},
]

# True = 仅有告警时推送；False = 每次都推送
ONLY_ALERT = False
```

**如何获取协作群 Webhook URL：**
1. 打开企业协作群聊
2. 进入 **群设置** → **机器人** → **添加机器人**
3. 选择 **自定义机器人**，复制生成的 Webhook URL

---

## 🚀 使用方法

```bash
# 进入项目目录
cd gpu-node-inspector

# 单次巡检 + 推送到协作群（默认模式）
python main.py

# 仅本地打印，不推送（调试/测试用）
python main.py --local

# 每 60 秒循环巡检一次并推送
python main.py --loop 60

# 每 5 分钟循环，仅本地打印
python main.py --loop 300 --local
```

---

## 📁 项目结构

```
gpu-node-inspector/
├── main.py              # 主程序入口（命令行参数 + 流程编排）
├── collector.py         # 数据采集模块（CPU/内存/磁盘/GPU/网络）
├── notifier.py          # 推送模块（消息构建 + Webhook 发送 + 告警检测）
├── config.py            # 配置文件（Webhook URL、阈值、Ping 目标）
├── README.md            # 项目说明文档
└── AI交互复盘总结.md     # AI 驱动开发过程复盘
```

---

## 📨 推送消息示例

```
🖥️ 节点巡检报告 | 本地工作站
主机名：DESKTOP-XXX    时间：2026-07-17 16:39:01
系统：Windows 10       状态：🔴 有告警

✅ CPU
- 使用率：17.1%  核心数：8  频率：1201.0 MHz

✅ 内存
- 使用率：62.9%  已用：9.85 GB / 总计：15.67 GB  可用：5.82 GB

💾 磁盘
- ✅ C:\ 使用率：56.5%  已用：112.92 GB / 总计：200.0 GB
- ✅ D:\ 使用率：25.2%  已用：69.72 GB / 总计：276.63 GB

🎮 GPU
- ✅ Intel(R) Iris(R) Xe Graphics  显存：2.0 GB  驱动：32.0.101.7026

🌐 网络连通性
- ✅ 百度 (www.baidu.com)  延迟：59 ms
- ✅ 阿里云DNS (223.5.5.5)  延迟：9 ms
- ❌ 本地网关 (192.168.1.1)  延迟：N/A

🚨 告警详情
- ⚠️ 网络不可达：本地网关 (192.168.1.1)
```

---

## 🔧 常见问题

**Q：推送失败，提示 HTTP 400 错误**
> 检查 `config.py` 中的 Webhook URL 是否正确，确认机器人已在群中激活。

**Q：GPU 信息只显示型号和显存，没有温度和利用率**
> 当前机器使用 Intel/AMD GPU，温度和利用率需要 NVIDIA GPU + nvidia-smi 支持，属于正常现象。

**Q：如何设置开机自动巡检？**
> 使用 Windows 任务计划程序：
> - 触发器：系统启动时
> - 操作：`python C:\path\to\gpu-node-inspector\main.py --loop 300`

**Q：如何只在有告警时才推送？**
> 在 `config.py` 中设置 `ONLY_ALERT = True`

---

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────┐
│                  main.py                    │
│         （流程编排 + 命令行参数）              │
└──────────┬──────────────────┬───────────────┘
           │                  │
    ┌──────▼──────┐    ┌──────▼──────┐
    │ collector.py│    │ notifier.py │
    │  数据采集   │    │  推送 + 告警 │
    └──────┬──────┘    └──────┬──────┘
           │                  │
    ┌──────▼──────────────────▼──────┐
    │           config.py            │
    │    （Webhook URL + 阈值配置）   │
    └────────────────────────────────┘
           │                  │
    ┌──────▼──────┐    ┌──────▼──────────┐
    │  psutil     │    │  企业协作群      │
    │  nvidia-smi │    │  Webhook 推送   │
    │  WMI / ping │    └─────────────────┘
    └─────────────┘
```

---

## 🔧 技术选型说明

| 组件 | 用途 | 选择理由 |
|------|------|---------|
| `psutil` | 采集 CPU/内存/磁盘 | 跨平台、无需管理员权限、API 简洁 |
| `subprocess` + `nvidia-smi` | 采集 NVIDIA GPU 数据 | 官方工具，数据权威，温度/利用率/功耗一次获取 |
| `subprocess` + `WMI` | 采集 Intel/AMD GPU 数据 | Windows 内置接口，无需额外安装 |
| `subprocess` + `ping` | 网络连通性检测 | 系统内置命令，零依赖，支持延迟采集 |
| `requests` | HTTP 推送 Webhook | 接口简洁，异常类型清晰，错误提示友好 |
| `argparse` | 命令行参数解析 | Python 标准库，无需额外安装 |

---

## 📝 AI 驱动开发说明

本项目采用 AI 辅助开发，详细的交互过程、踩坑记录和 Prompt 优化经验见 [`AI交互复盘总结.md`](./AI交互复盘总结.md)。

核心经验：
- **Prompt 要有约束**：明确平台、系统、技术栈，避免 AI 给"万能方案"
- **报错完整喂给 AI**：把错误信息 + 环境说明一起给，AI 能精准定位
- **用探测法排查 API**：让 AI 写最小测试脚本，逐步缩小问题范围

---

## 📄 License

[MIT](LICENSE) © 2026 KC
