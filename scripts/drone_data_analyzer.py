#!/usr/bin/env python3
"""
无人机巡田数据分析脚本

功能：
- 解析无人机采集的 NDVI（归一化植被指数）遥感数据
- 识别作物长势异常区域
- 生成田块健康评估报告与针对性管理建议

输入：field_data（JSON 数组，包含各网格单元的 NDVI 值和坐标）
输出：分析结果 JSON，含田块健康评分、各区域占比、异常区域和管理建议
"""

import json
import sys
import argparse
import random
import math


def generate_demo_data():
    """
    生成演示用的模拟无人机巡田数据。
    模拟一块约 100 公顷的农田，划分为 10x10 的网格。
    大部分区域 NDVI 正常，少量区域存在胁迫或裸地。
    """
    grid_size = 10
    base_lat = 39.9042
    base_lon = 116.4074
    field_data = []

    for row in range(grid_size):
        for col in range(grid_size):
            # 基础 NDVI 值在健康范围内波动
            base_ndvi = random.uniform(0.55, 0.85)

            # 模拟少数异常区域（约 15% 的概率）
            anomaly_roll = random.random()
            if anomaly_roll < 0.05:
                # 裸地或严重病变区域
                ndvi = random.uniform(0.05, 0.25)
            elif anomaly_roll < 0.15:
                # 胁迫区域
                ndvi = random.uniform(0.25, 0.55)
            else:
                ndvi = base_ndvi

            # 坐标计算（每格约 0.001 度，约 100 米）
            lat = base_lat + row * 0.001
            lon = base_lon + col * 0.001

            field_data.append({
                "ndvi": round(ndvi, 3),
                "coordinates": [round(lon, 4), round(lat, 4)]
            })

    return field_data


def classify_ndvi(ndvi_value):
    """
    根据 NDVI 值对作物长势进行分类。

    分类标准：
    - healthy（健康）: NDVI > 0.6，植被覆盖良好，光合作用活跃
    - stressed（胁迫）: 0.3 <= NDVI <= 0.6，可能存在水分或养分不足
    - bare/unhealthy（裸地/严重病变）: NDVI < 0.3，植被稀疏或无植被

    参数:
        ndvi_value: NDVI 指数值（0-1）

    返回:
        分类标签字符串
    """
    if ndvi_value > 0.6:
        return "healthy"
    elif ndvi_value >= 0.3:
        return "stressed"
    else:
        return "bare"


def detect_anomalies(field_data):
    """
    检测异常区域。
    异常定义：某网格单元的 NDVI 明显低于其周围邻居的平均值。

    参数:
        field_data: 田块网格数据列表

    返回:
        异常网格索引列表
    """
    anomalies = []
    threshold = 0.25  # 与邻居差异超过此值视为异常

    for i, cell in enumerate(field_data):
        ndvi = cell["ndvi"]
        lon, lat = cell["coordinates"]

        # 查找空间上的邻居（坐标距离小于 0.002 度）
        neighbors = []
        for j, other in enumerate(field_data):
            if i == j:
                continue
            dist = math.sqrt(
                (lon - other["coordinates"][0]) ** 2 +
                (lat - other["coordinates"][1]) ** 2
            )
            if dist < 0.002:
                neighbors.append(other["ndvi"])

        # 如果存在邻居且与邻居均值差异过大，标记为异常
        if neighbors:
            avg_neighbor = sum(neighbors) / len(neighbors)
            if avg_neighbor - ndvi > threshold:
                anomalies.append({
                    "index": i,
                    "ndvi": ndvi,
                    "coordinates": cell["coordinates"],
                    "neighbor_avg": round(avg_neighbor, 3),
                    "deviation": round(avg_neighbor - ndvi, 3)
                })

    return anomalies


