#!/usr/bin/env python3
"""
农产品市场行情预测脚本

功能：
- 读取农产品历史价格数据
- 使用简单移动平均（SMA）和趋势分析进行价格预测
- 计算波动率、最优销售窗口和价格区间
- 支持 20+ 种中国常见农产品的模拟数据

输入：commodity_name（商品名称）、historical_prices（历史价格数组）
输出：预测结果 JSON，含当前价格、30/90 天预测价、趋势、波动率等
"""

import json
import sys
import argparse
import random
import math
from datetime import datetime, timedelta


# ============================================================
# 支持的农产品列表及基准价格（元/公斤）
# ============================================================
COMMODITY_BASE_PRICES = {
    "大米": 4.50,
    "小麦": 3.20,
    "玉米": 2.85,
    "大豆": 5.60,
    "高粱": 2.90,
    "猪肉": 18.50,
    "牛肉": 72.00,
    "羊肉": 65.00,
    "鸡蛋": 10.80,
    "鸡肉": 14.50,
    "白菜": 1.80,
    "番茄": 4.20,
    "黄瓜": 3.80,
    "辣椒": 6.50,
    "土豆": 2.60,
    "苹果": 5.80,
    "香蕉": 4.50,
    "柑橘": 4.00,
    "葡萄": 8.50,
    "西瓜": 1.50,
    "花生": 8.20,
    "棉花": 7.80,
    "甘蔗": 0.80,
    "茶叶": 45.00,
}


def generate_demo_data(commodity_name):
    """
    为指定农产品生成 180 天的模拟历史价格数据。

    模拟逻辑：
    - 基于基准价格加入季节性波动（正弦函数）
    - 加入随机噪声模拟市场波动
    - 加入长期趋势（缓慢上涨或下跌）

    参数:
        commodity_name: 农产品名称

    返回:
        历史价格数组，每项含 date 和 price
    """
    if commodity_name not in COMMODITY_BASE_PRICES:
        return None

    base_price = COMMODITY_BASE_PRICES[commodity_name]
    historical_prices = []

    # 生成 180 天数据（约 6 个月）
    start_date = datetime(2026, 1, 1)
    days = 180

    # 随机确定长期趋势（-5% 到 +5% /月）
    trend_per_day = random.uniform(-0.002, 0.002)

    # 季节性波动参数
    season_amplitude = base_price * 0.1  # 波动幅度为基准价的 10%
    season_period = random.uniform(40, 60)  # 波动周期 40-60 天
    phase = random.uniform(0, 2 * math.pi)  # 随机相位

    for day in range(days):
        date = start_date + timedelta(days=day)

        # 长期趋势
        trend_component = trend_per_day * day

        # 季节性波动
        season_component = (season_amplitude / base_price) * math.sin(2 * math.pi * day / season_period + phase)

        # 随机噪声（日波动 ±3%）
        noise = random.uniform(-0.03, 0.03)

        # 计算当日价格
        price_factor = 1 + trend_component + season_component + noise
        price = base_price * price_factor

        # 确保价格为正数
        price = max(price * 0.5, round(price, 2))

        historical_prices.append({
            "date": date.strftime("%Y-%m-%d"),
            "price": round(price, 2)
        })

    return historical_prices


def calculate_sma(prices, window):
    """
    计算简单移动平均线（Simple Moving Average）。

    参数:
        prices: 价格序列（列表）
        window: 窗口大小（天数）

    返回:
        SMA 值列表
    """
    sma = []
    for i in range(len(prices)):
        if i < window - 1:
            sma.append(None)
        else:
            avg = sum(prices[i - window + 1:i + 1]) / window
            sma.append(round(avg, 2))
    return sma


def calculate_volatility(prices):
    """
    计算价格波动率（变异系数 CV）。

    参数:
        prices: 价格序列

    返回:
        波动率（0-1 之间的小数）
    """
    if len(prices) < 2:
        return 0.0

    mean = sum(prices) / len(prices)
    if mean == 0:
        return 0.0

    variance = sum((p - mean) ** 2 for p in prices) / (len(prices) - 1)
    std_dev = math.sqrt(variance)
    cv = std_dev / mean
    return round(cv, 4)


