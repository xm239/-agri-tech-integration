# 农业技术集成 - Claude Code Skills

本仓库包含三个农业技术集成的 Claude Code Skills，旨在将人工智能与现代农业实践相结合，帮助农业生产者提升效率、降低成本、优化决策。

## 技能列表

| 技能名称 | 功能说明 | 关键词触发 |
|---------|---------|-----------|
| **drone-analyze** | 无人机巡田数据分析，解析 NDVI 遥感数据，识别作物长势异常区域 | 无人机数据、巡田分析、NDVI、长势评估 |
| **greenhouse-control** | 智能温室环境控制，根据传感器读数自动生成调控方案 | 温室控制、环控方案、大棚管理、环境调节 |
| **market-price-predict** | 农产品市场行情预测，基于历史价格数据进行趋势分析 | 行情预测、价格走势、市场分析、农产品价格 |

## 安装说明

### 环境要求

- Python 3.9 或更高版本
- pip 包管理工具

### 安装步骤

1. 克隆本仓库：

```bash
git clone <仓库地址>
cd agri-tech-integration
```

2. 安装依赖：

```bash
pip install -r requirements.txt
```

3. 验证安装：

```bash
python scripts/drone_data_analyzer.py --demo
python scripts/greenhouse_controller.py --demo
python scripts/market_price_predictor.py --demo
```

## 使用方式

### 作为 Claude Code Skills 使用

安装后，在 Claude Code 中可直接通过自然语言触发对应技能：

- "帮我分析一下今天的无人机巡田数据" → 触发 `drone-analyze`
- "温室温度偏高，帮我制定调控方案" → 触发 `greenhouse-control`
- "预测一下未来三个月玉米的价格走势" → 触发 `market-price-predict`

### 作为独立脚本使用

每个脚本均可独立运行，支持 `--demo` 参数进行演示：

```bash
# 无人机数据分析演示
python scripts/drone_data_analyzer.py --demo

# 温室控制方案演示
python scripts/greenhouse_controller.py --demo

# 市场价格预测演示
python scripts/market_price_predictor.py --demo
```

## 数据输入格式

### 无人机数据 (drone_data_analyzer.py)

输入 JSON 数组，每个元素为一个网格单元：

```json
[
  {"ndvi": 0.72, "coordinates": [116.4, 39.9]},
  {"ndvi": 0.45, "coordinates": [116.41, 39.91]}
]
```

### 温室传感器数据 (greenhouse_controller.py)

```json
{
  "temperature_c": 32.5,
  "humidity_pct": 45,
  "light_lux": 35000,
  "co2_ppm": 380,
  "soil_moisture_pct": 55
}
```

### 市场价格数据 (market_price_predictor.py)

```json
{
  "commodity_name": "玉米",
  "historical_prices": [
    {"date": "2026-01-01", "price": 2.85},
    {"date": "2026-02-01", "price": 2.90}
  ]
}
```

## 许可证

MIT License
