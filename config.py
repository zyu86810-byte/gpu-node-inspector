# ============================================================
#  GPU / 节点状态巡检小助手 - 配置文件
#  请在此处填写你的协作群机器人 Webhook 地址
# ============================================================

# 协作群机器人 Webhook URL
# 获取方式：在协作群 → 群设置 → 机器人 → 添加机器人 → 复制 Webhook 地址
WEBHOOK_URL = "https://your-webhook-endpoint/send?key=YOUR_KEY_HERE"

# 巡检节点名称（自定义，用于消息标识）
NODE_NAME = "本地工作站"

# 告警阈值配置
ALERT_CPU_PERCENT = 90       # CPU 使用率告警阈值（%）
ALERT_MEM_PERCENT = 90       # 内存使用率告警阈值（%）
ALERT_DISK_PERCENT = 85      # 磁盘使用率告警阈值（%）
ALERT_GPU_TEMP = 80          # GPU 温度告警阈值（°C，仅 NVIDIA GPU 有效）
ALERT_GPU_UTIL = 95          # GPU 使用率告警阈值（%，仅 NVIDIA GPU 有效）

# 网络连通性检测目标（ping 测试）
PING_TARGETS = [
    {"name": "百度", "host": "www.baidu.com"},
    {"name": "阿里云DNS", "host": "223.5.5.5"},
    {"name": "本地网关", "host": "192.168.1.1"},
]

# 是否只在有告警时才推送（False = 每次都推送，True = 仅告警时推送）
ONLY_ALERT = False