def generate_recommendations(healthy_pct, stressed_pct, bare_pct, anomaly_count):
    """
    根据各区域占比生成针对性管理建议。

    参数:
        healthy_pct: 健康区域百分比
        stressed_pct: 胁迫区域百分比
        bare_pct: 裸地/严重病变区域百分比
        anomaly_count: 异常区域数量

    返回:
        建议列表，每条包含优先级和具体内容
    """
    recommendations = []

    # 根据胁迫区域比例给出建议
    if stressed_pct > 10:
        recommendations.append({
            "priority": "high",
            "action": "排查胁迫区域的灌溉和施肥情况",
            "detail": f"约 {stressed_pct:.1f}% 的区域处于胁迫状态，建议重点检查水分和养分供应"
        })

    if stressed_pct > 5:
        recommendations.append({
            "priority": "medium",
            "action": "对胁迫区域进行土壤采样检测",
            "detail": "采集土壤样本分析 pH 值、有机质含量和微量元素水平"
        })

    # 根据裸地/病变区域给出建议
    if bare_pct > 3:
        recommendations.append({
            "priority": "critical",
            "action": "立即检查裸地/严重病变区域",
            "detail": f"约 {bare_pct:.1f}% 的区域植被稀疏，可能存在病虫害或土壤问题"
        })

    if bare_pct > 1:
        recommendations.append({
            "priority": "high",
            "action": "对问题区域进行补种或改种评估",
            "detail": "评估是否需要重新播种或调整种植方案"
        })

    # 异常区域数量提示
    if anomaly_count > 0:
        recommendations.append({
            "priority": "medium",
            "action": f"发现 {anomaly_count} 个异常区域需要重点关注",
            "detail": "建议安排人工实地巡查确认具体原因"
        })

    # 整体健康状况良好时的建议
    if healthy_pct > 85:
        recommendations.append({
            "priority": "low",
            "action": "田块整体长势良好",
            "detail": "继续保持当前管理措施，定期巡田监测变化趋势"
        })

    return recommendations


def calculate_health_score(healthy_pct, stressed_pct, bare_pct):
    """
    计算田块综合健康评分（0-100）。

    评分公式：健康区域权重 1.0，胁迫区域权重 0.5，裸地权重 0.0

    参数:
        healthy_pct: 健康区域百分比
        stressed_pct: 胁迫区域百分比
        bare_pct: 裸地百分比

    返回:
        0-100 的健康评分
    """
    score = healthy_pct * 1.0 + stressed_pct * 0.5 + bare_pct * 0.0
    return round(score, 1)


def analyze_field(field_data):
    """
    主分析函数：对田块数据进行综合分析。

    参数:
        field_data: 田块网格数据列表，每个元素包含 ndvi 和 coordinates

    返回:
        分析结果字典
    """
    total_cells = len(field_data)
    if total_cells == 0:
        return {"error": "输入数据为空，无法进行分析"}

    # 统计各分类的网格数量
    counts = {"healthy": 0, "stressed": 0, "bare": 0}
    ndvi_values = []

    for cell in field_data:
        ndvi = cell["ndvi"]
        category = classify_ndvi(ndvi)
        counts[category] += 1
        ndvi_values.append(ndvi)

    # 计算各分类占比
    healthy_pct = round(counts["healthy"] / total_cells * 100, 1)
    stressed_pct = round(counts["stressed"] / total_cells * 100, 1)
    bare_pct = round(counts["bare"] / total_cells * 100, 1)

    # 计算综合健康评分
    health_score = calculate_health_score(healthy_pct, stressed_pct, bare_pct)

    # 检测异常区域
    anomalies = detect_anomalies(field_data)

    # 生成管理建议
    recommendations = generate_recommendations(
        healthy_pct, stressed_pct, bare_pct, len(anomalies)
    )

    # 计算 NDVI 统计指标
    avg_ndvi = round(sum(ndvi_values) / len(ndvi_values), 3)
    min_ndvi = round(min(ndvi_values), 3)
    max_ndvi = round(max(ndvi_values), 3)

    # 构建结果
    result = {
        "field_health_score": health_score,
        "total_grid_cells": total_cells,
        "ndvi_statistics": {
            "average": avg_ndvi,
            "min": min_ndvi,
            "max": max_ndvi
        },
        "healthy_pct": healthy_pct,
        "stressed_pct": stressed_pct,
        "bare_pct": bare_pct,
        "problem_areas": {
            "stressed_count": counts["stressed"],
            "bare_count": counts["bare"]
        },
        "anomaly_zones": anomalies[:10],  # 最多展示 10 个异常区域
        "anomaly_count": len(anomalies),
        "recommendations": recommendations
    }

    return result


def main():
    """
    脚本入口函数。
    支持从 stdin 读取 JSON 数据，或使用 --demo 参数生成演示数据。
    """
    parser = argparse.ArgumentParser(description="无人机巡田 NDVI 数据分析工具")
    parser.add_argument("--demo", action="store_true", help="使用模拟演示数据运行分析")
    parser.add_argument("--input", type=str, help="输入 JSON 文件路径")
    args = parser.parse_args()

    # 数据获取
    if args.demo:
        field_data = generate_demo_data()
        print("# [演示模式] 已生成模拟巡田数据", file=sys.stderr)
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            field_data = json.load(f)
    else:
        # 从标准输入读取
        raw = sys.stdin.read().strip()
        if not raw:
            print("错误：未提供输入数据。请通过 --input 指定文件，或使用 --demo 运行演示。", file=sys.stderr)
            sys.exit(1)
        field_data = json.loads(raw)

    # 执行分析
    result = analyze_field(field_data)

    # 输出 JSON 结果
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