def detect_trend(sma_short, sma_long):
    """
    根据短期和长期均线判断趋势。

    规则：
    - 短期均线 > 长期均线 → 上升趋势
    - 短期均线 < 长期均线 → 下降趋势
    - 差异小于 1% → 稳定

    参数:
        sma_short: 最新短期均线值
        sma_long: 最新长期均线值

    返回:
        趋势字符串：rising / falling / stable
    """
    if sma_short is None or sma_long is None:
        return "stable"

    diff_pct = (sma_short - sma_long) / sma_long

    if diff_pct > 0.01:
        return "rising"
    elif diff_pct < -0.01:
        return "falling"
    else:
        return "stable"


def predict_price(current_price, trend, sma_short, sma_long, volatility, days_ahead):
    """
    基于趋势和均线预测未来价格。

    预测逻辑：
    - 基础价格 = 当前价格
    - 趋势调整 = 短期均线与长期均线的差异比例
    - 波动范围 = 波动率 * 时间因子

    参数:
        current_price: 当前价格
        trend: 趋势字符串
        sma_short: 短期均线
        sma_long: 长期均线
        volatility: 波动率
        days_ahead: 预测天数

    返回:
        预测价格
    """
    if sma_short is None or sma_long is None or sma_long == 0:
        return current_price

    # 趋势动量
    momentum = (sma_short - sma_long) / sma_long

    # 时间衰减因子（越远的预测越保守）
    time_decay = min(days_ahead / 90, 1.0)

    # 预测价格
    predicted = current_price * (1 + momentum * time_decay)

    # 加入波动率调整（±一个标准差范围内的中值）
    volatility_adj = volatility * math.sqrt(days_ahead / 30) * 0.5
    if trend == "rising":
        predicted *= (1 + volatility_adj * 0.3)
    elif trend == "falling":
        predicted *= (1 - volatility_adj * 0.3)

    return round(max(predicted, 0.01), 2)


def find_best_sell_window(prices, trend, predicted_30d, predicted_90d):
    """
    分析最优销售窗口。

    参数:
        prices: 最近的价格序列
        trend: 当前趋势
        predicted_30d: 30 天预测价
        predicted_90d: 90 天预测价

    返回:
        最优销售窗口建议
    """
    current = prices[-1]
    avg_30 = sum(prices[-30:]) / min(30, len(prices))
    max_30 = max(prices[-30:])
    min_30 = min(prices[-30:])

    if trend == "rising":
        if predicted_30d > current * 1.05:
            window = "建议等待 15-30 天后出售"
            reason = f"价格呈上升趋势，30 天后预计可达到 {predicted_30d} 元"
        else:
            window = "建议 7 天内出售"
            reason = "虽有上升趋势但涨幅有限，建议及时出手锁定利润"
    elif trend == "falling":
        if predicted_30d < current * 0.95:
            window = "建议立即出售"
            reason = f"价格持续下跌，30 天后预计降至 {predicted_30d} 元，越早出手越好"
        else:
            window = "建议 3-7 天内出售"
            reason = "下跌趋势明显，短期内应尽快出售"
    else:
        window = "可根据个人资金需求灵活安排"
        reason = f"价格相对稳定，近期波动在 {min_30}-{max_30} 元之间"

    return {
        "recommendation": window,
        "reason": reason,
        "current_vs_30d_avg": f"当前价格{('高于' if current > avg_30 else '低于')}近 30 天均价 {avg_30:.2f} 元"
    }


