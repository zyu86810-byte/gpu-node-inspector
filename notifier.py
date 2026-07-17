# ============================================================
#  GPU / 节点状态巡检小助手 - Webhook 推送模块
#  支持：WPS 协作（金山文档）群机器人 Webhook
# ============================================================

import requests
import json


def _build_wps_message(report: dict, alerts: list, node_name: str) -> dict:
    """
    构建 WPS 协作群机器人消息体（Markdown 格式）
    WPS 协作机器人支持 text / markdown 两种消息类型
    """
    sys_info = report["system"]
    cpu = report["cpu"]
    mem = report["memory"]
    disks = report["disks"]
    gpus = report["gpus"]
    network = report["network"]

    # 状态图标
    status_icon = "🔴 **有告警**" if alerts else "🟢 **正常**"

    lines = []
    lines.append(f"## 🖥️ 节点巡检报告 | {node_name}")
    lines.append(f"**主机名：** {sys_info['hostname']}　　**时间：** {sys_info['timestamp']}")
    lines.append(f"**系统：** {sys_info['os']}　　**状态：** {status_icon}")
    lines.append("")

    # CPU
    cpu_icon = "⚠️" if cpu["usage_percent"] >= 90 else "✅"
    lines.append(f"### {cpu_icon} CPU")
    lines.append(
        f"- 使用率：**{cpu['usage_percent']}%**　核心数：{cpu['core_count']}"
        + (f"　频率：{cpu['freq_mhz']} MHz" if cpu['freq_mhz'] else "")
    )
    lines.append("")

    # 内存
    mem_icon = "⚠️" if mem["usage_percent"] >= 90 else "✅"
    lines.append(f"### {mem_icon} 内存")
    lines.append(
        f"- 使用率：**{mem['usage_percent']}%**　"
        f"已用：{mem['used_gb']} GB / 总计：{mem['total_gb']} GB　"
        f"可用：{mem['available_gb']} GB"
    )
    lines.append("")

    # 磁盘
    lines.append("### 💾 磁盘")
    for disk in disks:
        disk_icon = "⚠️" if disk["usage_percent"] >= 85 else "✅"
        lines.append(
            f"- {disk_icon} `{disk['device']}` ({disk['mountpoint']})　"
            f"使用率：**{disk['usage_percent']}%**　"
            f"已用：{disk['used_gb']} GB / 总计：{disk['total_gb']} GB"
        )
    lines.append("")

    # GPU
    lines.append("### 🎮 GPU")
    if gpus:
        for gpu in gpus:
            if gpu.get("source") == "error":
                lines.append(f"- ❌ 采集失败：{gpu.get('error', '未知错误')}")
                continue
            gpu_name = gpu.get("name", "Unknown")
            source = gpu.get("source", "")
            mem_total = gpu.get("mem_total_mb")
            mem_total_str = f"{round(mem_total/1024, 1)} GB" if mem_total else "N/A"

            if source == "nvidia-smi":
                temp = gpu.get("temperature_c")
                util = gpu.get("gpu_util_percent")
                mem_used = gpu.get("mem_used_mb")
                power = gpu.get("power_draw_w")
                temp_icon = "⚠️" if (temp and temp >= 80) else "✅"
                util_icon = "⚠️" if (util and util >= 95) else "✅"
                lines.append(
                    f"- {temp_icon}{util_icon} **{gpu_name}** (NVIDIA)　"
                    f"温度：{temp}°C　GPU利用率：{util}%　"
                    f"显存：{round(mem_used/1024,1) if mem_used else 'N/A'} GB / {mem_total_str}　"
                    f"功耗：{power} W"
                )
            else:
                driver = gpu.get("driver_version", "N/A")
                lines.append(
                    f"- ✅ **{gpu_name}**　"
                    f"显存：{mem_total_str}　驱动：{driver}　"
                    f"*(温度/利用率需 NVIDIA GPU 支持)*"
                )
    else:
        lines.append("- 未检测到 GPU")
    lines.append("")

    # 网络
    lines.append("### 🌐 网络连通性")
    for net in network:
        net_icon = "✅" if net["reachable"] else "❌"
        latency = f"{net['avg_ms']} ms" if net.get("avg_ms") is not None else "N/A"
        lines.append(
            f"- {net_icon} **{net.get('name', net['host'])}** (`{net['host']}`)　"
            f"延迟：{latency}"
        )
    lines.append("")

    # 告警汇总
    if alerts:
        lines.append("### 🚨 告警详情")
        for alert in alerts:
            lines.append(f"- ⚠️ {alert}")
        lines.append("")

    content = "\n".join(lines)

    return {
        "msgtype": "markdown",
        "markdown": {
            "text": content
        }
    }


