#!/usr/bin/env python3
"""
智能温室环境控制脚本

功能：
- 读取温室传感器数据（温度、湿度、光照、CO2、土壤湿度）
- 根据当前作物的最优生长参数进行对比分析
- 自动生成环境调控动作指令和自动化排程
- 提供节能建议

支持作物：番茄、黄瓜、辣椒、草莓、生菜
"""

import json
import sys
import argparse


# ============================================================
# 各作物最优生长参数定义
# ============================================================
OPTIMAL_RANGES = {
    "tomato": {  # 番茄
        "temperature_c": {"min": 22, "max": 28, "optimal": 25},
        "humidity_pct": {"min": 50, "max": 70, "optimal": 60},
        "light_lux": {"min": 20000, "max": 50000, "optimal": 35000},
        "co2_ppm": {"min": 400, "max": 800, "optimal": 600},
        "soil_moisture_pct": {"min": 60, "max": 80, "optimal": 70}
    },
    "cucumber": {  # 黄瓜
        "temperature_c": {"min": 24, "max": 30, "optimal": 27},
        "humidity_pct": {"min": 60, "max": 80, "optimal": 70},
        "light_lux": {"min": 15000, "max": 40000, "optimal": 28000},
        "co2_ppm": {"min": 400, "max": 900, "optimal": 650},
        "soil_moisture_pct": {"min": 65, "max": 85, "optimal": 75}
    },
    "pepper": {  # 辣椒
        "temperature_c": {"min": 20, "max": 30, "optimal": 25},
        "humidity_pct": {"min": 50, "max": 70, "optimal": 60},
        "light_lux": {"min": 20000, "max": 45000, "optimal": 32000},
        "co2_ppm": {"min": 350, "max": 700, "optimal": 500},
        "soil_moisture_pct": {"min": 55, "max": 75, "optimal": 65}
    },
    "strawberry": {  # 草莓
        "temperature_c": {"min": 15, "max": 25, "optimal": 20},
        "humidity_pct": {"min": 60, "max": 80, "optimal": 70},
        "light_lux": {"min": 15000, "max": 35000, "optimal": 25000},
        "co2_ppm": {"min": 350, "max": 700, "optimal": 500},
        "soil_moisture_pct": {"min": 60, "max": 80, "optimal": 70}
    },
    "lettuce": {  # 生菜
        "temperature_c": {"min": 15, "max": 22, "optimal": 18},
        "humidity_pct": {"min": 50, "max": 70, "optimal": 60},
        "light_lux": {"min": 10000, "max": 30000, "optimal": 20000},
        "co2_ppm": {"min": 350, "max": 600, "optimal": 450},
        "soil_moisture_pct": {"min": 55, "max": 75, "optimal": 65}
    }
}


def generate_demo_readings():
    """
    生成演示用的温室传感器数据。
    模拟一个温度偏高、湿度偏低的番茄温室场景。
    """
    return {
        "temperature_c": 32.5,       # 偏高，需要降温
        "humidity_pct": 42,           # 偏低，需要加湿
        "light_lux": 55000,           # 偏高，需要遮阳
        "co2_ppm": 380,              # 略低于最优
        "soil_moisture_pct": 58,      # 偏低，需要灌溉
        "crop": "tomato"             # 种植作物
    }


def check_parameter(param_name, current_value, optimal_range):
    """
    检查单个参数是否在最优范围内。

    参数:
        param_name: 参数名称
        current_value: 当前读数
        optimal_range: 最优范围字典，含 min, max, optimal

    返回:
        状态字典，含 status（good/warning/critical）和 deviation
    """
    min_val = optimal_range["min"]
    max_val = optimal_range["max"]
    optimal = optimal_range["optimal"]

    # 计算偏差比例
    range_width = max_val - min_val
    if range_width == 0:
        range_width = 1  # 避免除零

    if min_val <= current_value <= max_val:
        # 在范围内，检查偏离最优值的程度
        deviation = abs(current_value - optimal) / range_width
        if deviation < 0.3:
            return {"status": "good", "deviation": round(deviation, 2)}
        else:
            return {"status": "warning", "deviation": round(deviation, 2)}
    else:
        # 超出范围
        if current_value < min_val:
            deviation = (min_val - current_value) / range_width
        else:
            deviation = (current_value - max_val) / range_width
        return {"status": "critical", "deviation": round(deviation, 2)}


