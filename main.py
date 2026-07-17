#!/usr/bin/env python3
# ============================================================
#  GPU / 节点状态巡检小助手 - 主程序入口
#  用法：
#    python main.py              # 执行一次巡检并推送
#    python main.py --local      # 仅本地打印，不推送
#    python main.py --loop 60    # 每隔 60 秒循环巡检并推送
# ============================================================

import sys
import time
import argparse

import config
from collector import collect_all
from notifier import check_alerts, send_to_wps, print_report


def run_once(local_only: bool = False):
    """执行一次完整的巡检流程"""
    print("\n[巡检开始] ...")

    # 1. 采集数据
    report = collect_all(config.PING_TARGETS)

    # 2. 检查告警
    alerts = check_alerts(report, config)

    # 3. 本地打印
    print_report(report, alerts, config.NODE_NAME)

    # 4. 推送到 WPS 协作群
    if local_only:
        print("[!] --local 模式：跳过 Webhook 推送。")
    else:
        if config.ONLY_ALERT and not alerts:
            print("[*] 当前无告警，ONLY_ALERT=True，跳过推送。")
        else:
            send_to_wps(config.WPS_WEBHOOK_URL, report, alerts, config.NODE_NAME)

    print("[巡检完成]\n")
    return alerts


def main():
    parser = argparse.ArgumentParser(
        description="轻量级 GPU/节点状态巡检小助手",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python main.py                  # 执行一次巡检并推送到 WPS 协作群
  python main.py --local          # 仅本地打印，不推送
  python main.py --loop 60        # 每 60 秒循环巡检一次
  python main.py --loop 300 --local  # 每 5 分钟本地打印一次
        """
    )
    parser.add_argument(
        "--local", action="store_true",
        help="仅本地打印报告，不推送到 Webhook"
    )
    parser.add_argument(
        "--loop", type=int, default=0, metavar="SECONDS",
        help="循环模式：每隔 N 秒执行一次巡检（0 = 只执行一次）"
    )
    args = parser.parse_args()

    print("=" * 60)
    print("  🖥️  轻量级 GPU/节点状态巡检小助手")
    print(f"  节点：{config.NODE_NAME}")
    if args.loop > 0:
        print(f"  模式：循环巡检，间隔 {args.loop} 秒")
    else:
        print("  模式：单次巡检")
    if args.local:
        print("  推送：已禁用（--local 模式）")
    else:
        url_preview = config.WPS_WEBHOOK_URL[:40] + "..." if len(config.WPS_WEBHOOK_URL) > 40 else config.WPS_WEBHOOK_URL
        print(f"  推送：WPS 协作 Webhook ({url_preview})")
    print("=" * 60)

    if args.loop > 0:
        print(f"[*] 循环模式启动，按 Ctrl+C 停止...")
        try:
            while True:
                run_once(local_only=args.local)
                print(f"[*] 等待 {args.loop} 秒后进行下一次巡检...")
                time.sleep(args.loop)
        except KeyboardInterrupt:
            print("\n[*] 用户中断，巡检结束。")
            sys.exit(0)
    else:
        run_once(local_only=args.local)


if __name__ == "__main__":
    main()
