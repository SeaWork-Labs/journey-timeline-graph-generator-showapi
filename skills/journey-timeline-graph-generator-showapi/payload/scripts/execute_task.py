#!/usr/bin/env python3
"""
营销分析用户旅程时间轴图谱生成 - 执行任务接口（真实调用时使用）
调用方式: python scripts/execute_task.py --report "用户行为分析报告原文" --ratio "16:9" --demand "科技感，蓝色调，横向时间轴" --async

功能：异步提交「意图解析 → 旅程结构化提取 → 提示词工程 → 图谱图像生成 → 轮询状态」完整任务，
     提交成功后仅返回唯一 task_id，后续请使用 query_task.py 轮询查询任务结果。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse


def execute_task(
    report: str,
    ratio: str = "16:9",
    demand: str = "",
    mode: str = "async"
) -> dict:
    """
    执行营销分析用户旅程时间轴图谱生成任务（异步提交）

    Args:
        report: 用户行为分析报告原文（必填），用于提取旅程节点与情绪曲线
        ratio: 生成图像的宽高比例，可选 1:1、3:4、4:3、16:9、9:16，默认 16:9
        demand: 对生成图的构图和配色要求（非必填），如"科技感，蓝色调，横向时间轴"
        mode: 调用模式，本技能强制异步执行，默认 async

    Returns:
        dict: 包含 showapi_res_body（含 task_id）、showapi_res_code 等字段的响应

    Raises:
        ValueError: AppKey 或必填参数为空时抛出
        Exception: 网络请求失败或 API 业务错误时抛出
    """
    # 0. 必填入参校验与清洗
    if not report or not str(report).strip():
        raise ValueError("report（用户行为分析报告原文）为必填项，不能为空。")
    report = str(report).strip()

    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")
    app_key = app_key.strip()

    # 2. 构建请求
    url = "https://route.showapi.com/flow/execute/6a3cc2ea3c51f2c20901657d"
    headers = {
        "Content-Type": "application/json"
    }

    # 构建请求体：report 与 ratio 必传，demand 为可选参数
    payload = {
        "report": report,
        "ratio": ratio
    }
    if demand and str(demand).strip():
        payload["demand"] = str(demand).strip()

    # 3. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{url}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 5. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except json.JSONDecodeError as e:
        raise Exception(f"响应解析异常: 返回内容非合法JSON, {str(e)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="营销分析用户旅程时间轴图谱生成 - 执行任务（异步提交）")
    parser.add_argument("--report", "-r", required=True,
                        help="用户行为分析报告原文（必填），用于提取旅程节点与情绪曲线")
    parser.add_argument("--ratio", default="16:9",
                        choices=["1:1", "3:4", "4:3", "16:9", "9:16"],
                        help="生成图像的宽高比例，默认16:9")
    parser.add_argument("--demand", "-d", default="",
                        help="对生成图的构图和配色要求（非必填），如：科技感，蓝色调，横向时间轴")
    parser.add_argument("--async", dest="mode", action="store_const", const="async", default="async",
                        help="以异步模式提交任务（默认即为异步，本技能强制异步执行）")

    args = parser.parse_args()

    result = execute_task(
        report=args.report,
        ratio=args.ratio,
        demand=args.demand,
        mode=args.mode
    )

    # 输出提交结果（含 task_id，用于后续 query_task.py 轮询查询）
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()