def generate_actions(param_name, current_value, optimal_range):
    """
    根据参数偏差生成调控动作。

    参数:
        param_name: 参数名称
        current_value: 当前读数
        optimal_range: 最优范围字典

    返回:
        动作列表
    """
    actions = []
    min_val = optimal_range["min"]
    max_val = optimal_range["max"]
    optimal = optimal_range["optimal"]

    if param_name == "temperature_c":
        if current_value > max_val:
            diff = current_value - optimal
            if diff > 8:
                actions.append({"action": "open_vent", "level": "full", "reason": f"温度过高（{current_value}°C），需全开通风"})
                actions.append({"action": "decrease_heat", "level": "off", "reason": "关闭加热系统"})
            else:
                actions.append({"action": "open_vent", "level": "half", "reason": f"温度偏高（{current_value}°C），半开通风"})
        elif current_value < min_val:
            diff = optimal - current_value
            if diff > 5:
                actions.append({"action": "close_vent", "level": "full", "reason": f"温度过低（{current_value}°C），关闭通风"})
                actions.append({"action": "increase_heat", "level": "high", "reason": "启动加热系统"})
            else:
                actions.append({"action": "close_vent", "level": "half", "reason": f"温度偏低（{current_value}°C），半闭通风"})
                actions.append({"action": "increase_heat", "level": "low", "reason": "低功率加热"})

    elif param_name == "humidity_pct":
        if current_value < min_val:
            actions.append({"action": "mist", "level": "medium", "reason": f"湿度偏低（{current_value}%），启动喷雾加湿"})
        elif current_value > max_val:
            actions.append({"action": "open_vent", "level": "half", "reason": f"湿度过高（{current_value}%），通风排湿"})

    elif param_name == "light_lux":
        if current_value > max_val:
            actions.append({"action": "shade", "level": "partial", "reason": f"光照过强（{current_value}lux），启用遮阳帘"})
        elif current_value < min_val:
            actions.append({"action": "add_light", "level": "supplement", "reason": f"光照不足（{current_value}lux），开启补光灯"})

    elif param_name == "soil_moisture_pct":
        if current_value < min_val:
            actions.append({"action": "irrigate", "level": "medium", "reason": f"土壤湿度偏低（{current_value}%），启动灌溉"})
        elif current_value > max_val:
            actions.append({"action": "irrigate", "level": "stop", "reason": f"土壤湿度过高（{current_value}%），暂停灌溉"})

    return actions


def generate_automation_schedule(status, adjustments):
    """
    根据当前状态生成自动化排程建议。

    参数:
        status: 整体状态（good/warning/critical）
        adjustments: 调整动作列表

    返回:
        排程建议列表
    """
    schedule = []

    if status == "critical":
        schedule.append({
            "time": "立即执行",
            "action": "启动紧急调控流程",
            "priority": "urgent"
        })
        schedule.append({
            "time": "15 分钟后",
            "action": "重新检测各项参数",
            "priority": "high"
        })
        schedule.append({
            "time": "1 小时后",
            "action": "评估调控效果，决定是否需要进一步调整",
            "priority": "medium"
        })
    elif status == "warning":
        schedule.append({
            "time": "10 分钟内",
            "action": "执行参数微调",
            "priority": "medium"
        })
        schedule.append({
            "time": "30 分钟后",
            "action": "复查参数是否回归正常范围",
            "priority": "low"
        })
    else:
        schedule.append({
            "time": "常规巡检",
            "action": "每 2 小时自动检测一次",
            "priority": "routine"
        })

    return schedule


