# AEKF SOC估计系统 - 项目总结

## 项目概述

基于自适应扩展卡尔曼滤波（AEKF）的锂电池SOC估计系统，集成平台期补偿功能，支持在线/离线两种平台期检测模式。

**技术亮点：**
- 后处理补偿架构（独立于AEKF核心算法）
- 双指数衰减补偿模型
- OCV梯度 + 卡尔曼协方差融合检测
- 配置驱动设计（YAML配置文件）

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行程序

**默认模式（离线预设平台期）：**
```bash
python main.py
```

**在线检测模式：**
```bash
python main.py --online-detection
```

### 3. 输出文件

程序运行后，输出文件自动保存到 `output/` 目录：

- **图片**：`output/figures/`
  - `soc_estimation_results.png` - SOC估计对比图
  - `voltage_estimation_results.png` - 电压估计对比图

- **数据**：`output/data/`
  - `socdj1DST.mat` - SOC估计结果数据

---

## 项目结构

```
MATLAB_to_Python/
│
├── main.py                          # 主程序入口
├── requirements.txt                 # 依赖包列表
├── README.md                        # 项目详细文档
├── PROJECT_SUMMARY.md              # 项目快速总结（本文件）
│
├── algorithms/                      # 核心算法模块
│   ├── aekf_soc_estimation.py      # AEKF SOC估计主算法
│   ├── ffrls_function.py           # FFRLS参数辨识（二阶RC）
│   ├── arsr_function.py            # ARSR参数辨识（二阶RC）
│   ├── ffrls_function_one_order.py # FFRLS参数辨识（一阶RC）
│   ├── arsr_function_one_order.py  # ARSR参数辨识（一阶RC）
│   ├── online_plateau_detector.py  # 在线平台期检测器
│   ├── soc_compensation.py         # SOC补偿后处理模块
│   └── utils.py                    # 工具函数（评估、可视化）
│
├── config/                          # 配置文件目录
│   ├── compensation_config.yaml    # 补偿策略配置
│   └── plateau_ranges.yaml         # 平台期预设范围
│
├── data/                            # 输入数据
│   ├── ludj1DST.mat                # 电压测量数据
│   └── lidj1DST.mat                # 电流测量数据
│
├── output/                          # 输出目录
│   ├── figures/                    # 图表输出
│   ├── data/                       # 数据输出
│   └── logs/                       # 日志文件
│
├── utils/                           # 工具模块
│   ├── data_loader.py              # 数据加载器
│   └── visualization.py            # 可视化工具
│
├── tools/                           # 辅助工具脚本
│   ├── analysis/                   # 分析工具
│   │   ├── test_online_detection.py         # 在线检测测试
│   │   ├── analyze_plateau_characteristics.py # 平台期特性分析
│   │   └── compare_compensation_strategies.py # 补偿策略对比
│   ├── validation/                 # 验证工具
│   │   └── verify_compensation.py  # 补偿效果验证
│   └── visualization/              # 可视化工具
│       └── plot_data_curves.py     # 数据曲线绘制
│
├── docs/                            # 文档目录
│   ├── QUICK_START.md              # 快速开始指南
│   ├── USAGE.md                    # 详细使用说明
│   ├── ONLINE_DETECTION_GUIDE.md   # 在线检测指南
│   └── archive/                    # 归档文档
│
├── AFFRLS-AEKF/                    # MATLAB源代码（参考）
└── parameter_identify/              # MATLAB参数辨识源码（参考）
```

---

## 核心功能

### 1. AEKF SOC估计

**参数辨识算法：**
- FFRLS（遗忘因子递推最小二乘）- 默认
- ARSR（自适应递推平方根）- 可选

**电池模型：**
- 二阶RC等效电路模型
- OCV-SOC多项式拟合（7阶）
- 动态参数自适应辨识

### 2. 平台期检测

**离线模式（默认）：**
- 使用预先分析的平台期范围（`config/plateau_ranges.yaml`）
- 适合已知工况的批量处理
- 运行速度快

**在线模式（`--online-detection`）：**
- 实时检测平台期出现
- **双判据融合检测**：
  - 主判据：OCV梯度 (`dOCV/dSOC < threshold`)
  - 辅助判据：卡尔曼协方差增长 (`P[0,0] > baseline × factor`)
  - AND逻辑融合（增强鲁棒性）
- **自动过滤短区间**（`< 1000秒`），只保留主平台期
- 适合未知工况或实时应用

### 3. SOC补偿