def check_alerts(report: dict, config) -> list:
    """
    根据阈值配置检查是否有告警项，返回告警信息列表
    """
    alerts = []
    cpu = report["cpu"]
    mem = report["memory"]
    disks = report["disks"]
    gpus = report["gpus"]
    network = report["network"]

    if cpu["usage_percent"] >= config.ALERT_CPU_PERCENT:
        alerts.append(f"CPU 使用率过高：{cpu['usage_percent']}% (阈值 {config.ALERT_CPU_PERCENT}%)")

    if mem["usage_percent"] >= config.ALERT_MEM_PERCENT:
        alerts.append(f"内存使用率过高：{mem['usage_percent']}% (阈值 {config.ALERT_MEM_PERCENT}%)")

    for disk in disks:
        if disk["usage_percent"] >= config.ALERT_DISK_PERCENT:
            alerts.append(
                f"磁盘 {disk['device']} 使用率过高：{disk['usage_percent']}% "
                f"(阈值 {config.ALERT_DISK_PERCENT}%)"
            )

    for gpu in gpus:
        if gpu.get("source") == "nvidia-smi":
            temp = gpu.get("temperature_c")
            util = gpu.get("gpu_util_percent")
            if temp and temp >= config.ALERT_GPU_TEMP:
                alerts.append(
                    f"GPU [{gpu['name']}] 温度过高：{temp}°C (阈值 {config.ALERT_GPU_TEMP}°C)"
                )
            if util and util >= config.ALERT_GPU_UTIL:
                alerts.append(
                    f"GPU [{gpu['name']}] 利用率过高：{util}% (阈值 {config.ALERT_GPU_UTIL}%)"
                )

    for net in network:
        if not net["reachable"]:
            alerts.append(f"网络不可达：{net.get('name', net['host'])} ({net['host']})")

    return alerts


def send_to_wps(webhook_url: str, report: dict, alerts: list, node_name: str) -> bool:
    """
    发送巡检报告到 WPS 协作群机器人 Webhook
    返回 True 表示发送成功，False 表示失败
    """
    if not webhook_url or "YOUR_KEY_HERE" in webhook_url:
        print("[!] 警告：Webhook URL 未配置，跳过推送。请在 config.py 中填写真实的 Webhook 地址。")
        return False

    payload = _build_wps_message(report, alerts, node_name)

    try:
        print(f"[*] 正在推送报告到 WPS 协作群...")
        resp = requests.post(
            webhook_url,
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            timeout=15,
        )
        resp.raise_for_status()
        result = resp.json()

        # WPS 协作 Webhook 成功时返回 {"result":"ok"}
        if result.get("result") == "ok" or result.get("errcode", -1) == 0 or result.get("code", -1) == 0:
            print(f"[✓] 推送成功！响应：{result}")
            return True
        else:
            print(f"[✗] 推送失败，服务器响应：{result}")
            return False

    except requests.exceptions.ConnectionError:
        print("[✗] 推送失败：网络连接错误，请检查 Webhook URL 是否正确。")
        return False
    except requests.exceptions.Timeout:
        print("[✗] 推送失败：请求超时。")
        return False
    except requests.exceptions.HTTPError as e:
        print(f"[✗] 推送失败：HTTP 错误 {e}")
        return False
    except Exception as e:
        print(f"[✗] 推送失败：{e}")
        return False


def print_report(report: dict, alerts: list, node_name: str):
    """在终端打印格式化的巡检报告（本地预览）"""
    sys_info = report["system"]
    cpu = report["cpu"]
    mem = report["memory"]
    disks = report["disks"]
    gpus = report["gpus"]
    network = report["network"]

    print("\n" + "=" * 60)
    print(f"  🖥️  节点巡检报告 | {node_name}")
    print("=" * 60)
    print(f"  主机名  : {sys_info['hostname']}")
    print(f"  系统    : {sys_info['os']}")
    print(f"  时间    : {sys_info['timestamp']}")
    print(f"  状态    : {'🔴 有告警' if alerts else '🟢 正常'}")
    print("-" * 60)

    print(f"  [CPU]   使用率: {cpu['usage_percent']}%  核心: {cpu['core_count']}"
          + (f"  频率: {cpu['freq_mhz']} MHz" if cpu['freq_mhz'] else ""))

    print(f"  [内存]  使用率: {mem['usage_percent']}%  "
          f"已用: {mem['used_gb']}GB / 总计: {mem['total_gb']}GB")

    for disk in disks:
        print(f"  [磁盘]  {disk['device']}  使用率: {disk['usage_percent']}%  "
              f"已用: {disk['used_gb']}GB / 总计: {disk['total_gb']}GB")

    for gpu in gpus:
        if gpu.get("source") == "error":
            print(f"  [GPU]   采集失败: {gpu.get('error')}")
        elif gpu.get("source") == "nvidia-smi":
            print(f"  [GPU]   {gpu['name']}  温度: {gpu['temperature_c']}°C  "
                  f"利用率: {gpu['gpu_util_percent']}%  "
                  f"显存: {gpu['mem_used_mb']}MB/{gpu['mem_total_mb']}MB  "
                  f"功耗: {gpu['power_draw_w']}W")
        else:
            mem_total = gpu.get("mem_total_mb")
            mem_str = f"{round(mem_total/1024,1)}GB" if mem_total else "N/A"
            print(f"  [GPU]   {gpu['name']}  显存: {mem_str}  "
                  f"驱动: {gpu.get('driver_version', 'N/A')}")

    for net in network:
        status = "✓ 可达" if net["reachable"] else "✗ 不可达"
        latency = f"{net['avg_ms']}ms" if net.get("avg_ms") is not None else "N/A"
        print(f"  [网络]  {net.get('name', net['host'])} ({net['host']})  "
              f"{status}  延迟: {latency}")

    if alerts:
        print("-" * 60)
        print("  🚨 告警：")
        for alert in alerts:
            print(f"    ⚠️  {alert}")

    print("=" * 60 + "\n")
