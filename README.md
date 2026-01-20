# AEKF SOC估计系统（集成平台期补偿）

**自适应扩展卡尔曼滤波（AEKF）+ 平台期补偿的锂电池SOC估计系统**

[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## 📋 目录

- [项目概述](#项目概述)
- [核心特性](#核心特性)
- [快速开始](#快速开始)
- [项目结构](#项目结构)
- [使用说明](#使用说明)
- [配置文件](#配置文件)
- [工具脚本](#工具脚本)
- [技术文档](#技术文档)
- [性能指标](#性能指标)
- [常见问题](#常见问题)

---

## 🎯 项目概述

本项目实现了基于**自适应扩展卡尔曼滤波（AEKF）**的锂电池SOC估计算法，并集成了**平台期补偿模块**，用于解决电池放电平台期（如LiFePO4）的SOC估计精度下降问题。

### 核心创新

1. **后处理补偿架构**：补偿模块完全独立于AEKF，保持算法模块化
2. **指数衰减补偿模型**：基于平台期误差演化规律的物理模型
3. **双模式平台期检测**：支持离线预设 + 在线实时检测两种模式
4. **在线检测融合策略**：OCV梯度（主判据）+ 卡尔曼协方差（辅助判据）
5. **配置驱动设计**：通过YAML配置文件灵活切换补偿策略

### 适用场景

- ✅ LiFePO4电池（明显平台期特征）
- ✅ DST/UDDS标准测试工况
- ✅ 嵌入式BMS系统应用
- ✅ 科研论文实验验证

---

## ✨ 核心特性

### AEKF算法

- [x] 自适应参数辨识（FFRLS/ARSR）
- [x] 非线性系统建模（RC等效电路）
- [x] 实时SOC估计
- [x] 电压预测与误差分析

### 平台期补偿

- [x] 三种补偿策略（无/线性/指数）
- [x] **双模式检测**：离线预设 + 在线实时检测
- [x] **在线检测算法**：OCV梯度 + 卡尔曼协方差双判据融合
- [x] 后处理独立架构
- [x] YAML配置管理
- [x] 补偿前后性能对比

### 数据分析

- [x] DST工况周期分析
- [x] 平台期特征提取
- [x] 补偿模型拟合
- [x] 性能指标评估

---

## 🚀 快速开始

### 环境要求

```bash
Python >= 3.7
numpy >= 1.19.0
scipy >= 1.5.0
matplotlib >= 3.2.0
pyyaml >= 5.3.0
```

### 安装依赖

```bash
pip install -r requirements.txt
```

### 运行主程序

**方式一：使用离线预设平台期（默认）**

```bash
python main.py
```

**方式二：使用在线平台期检测**

```bash
python main.py --online-detection
```

### 预期输出

```
[1/6] 加载数据...
  数据长度: 27374 秒
  初始SOC: 96.00%

[2/6] 初始化AEKF估计器...
  参数辨识算法: FFRLS

[3/6] 执行SOC估计...
  估计完成，共 27373 个数据点

[4/6] 应用平台期补偿...
  平台期: 12846-19517秒 (6672秒)
  平均补偿: 0.39%

[5/6] 性能评估...
  原始AEKF: RMSE=0.005639
  补偿后AEKF: RMSE=0.004504
  RMSE改善: 20.1%

[6/6] 生成结果图表...
  保存图片: soc_estimation_results.png
  保存图片: voltage_estimation_results.png

输出文件:
  - soc_estimation_results.png (SOC对比)
  - voltage_estimation_results.png (电压对比)
  - data/socdj1DST.mat (估计结果)
```

---

## 📁 项目结构

```
MATLAB_to_Python/
├── main.py                      # 主程序入口
├── requirements.txt             # Python依赖
├── README.md                    # 本文档
│
├── algorithms/                  # 核心算法模块
│   ├── aekf_soc_estimation.py   # AEKF主算法
│   ├── soc_compensation.py      # 补偿后处理器
│   ├── ffrls_function.py        # FFRLS参数辨识
│   ├── arsr_function.py         # ARSR参数辨识
│   ├── preset_plateau_detector.py    # 离线预设平台期检测器
│   ├── online_plateau_detector.py    # ⭐ 在线实时平台期检测器
│   └── utils.py                 # 性能评估工具
│
├── utils/                       # 工具模块
│   ├── data_loader.py           # 数据加载
│   ├── visualization.py         # 可视化工具
│   └── __init__.py
│
├── config/                      # 配置文件
│   ├── compensation_config.yaml # 补偿策略配置
│   └── plateau_ranges.yaml      # 平台期范围配置
│
├── tools/                       # 工具脚本
│   ├── analysis/                # 数据分析脚本
│   │   ├── analyze_dst_cycles.py         # DST周期分析
│   │   ├── analyze_dst_cycles_improved.py # 改进版分析
│   │   ├── analyze_plateau_characteristics.py  # 平台期特征
│   │   ├── compare_compensation_strategies.py  # 策略对比
│   │   ├── test_pattern_detection.py     # 模式检测测试
│   │   └── test_online_detection.py      # ⭐ 在线检测对比测试
│   ├── validation/              # 验证脚本
│   │   ├── check_data.py                 # 数据检查
│   │   ├── check_positive_compensation.py # 补偿值检查
│   │   ├── verify_compensation.py        # 补偿验证
│   │   └── verify_compensation_quick.py  # 快速验证
│   └── visualization/           # 可视化脚本
│       └── plot_data_curves.py           # 数据曲线绘制
│
├── data/                        # 数据文件
│   ├── ludj1DST.mat             # 电压数据
│   ├── lidj1DST.mat             # 电流数据
│   └── socdj1DST.mat            # SOC估计结果
│
├── output/                      # 输出文件
│   ├── *.png                    # 生成的图表
│   └── *.mat                    # 分析结果
│
├── docs/                        # 文档资料
│   └── archive/                 # 历史文档
│
└── tests/                       # 单元测试
```

---

## 📖 使用说明

### 1. 基本使用

运行主程序执行完整的SOC估计流程：

```bash
python main.py
```

### 2. 选择平台期检测模式

本系统支持两种平台期检测模式：

#### **模式一：离线预设平台期（默认）**

```bash
python main.py
```

**优点：**
- ✅ 计算效率高，无需实时检测
- ✅ 适合已知工况的批量处理
- ✅ 可提前离线标定，精度可控

**配置方式：** 编辑 `config/plateau_ranges.yaml`

```yaml
plateau_ranges:
- start: 11964      # 起始时间（秒）
  end: 19517        # 结束时间（秒）
  duration: 7553    # 持续时长（秒）
  description: "DST工况中期平台期"
```

#### **模式二：在线实时检测** ⭐ **新功能**

```bash
python main.py --online-detection
```

**优点：**
- ✅ 自适应检测，无需离线标定
- ✅ 适用于未知工况
- ✅ 基于物理模型（OCV梯度）+ 统计信息（卡尔曼协方差）

**检测原理：**
1. **主判据**: OCV-SOC 曲线梯度 `dOCV/dSOC < 0.05 V/SOC`
2. **辅助判据**: 卡尔曼协方差 `P[0,0] > baseline × 1.5`
3. **综合判定**: 两个判据同时满足 **AND** 持续时间 > 100秒

**调整检测参数：** 编辑 [algorithms/aekf_soc_estimation.py:65-70](algorithms/aekf_soc_estimation.py#L65-L70)

```python
self.online_detector = OnlinePlateauDetector(
    gradient_threshold=0.05,     # OCV梯度阈值（V/SOC），越小越严格
    covariance_factor=1.5,       # 协方差增长因子，越大越保守
    smooth_window=10,            # 平滑窗口（秒），减少噪声
    min_duration=100             # 最小持续时间（秒），过滤短暂波动
)
```

**对比测试：**

```bash
# 对比在线检测 vs 离线预设的效果
python tools/analysis/test_online_detection.py
```

生成对比图 `online_vs_preset_comparison.png`，包含：
- SOC估计轨迹 + 平台期标注
- OCV梯度变化
- 卡尔曼协方差变化
- 检测结果对比

### 3. 切换补偿策略

编辑 `config/compensation_config.yaml`：

```yaml
# 选择补偿策略
compensation_strategy: 'exponential'  # 'none', 'linear', 'exponential'
```

**策略说明：**
- `none`: 不应用补偿，仅使用原始AEKF
- `linear`: 线性补偿模型（R²=0.871）
- `exponential`: 指数衰减模型（R²=0.757，推荐）

### 4. 使用工具脚本

#### 分析DST工况周期

```bash
python tools/analysis/analyze_dst_cycles.py
```

输出：
- 周期划分结果
- 平台期检测结果
- 可视化图表

#### 对比补偿策略

```bash
python tools/analysis/compare_compensation_strategies.py
```

输出：
- 不同策略性能对比
- 误差分析
- 对比图表

#### 验证补偿效果

```bash
python tools/validation/verify_compensation_quick.py
```

输出：
- 补偿关系验证
- 统计信息
- 一致性检查

---

## ⚙️ 配置文件

### 补偿策略配置

**文件**: `config/compensation_config.yaml`

```yaml
# 补偿策略选择
compensation_strategy: 'exponential'

# 平台期检测
plateau_detection:
  enabled: true
  method: 'preset'  # 使用预设平台期
  preset_detection:
    config_file: 'config/plateau_ranges.yaml'
  verbose: true

# 线性补偿模型
linear_model:
  params:
    a: -1.566207e-06  # 斜率
    b: 0.002030       # 截距

# 指数衰减补偿模型
exponential_model:
  params:
    a: 1.240325e-02   # 初始误差幅度
    b: 1.973702e-04   # 衰减率
    c: -3.000000e-03  # 稳态误差
```

### 平台期范围配置

**文件**: `config/plateau_ranges.yaml`

```yaml
plateau_ranges:
- start: 12846
  end: 19517
  duration: 6671
  description: "DST工况中期平台期（基于离线分析）"
```

---

## 🔧 工具脚本

### 分析工具 (tools/analysis/)

| 脚本 | 功能 | 输出 |
|-----|------|------|
| `analyze_dst_cycles.py` | DST工况周期分析 | 周期划分图、平台期检测结果 |
| `analyze_dst_cycles_improved.py` | 改进版平台期检测 | 对比分析、性能提升 |
| `analyze_plateau_characteristics.py` | 平台期特征分析 | 电压变化率、补偿模型参数 |
| `compare_compensation_strategies.py` | 补偿策略对比 | 性能对比表、误差分析图 |
| `test_pattern_detection.py` | 模式检测测试 | 检测准确率、召回率 |

### 验证工具 (tools/validation/)

| 脚本 | 功能 | 输出 |
|-----|------|------|
| `check_data.py` | 数据文件检查 | 数据统计、完整性验证 |
| `check_positive_compensation.py` | 补偿值正负检查 | 补偿范围、统计信息 |
| `verify_compensation.py` | 补偿验证（详细版） | 对比图、验证报告 |
| `verify_compensation_quick.py` | 快速验证 | 关键指标、一致性检查 |

### 可视化工具 (tools/visualization/)

| 脚本 | 功能 | 输出 |
|-----|------|------|
| `plot_data_curves.py` | 绘制原始数据曲线 | 电压/电流/SOC图表 |

---

## 📚 技术文档

详细技术文档位于 `docs/archive/` 目录：

| 文档 | 说明 |
|-----|------|
| `README_compensation_refactored.md` | 补偿架构重构说明 |
| `补偿参数调整说明.md` | 指数模型参数调整过程 |
| `补偿效果分析.md` | 性能改善分析报告 |
| `平台期检测改进说明.md` | 检测算法改进细节 |

### 关键技术点

#### 1. 后处理补偿架构

```
AEKF算法 → 原始SOC估计 → 补偿后处理 → 补偿后的SOC
     ↓                          ↓
  保持不变                  独立模块
```

**优势**：
- ✅ AEKF算法保持独立
- ✅ 补偿可配置可关闭
- ✅ 易于验证和调试

#### 2. 指数衰减补偿模型

```python
ΔQ(t) = a * exp(-b * t) + c
```

**参数**：
- a = 0.012403 (初始误差幅度)
- b = 0.0001974 (衰减率，τ=5066s)
- c = -0.003 (稳态误差)

**物理意义**：
- 平台期初期：误差较大（~0.94%）
- 指数衰减：误差逐渐减小
- 平台期末期：误差接近零（~0.03%）

#### 3. 混合离线-在线策略

| 阶段 | 方法 | 优势 |
|-----|------|------|
| **离线** | 平台期识别、模型拟合 | 准确、可重复 |
| **在线** | 预设范围判定、实时补偿 | 快速、低计算量 |

---

## 📊 性能指标

### SOC估计精度

| 指标 | 原始AEKF | 补偿后AEKF | 改善 |
|-----|---------|-----------|-----|
| **RMSE** | 0.005639 | 0.004504 | ⬇️ 20.1% |
| **MAE** | 0.004406 | 0.003457 | ⬇️ 21.5% |
| **MAPE** | 1.21% | 1.02% | ⬇️ 0.19% |
| **R²** | 0.999515 | 0.999690 | ⬆️ 0.000175 |

### 补偿统计

- **平台期**: 12846-19517秒（6672秒）
- **补偿点数**: 6672个
- **平均补偿**: 0.39%
- **补偿范围**: 0.03% - 0.94%
- **负补偿点**: 0（全部为正）

### 计算性能

- **估计速度**: ~27000点/秒（i7-10700, 单线程）
- **内存占用**: <100MB
- **实时性**: 满足1Hz采样率要求

---

## ❓ 常见问题

### Q1: 如何更换数据文件？

**A**: 编辑 `utils/data_loader.py`中的默认路径，或在调用时传递参数：

```python
from utils.data_loader import load_dst_data

data = load_dst_data(
    voltage_file='path/to/voltage.mat',
    current_file='path/to/current.mat'
)
```

### Q2: 补偿策略如何选择？

**A**: 推荐优先级：

1. **指数衰减** (`exponential`): 物理意义强，适合大部分情况
2. **线性补偿** (`linear`): 拟合精度高，适合短期应用
3. **无补偿** (`none`): 作为baseline对比

### Q3: 平台期范围如何确定？

**A**: 运行分析脚本自动检测：

```bash
python tools/analysis/analyze_dst_cycles_improved.py
```

或手动编辑 `config/plateau_ranges.yaml`

### Q4: 如何用于其他电池类型？

**A**:
1. 修改 `algorithms/aekf_soc_estimation.py` 中的OCV-SOC查找表
2. 调整RC参数初始值
3. 重新标定平台期范围（如果存在）

### Q5: 补偿为什么不融入AEKF内部？

**A**: 参见文档 `docs/archive/平台期检测改进说明.md`。简要原因：

- 内部修改会破坏卡尔曼滤波器的协方差一致性
- 导致震荡和发散
- 后处理架构更稳定且易于维护

### Q6: 如何添加新的补偿模型？

**A**:
1. 在 `config/compensation_config.yaml` 添加模型参数
2. 在 `algorithms/soc_compensation.py` 的 `_calculate_compensation()` 方法添加计算逻辑
3. 更新配置文件的策略选项

---

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

### 开发环境设置

```bash
git clone <repository>
cd MATLAB_to_Python
pip install -r requirements.txt
python -m pytest tests/  # 运行测试
```

### 代码规范

- 遵循PEP 8
- 函数添加docstring
- 提交前运行测试

---

## 📄 许可证

MIT License

---

## 📧 联系方式

如有问题或建议，请联系项目维护者或提交Issue。

---

## 🙏 致谢

- 原始MATLAB代码来源：AFFRLS-AEKF项目
- 感谢所有贡献者和测试用户

---

**最后更新**: 2026-01-14
**版本**: v2.0 (后处理架构)