def generate_energy_tips(adjustments):
    """
    根据调控动作生成节能建议。

    参数:
        adjustments: 调整动作列表

    返回:
        节能建议列表
    """
    tips = []
    actions_set = {a["action"] for a in adjustments}

    if "open_vent" in actions_set and "increase_heat" in actions_set:
        tips.append("通风和加热同时进行会浪费能源，建议优先使用自然通风，必要时再辅助加热")

    if "add_light" in actions_set:
        tips.append("补光灯建议使用 LED 光源，相比传统灯具可节能 60% 以上")

    if "irrigate" in actions_set:
        tips.append("建议使用滴灌系统替代喷灌，可节水 30%-50%，同时降低温室内湿度")

    if "mist" in actions_set:
        tips.append("喷雾加湿时建议结合通风使用，避免局部湿度过高引发病害")

    if "shade" in actions_set:
        tips.append("遮阳帘建议使用可调节型，根据日照角度动态调整，平衡光照与温度")

    # 通用节能建议
    tips.append("建议利用峰谷电价差异，在电价低谷时段执行高能耗操作（如加热、补光）")

    return tips


def control_greenhouse(readings):
    """
    温室控制主函数：分析传感器数据并生成调控方案。

    参数:
        readings: 传感器读数字典，含 temperature_c, humidity_pct, light_lux,
                  co2_ppm, soil_moisture_pct, crop

    返回:
        调控方案字典
    """
    # 确定作物类型
    crop = readings.get("crop", "tomato")
    if crop not in OPTIMAL_RANGES:
        return {"error": f"不支持的作物类型：{crop}。支持：{', '.join(OPTIMAL_RANGES.keys())}"}

    optimal = OPTIMAL_RANGES[crop]

    # 逐项检查各参数
    param_checks = {}
    all_adjustments = []
    worst_status = "good"
    status_priority = {"good": 0, "warning": 1, "critical": 2}

    check_params = ["temperature_c", "humidity_pct", "light_lux", "co2_ppm", "soil_moisture_pct"]

    for param in check_params:
        current = readings.get(param)
        if current is None:
            continue

        # 检查状态
        check_result = check_parameter(param, current, optimal[param])
        param_checks[param] = {
            "current": current,
            "optimal_range": f"{optimal[param]['min']} - {optimal[param]['max']}",
            "status": check_result["status"],
            "deviation": check_result["deviation"]
        }

        # 更新最差状态
        if status_priority[check_result["status"]] > status_priority[worst_status]:
            worst_status = check_result["status"]

        # 生成调控动作
        actions = generate_actions(param, current, optimal[param])
        all_adjustments.extend(actions)

    # 确定整体状态
    overall_status = worst_status
    if not all_adjustments:
        overall_status = "good"

    # 生成自动化排程
    automation_schedule = generate_automation_schedule(overall_status, all_adjustments)

    # 生成节能建议
    energy_tips = generate_energy_tips(all_adjustments)

    # 构建结果
    result = {
        "crop": crop,
        "status": overall_status,
        "parameter_analysis": param_checks,
        "adjustments": all_adjustments,
        "adjustment_count": len(all_adjustments),
        "automation_schedule": automation_schedule,
        "energy_tips": energy_tips
    }

    return result


def main():
    """
    脚本入口函数。
    支持从 stdin 读取 JSON 数据，或使用 --demo 参数进行演示。
    """
    parser = argparse.ArgumentParser(description="智能温室环境控制工具")
    parser.add_argument("--demo", action="store_true", help="使用模拟演示数据运行分析")
    parser.add_argument("--input", type=str, help="输入 JSON 文件路径")
    parser.add_argument("--crop", type=str, default="tomato",
                        help="指定作物类型（tomato/cucumber/pepper/strawberry/lettuce）")
    args = parser.parse_args()

    # 数据获取
    if args.demo:
        readings = generate_demo_readings()
        print(f"# [演示模式] 已生成模拟温室数据（作物：{readings.get('crop', args.crop)}）", file=sys.stderr)
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            readings = json.load(f)
    else:
        raw = sys.stdin.read().strip()
        if not raw:
            print("错误：未提供输入数据。请通过 --input 指定文件，或使用 --demo 运行演示。", file=sys.stderr)
            sys.exit(1)
        readings = json.loads(raw)

    # 允许命令行覆盖作物类型
    if "crop" not in readings:
        readings["crop"] = args.crop

    # 执行控制分析
    result = control_greenhouse(readings)

    # 输出 JSON 结果
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
