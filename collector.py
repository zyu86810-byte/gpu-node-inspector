# ============================================================
#  GPU / 节点状态巡检小助手 - 数据采集模块
#  负责采集：CPU、内存、磁盘、GPU、网络连通性
# ============================================================

import platform
import socket
import subprocess
import psutil
import datetime


def get_system_info() -> dict:
    """采集基础系统信息"""
    return {
        "hostname": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def get_cpu_info() -> dict:
    """采集 CPU 使用率和频率"""
    cpu_percent = psutil.cpu_percent(interval=1)
    cpu_freq = psutil.cpu_freq()
    cpu_count = psutil.cpu_count(logical=True)
    return {
        "usage_percent": cpu_percent,
        "core_count": cpu_count,
        "freq_mhz": round(cpu_freq.current, 1) if cpu_freq else None,
    }


def get_memory_info() -> dict:
    """采集内存使用情况"""
    mem = psutil.virtual_memory()
    return {
        "total_gb": round(mem.total / 1024**3, 2),
        "used_gb": round(mem.used / 1024**3, 2),
        "available_gb": round(mem.available / 1024**3, 2),
        "usage_percent": mem.percent,
    }


def get_disk_info() -> list:
    """采集磁盘使用情况（所有分区）"""
    disks = []
    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)
            disks.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "total_gb": round(usage.total / 1024**3, 2),
                "used_gb": round(usage.used / 1024**3, 2),
                "free_gb": round(usage.free / 1024**3, 2),
                "usage_percent": usage.percent,
            })
        except PermissionError:
            continue
    return disks


def get_gpu_info() -> list:
    """
    采集 GPU 信息：
    1. 优先尝试 nvidia-smi（NVIDIA GPU）
    2. 回退到 WMI（Windows 通用，Intel/AMD/NVIDIA）
    """
    gpus = []

    # --- 尝试 NVIDIA nvidia-smi ---
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=index,name,temperature.gpu,utilization.gpu,"
                "utilization.memory,memory.used,memory.total,power.draw",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            for line in result.stdout.strip().splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 8:
                    gpus.append({
                        "source": "nvidia-smi",
                        "index": int(parts[0]),
                        "name": parts[1],
                        "temperature_c": float(parts[2]) if parts[2] != "[N/A]" else None,
                        "gpu_util_percent": float(parts[3]) if parts[3] != "[N/A]" else None,
                        "mem_util_percent": float(parts[4]) if parts[4] != "[N/A]" else None,
                        "mem_used_mb": float(parts[5]) if parts[5] != "[N/A]" else None,
                        "mem_total_mb": float(parts[6]) if parts[6] != "[N/A]" else None,
                        "power_draw_w": float(parts[7]) if parts[7] != "[N/A]" else None,
                    })
            if gpus:
                return gpus
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # --- 回退：使用 WMI（Windows 通用）---
    try:
        result = subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
                "Get-WmiObject Win32_VideoController | "
                "Select-Object Name, AdapterRAM, DriverVersion, VideoProcessor | "
                "ConvertTo-Json"
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode == 0 and result.stdout.strip():
            import json
            data = json.loads(result.stdout.strip())
            # 单个 GPU 时 WMI 返回 dict，多个时返回 list
            if isinstance(data, dict):
                data = [data]
            for i, gpu in enumerate(data):
                ram_bytes = gpu.get("AdapterRAM", 0) or 0
                gpus.append({
                    "source": "WMI",
                    "index": i,
                    "name": gpu.get("Name", "Unknown GPU"),
                    "temperature_c": None,       # WMI 不提供温度
                    "gpu_util_percent": None,    # WMI 不提供实时利用率
                    "mem_util_percent": None,
                    "mem_used_mb": None,
                    "mem_total_mb": round(ram_bytes / 1024**2, 1) if ram_bytes else None,
                    "power_draw_w": None,
                    "driver_version": gpu.get("DriverVersion", "N/A"),
                })
    except Exception as e:
        gpus.append({"source": "error", "error": str(e)})

    return gpus


def ping_host(host: str, count: int = 2) -> dict:
    """Ping 一个主机，返回连通性结果"""
    try:
        result = subprocess.run(
            ["ping", "-n", str(count), "-w", "1000", host],
            capture_output=True,
            text=True,
            timeout=10,
            encoding="gbk",
            errors="replace",
        )
        output = result.stdout
        reachable = result.returncode == 0

        # 解析平均延迟
        avg_ms = None
        for line in output.splitlines():
            if "平均" in line or "Average" in line:
                parts = line.split("=")
                if len(parts) >= 2:
                    val = parts[-1].strip().replace("ms", "").strip()
                    try:
                        avg_ms = int(val)
                    except ValueError:
                        pass
                break

        return {"host": host, "reachable": reachable, "avg_ms": avg_ms}
    except subprocess.TimeoutExpired:
        return {"host": host, "reachable": False, "avg_ms": None, "error": "timeout"}
    except Exception as e:
        return {"host": host, "reachable": False, "avg_ms": None, "error": str(e)}


def collect_all(ping_targets: list) -> dict:
    """
    一次性采集所有数据，返回完整巡检报告字典
    """
    print("[*] 正在采集系统信息...")
    system = get_system_info()

    print("[*] 正在采集 CPU 信息...")
    cpu = get_cpu_info()

    print("[*] 正在采集内存信息...")
    memory = get_memory_info()

    print("[*] 正在采集磁盘信息...")
    disks = get_disk_info()

    print("[*] 正在采集 GPU 信息...")
    gpus = get_gpu_info()

    print("[*] 正在检测网络连通性...")
    network = [ping_host(t["host"]) for t in ping_targets]
    # 把名称附加回去
    for i, t in enumerate(ping_targets):
        if i < len(network):
            network[i]["name"] = t["name"]

    return {
        "system": system,
        "cpu": cpu,
        "memory": memory,
        "disks": disks,
        "gpus": gpus,
        "network": network,
    }