**双指数衰减模型：**
```
ΔQ(t) = a1·exp(-b1·t) + a2·exp(-b2·t)
```
- **慢衰减项** (`a1, b1`)：维持前期补偿效果
- **快衰减项** (`a2, b2`)：后期加速归零
- **物理意义**：模拟平台期误差随时间的自然衰减

**关键参数**（`config/compensation_config.yaml`）：
```yaml
a1: 5.500000e-03   # 慢衰减幅度
b1: 8.000000e-05   # 慢衰减率（τ1 = 12500秒）
a2: 3.500000e-03   # 快衰减幅度
b2: 8.000000e-04   # 快衰减率（τ2 = 1250秒）
```

---

## 性能指标

**原始AEKF：**
- RMSE: 0.005639
- MAE: 0.004406
- MAPE: 1.21%

**补偿后AEKF（在线检测）：**
- RMSE: 0.004170
- MAE: 0.003394
- MAPE: 1.01%

**性能提升：**
- RMSE相对改善：**26.05%**
- MAE相对改善：**22.97%**
- MAPE相对改善：**16.51%**

---

## 配置文件说明

### 1. `config/compensation_config.yaml`

补偿策略配置文件：

```yaml
compensation:
  enabled: true                    # 是否启用补偿
  strategy: exponential            # 补偿策略（exponential/linear/none）
  verbose: true                    # 详细输出

exponential_model:
  params:
    a1: 5.500000e-03              # 双指数模型参数
    b1: 8.000000e-05
    a2: 3.500000e-03
    b2: 8.000000e-04
```

### 2. `config/plateau_ranges.yaml`

预设平台期范围（离线模式使用）：

```yaml
plateau_periods:
  - start: 11964                   # 平台期起始时间（秒）
    end: 19517                     # 平台期结束时间（秒）
    description: "主平台期"
```

---

## 常用命令

### 基础运行

```bash
# 离线模式（默认）
python main.py

# 在线检测模式
python main.py --online-detection
```

### 分析工具

```bash
# 在线检测对比测试
python tools/analysis/test_online_detection.py

# 平台期特性分析
python tools/analysis/analyze_plateau_characteristics.py

# 补偿策略对比
python tools/analysis/compare_compensation_strategies.py

# 验证补偿效果
python tools/validation/verify_compensation.py
```

### 可视化

```bash
# 绘制原始数据曲线
python tools/visualization/plot_data_curves.py
```

---

## 技术栈

- **Python 3.7+**
- **NumPy** - 数值计算
- **SciPy** - 科学计算（MATLAB文件读取）
- **Matplotlib** - 数据可视化
- **PyYAML** - 配置文件解析

---

## 常见问题

### 1. 如何切换参数辨识算法？

修改 `main.py` 第59行：
```python
aekf = AEKF_SOC(
    parameter_identifier='ARSR',  # 改为 'ARSR'
    enable_online_detection=enable_online_detection
)
```

### 2. 如何调整在线检测灵敏度？

修改 `algorithms/online_plateau_detector.py` 初始化参数：
```python
OnlinePlateauDetector(
    gradient_threshold=0.05,    # OCV梯度阈值（降低=更敏感）
    covariance_factor=1.5,      # 协方差因子（降低=更敏感）
    smooth_window=10,           # 平滑窗口
    min_duration=100            # 最小持续时间
)
```

### 3. 如何修改补偿参数？

编辑 `config/compensation_config.yaml` 文件中的参数。

### 4. 输出文件保存在哪里？

所有输出文件保存在 `output/` 目录：
- 图片：`output/figures/`
- 数据：`output/data/`
- 日志：`output/logs/`

---

## 文档导航

- [README.md](README.md) - 完整项目文档
- [docs/QUICK_START.md](docs/QUICK_START.md) - 快速开始指南
- [docs/USAGE.md](docs/USAGE.md) - 详细使用说明
- [docs/ONLINE_DETECTION_GUIDE.md](docs/ONLINE_DETECTION_GUIDE.md) - 在线检测专题

---

## 更新日志

### v2.0 (2026-01-15)

- ✅ 恢复参数辨识函数文件（FFRLS/ARSR）
- ✅ 修改输出路径到 `output/` 目录
- ✅ 精简项目结构
- ✅ 修复重复输出问题
- ✅ 优化补偿模型（双指数衰减）
- ✅ 实现在线平台期检测
- ✅ 自动过滤短平台期区间
- ✅ 添加性能改善百分比输出

### v1.0 (2025-12-20)

- 初始版本发布
- AEKF SOC估计算法实现
- 平台期补偿功能集成

---

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

---

## 联系方式

如有问题或建议，请提交 Issue 或 Pull Request。