def predict_market_price(commodity_name, historical_prices):
    """
    市场价格预测主函数。

    参数:
        commodity_name: 农产品名称
        historical_prices: 历史价格数组，每项含 date 和 price

    返回:
        预测结果字典
    """
    if not historical_prices or len(historical_prices) < 10:
        return {"error": "历史数据不足，至少需要 10 条价格记录"}

    # 提取价格序列
    prices = [entry["price"] for entry in historical_prices]
    dates = [entry["date"] for entry in historical_prices]

    # 当前价格（最新价格）
    current_price = prices[-1]

    # 计算移动平均线
    sma_7 = calculate_sma(prices, 7)
    sma_30 = calculate_sma(prices, 30)

    # 获取最新均线值
    latest_sma_7 = sma_7[-1] if sma_7[-1] is not None else current_price
    latest_sma_30 = sma_30[-1] if sma_30[-1] is not None else current_price

    # 检测趋势
    trend = detect_trend(latest_sma_7, latest_sma_30)

    # 计算波动率
    volatility = calculate_volatility(prices)

    # 预测未来价格
    predicted_30d = predict_price(current_price, trend, latest_sma_7, latest_sma_30, volatility, 30)
    predicted_90d = predict_price(current_price, trend, latest_sma_7, latest_sma_30, volatility, 90)

    # 计算价格区间
    recent_30 = prices[-30:]
    price_range = {
        "30d_high": round(max(recent_30), 2),
        "30d_low": round(min(recent_30), 2),
        "30d_avg": round(sum(recent_30) / len(recent_30), 2),
        "overall_high": round(max(prices), 2),
        "overall_low": round(min(prices), 2)
    }

    # 最优销售窗口
    best_sell_window = find_best_sell_window(prices, trend, predicted_30d, predicted_90d)

    # 波动率等级
    if volatility < 0.03:
        volatility_level = "低"
    elif volatility < 0.06:
        volatility_level = "中"
    else:
        volatility_level = "高"

    # 构建结果
    result = {
        "commodity": commodity_name,
        "data_points": len(prices),
        "date_range": f"{dates[0]} 至 {dates[-1]}",
        "current_price": current_price,
        "predicted_price_30d": predicted_30d,
        "predicted_price_90d": predicted_90d,
        "trend": trend,
        "trend_indicators": {
            "sma_7": latest_sma_7,
            "sma_30": latest_sma_30,
            "sma_signal": "短期均线" + ("高于" if latest_sma_7 > latest_sma_30 else "低于") + "长期均线"
        },
        "volatility": volatility,
        "volatility_level": volatility_level,
        "price_range": price_range,
        "best_sell_window": best_sell_window,
        "confidence_note": "预测基于历史数据的移动平均和趋势分析，仅供参考，实际价格受天气、政策、供需等因素影响"
    }

    return result


def main():
    """
    脚本入口函数。
    支持从 stdin 读取 JSON 数据，或使用 --demo 参数生成演示数据。
    """
    parser = argparse.ArgumentParser(description="农产品市场行情预测工具")
    parser.add_argument("--demo", action="store_true", help="使用模拟演示数据运行预测")
    parser.add_argument("--input", type=str, help="输入 JSON 文件路径")
    parser.add_argument("--commodity", type=str, help="指定农产品名称（配合 --demo 使用）")
    parser.add_argument("--list-commodities", action="store_true", help="列出所有支持的农产品")
    args = parser.parse_args()

    # 列出支持的农产品
    if args.list_commodities:
        print("支持的农产品列表：")
        for name, price in COMMODITY_BASE_PRICES.items():
            print(f"  {name}（基准价：{price} 元/公斤）")
        return

    # 数据获取
    if args.demo:
        commodity_name = args.commodity or "玉米"
        historical_prices = generate_demo_data(commodity_name)
        if historical_prices is None:
            print(f"错误：不支持的农产品「{commodity_name}」。使用 --list-commodities 查看支持列表。", file=sys.stderr)
            sys.exit(1)
        print(f"# [演示模式] 已生成 {commodity_name} 的 180 天模拟价格数据", file=sys.stderr)
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            data = json.load(f)
        commodity_name = data.get("commodity_name", "未知")
        historical_prices = data.get("historical_prices", [])
    else:
        raw = sys.stdin.read().strip()
        if not raw:
            print("错误：未提供输入数据。请通过 --input 指定文件，或使用 --demo 运行演示。", file=sys.stderr)
            sys.exit(1)
        data = json.loads(raw)
        commodity_name = data.get("commodity_name", "未知")
        historical_prices = data.get("historical_prices", [])

    # 执行预测
    result = predict_market_price(commodity_name, historical_prices)

    # 输出 JSON 结果
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
