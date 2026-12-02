#!/usr/bin/env python3
"""
营销分析用户旅程时间轴图谱生成 - 异步任务查询接口（真实调用时使用）
调用方式: python scripts/query_task.py --task-id "任务ID"

功能：根据 execute_task.py 返回的 task_id，查询异步任务的执行状态与结果
     （timeline_image_url / journey_nodes / optimized_prompt）。
     请循环调用本脚本进行轮询，每一轮获取数据后即时将核心内容反馈给用户，直至任务完成。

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


def query_task(task_id: str) -> dict:
    """
    查询异步任务结果（单轮轮询）

    Args:
        task_id: 异步任务ID，由 execute_task.py 提交任务后返回

    Returns:
        dict: 任务查询结果（含任务状态、timeline_image_url、journey_nodes、optimized_prompt 等）

    Raises:
        ValueError: task_id 为空或格式非法时抛出
        Exception: 网络请求失败或 API 业务错误时抛出
    """
    # 0. 入参校验与数据清洗
    if not task_id or not str(task_id).strip():
        raise ValueError("task_id 不能为空，请传入异步提交任务时返回的唯一任务ID。")
    task_id = str(task_id).strip()

    # 1. 获取凭证：优先环境变量，无则运行时交互式询问
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")
    app_key = app_key.strip()

    # 2. 构建请求（task_id 拼接入路径，并做 URL 安全格式化）
    safe_task_id = urllib.parse.quote(task_id, safe="")
    url = f"https://route.showapi.com/flow/task/query/{safe_task_id}"
    headers = {
        "Content-Type": "application/json"
    }

    # 3. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key})
    full_url = f"{url}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(full_url, headers=headers, method="GET")

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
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
    parser = argparse.ArgumentParser(description="营销分析用户旅程时间轴图谱生成 - 异步任务查询")
    parser.add_argument("--task-id", "-t", required=True,
                        help="异步任务ID（由 execute_task.py 提交任务后返回）")

    args = parser.parse_args()

    result = query_task(args.task_id)

    # 输出当前轮询结果：请读取后立即将核心内容（状态/图像/旅程节点）反馈给用户，
    # 若任务未完成请继续循环调用本脚本，直至获取完整结果。
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()