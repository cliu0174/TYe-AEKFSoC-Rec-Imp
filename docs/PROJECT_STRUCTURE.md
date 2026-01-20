# 项目结构说明

## 📁 目录树

```
MATLAB_to_Python/
│
├── 📄 main.py                          # 主程序入口（简洁版）
├── 📄 requirements.txt                 # Python依赖列表
├── 📄 README.md                        # 完整项目文档
├── 📄 QUICK_START.md                   # 快速开始指南
├── 📄 PROJECT_STRUCTURE.md             # 本文档
│
├── 📦 algorithms/                      # 核心算法模块
│   ├── aekf_soc_estimation.py          # AEKF主算法
│   ├── soc_compensation.py             # SOC补偿后处理器
│   ├── preset_plateau_detector.py      # 预设平台期检测器
│   ├── online_plateau_detector.py      # 在线平台期检测器（已弃用）
│   ├── simple_online_detector.py       # 简单在线检测器（已弃用）
│   ├── plateau_compensator.py          # 补偿协调器（旧版）
│   ├── ffrls_function.py               # FFRLS参数辨识
│   ├── arsr_function.py                # ARSR参数辨识
│   └── utils.py                        # 性能评估工具
│
├── 📦 utils/                           # 工具模块（新）
│   ├── data_loader.py                  # 数据加载工具
│   ├── visualization.py                # 可视化工具
│   └── __init__.py                     # 模块初始化
│
├── 📦 config/                          # 配置文件
│   ├── compensation_config.yaml        # 补偿策略配置
│   └── plateau_ranges.yaml             # 平台期范围配置
│
├── 📦 tools/                           # 工具脚本集合
│   ├── 📁 analysis/                    # 数据分析脚本
│   │   ├── analyze_dst_cycles.py       # DST周期分析（原始版）
│   │   ├── analyze_dst_cycles_improved.py  # DST周期分析（改进版）
│   │   ├── analyze_plateau_characteristics.py  # 平台期特征提取
│   │   ├── compare_compensation_strategies.py  # 补偿策略对比
│   │   └── test_pattern_detection.py   # 模式检测测试
│   │
│   ├── 📁 validation/                  # 验证测试脚本
│   │   ├── check_data.py               # 数据文件检查
│   │   ├── check_positive_compensation.py  # 补偿值正负检查
│   │   ├── verify_compensation.py      # 补偿验证（详细版）
│   │   └── verify_compensation_quick.py  # 补偿验证（快速版）
│   │
│   └── 📁 visualization/               # 可视化脚本
│       └── plot_data_curves.py         # 绘制数据曲线
│
├── 📦 data/                            # 数据文件
│   ├── ludj1DST.mat                    # 电压数据（DST工况）
│   ├── lidj1DST.mat                    # 电流数据（DST工况）
│   └── socdj1DST.mat                   # SOC估计结果
│
├── 📦 output/                          # 输出文件
│   ├── *.png                           # 生成的图表
│   └── *.mat                           # 分析结果数据
│
├── 📦 docs/                            # 文档资料
│   └── 📁 archive/                     # 历史文档归档
│       ├── README_compensation_refactored.md
│       ├── 补偿参数调整说明.md
│       ├── 补偿效果分析.md
│       ├── 平台期检测改进说明.md
│       └── ... (其他历史文档)
│
├── 📦 tests/                           # 单元测试
│   └── ... (待补充)
│
└── 📦 其他文件
    ├── main_old.py                     # 旧版main.py（备份）
    ├── .gitignore                      # Git忽略文件
    ├── __init__.py                     # 包初始化
    └── ... (临时文件已清理)
```

---

## 📂 目录功能说明

### 核心模块 (algorithms/)

#### 主要算法
- **aekf_soc_estimation.py**: AEKF核心算法实现
  - 自适应扩展卡尔曼滤波
  - 支持FFRLS/ARSR参数辨识
  - 实时SOC估计
  - 状态向量：[SOC, V1, V2]

- **soc_compensation.py**: 补偿后处理器（v2.0）
  - 独立的补偿模块
  - 支持多种补偿策略
  - 配置驱动设计
  - 统计信息输出

#### 平台期检测
- **preset_plateau_detector.py**: 预设平台期检测器（推荐）
  - 基于先验知识
  - 时间范围判定
  - 稳定可靠

- **online_plateau_detector.py**: 在线检测器（已弃用）
  - 模式识别
  - 需要完整数据
  - 实时性差

- **simple_online_detector.py**: 简单在线检测器（已弃用）
  - 电压方差判定
  - 结果不稳定

#### 参数辨识
- **ffrls_function.py**: 遗忘因子递推最小二乘
- **arsr_function.py**: 自适应遗忘因子递推

#### 工具
- **utils.py**: 性能评估函数
  - RMSE, MAE, MAPE, R²计算

---

### 工具模块 (utils/)

**新增模块**，从main.py提取：

- **data_loader.py**: 数据加载
  - `load_dst_data()`: 加载DST测试数据
  - `calculate_coulomb_counting_soc()`: 库伦计数SOC
  - `load_soc_estimation_results()`: 加载估计结果

- **visualization.py**: 可视化
  - `plot_soc_comparison()`: SOC对比图
  - `plot_voltage_comparison()`: 电压对比图
  - `plot_simple_curves()`: 简单数据曲线

**优势**：
- ✅ main.py更简洁（从280行减少到140行）
- ✅ 代码复用性强
- ✅ 易于测试和维护

---

### 配置文件 (config/)

#### compensation_config.yaml
```yaml
补偿策略配置：
- compensation_strategy: 策略选择
- plateau_detection: 平台期检测配置
- linear_model: 线性模型参数
- exponential_model: 指数模型参数
```

#### plateau_ranges.yaml
```yaml
平台期范围列表：
- start: 起始时间
- end: 结束时间
- duration: 持续时长
- description: 描述信息
```

---

### 工具脚本 (tools/)

#### tools/analysis/ (分析工具)

| 脚本 | 功能 | 主要输出 |
|-----|------|---------|
| `analyze_dst_cycles.py` | DST工况周期分析 | 周期划分图、平台期识别 |
| `analyze_dst_cycles_improved.py` | 改进版周期分析 | 对比原始/改进方法 |
| `analyze_plateau_characteristics.py` | 平台期特征分析 | 电压变化率、补偿模型 |
| `compare_compensation_strategies.py` | 策略对比 | 性能对比表、误差分析 |
| `test_pattern_detection.py` | 模式检测测试 | 检测准确率 |

#### tools/validation/ (验证工具)

| 脚本 | 功能 | 主要输出 |
|-----|------|---------|
| `check_data.py` | 数据文件检查 | 数据统计、完整性 |
| `check_positive_compensation.py` | 补偿值检查 | 补偿范围、正负验证 |
| `verify_compensation.py` | 补偿详细验证 | 对比图、验证报告 |
| `verify_compensation_quick.py` | 快速验证 | 关键指标、一致性 |

#### tools/visualization/ (可视化工具)

| 脚本 | 功能 | 主要输出 |
|-----|------|---------|
| `plot_data_curves.py` | 绘制原始数据 | 电压/电流/SOC图 |

---

### 数据文件 (data/)

#### 输入数据
- **ludj1DST.mat**: DST工况电压数据（27374秒）
- **lidj1DST.mat**: DST工况电流数据（27374秒）

#### 输出数据
- **socdj1DST.mat**: SOC估计结果
  - `SOC_Estimated`: AEKF原始估计
  - `SOC_Compensated`: 补偿后SOC
  - `Compensation_Applied`: 应用的补偿值
  - `In_Plateau`: 平台期标记

---

### 输出文件 (output/)

#### 主程序输出
- `soc_estimation_results.png`: SOC对比图（4子图）
- `voltage_estimation_results.png`: 电压对比图

#### 分析工具输出
- `pattern_division_simple.png`: 周期划分示意图
- `pattern_merged_cycles.png`: 详细周期分析
- `mid_stage_plateau.png`: 平台期检测分析
- `plateau_on_all_curves.png`: 平台期标识图
- `plateau_detection_comparison.png`: 检测方法对比
- `compensation_verification.png`: 补偿验证图
- ... (其他分析结果)

---

### 文档资料 (docs/)

#### docs/archive/
归档的历史文档：

| 文档 | 内容 |
|-----|------|
| `README_compensation_refactored.md` | 补偿架构重构说明 |
| `补偿参数调整说明.md` | 指数模型参数调整过程 |
| `补偿效果分析.md` | 性能改善详细分析 |
| `平台期检测改进说明.md` | 检测算法改进细节 |
| ... | 其他技术文档 |

**说明**：这些文档包含详细的技术推导和实验过程，供深入研究使用。

---

## 🔄 文件依赖关系

### 主程序流程

```
main.py
  ├─→ utils.data_loader.load_dst_data()
  │     └─→ scipy.io.loadmat()
  │
  ├─→ algorithms.aekf_soc_estimation.AEKF_SOC()
  │     ├─→ algorithms.ffrls_function.FFRLS()
  │     └─→ algorithms.arsr_function.ARSR()
  │
  ├─→ algorithms.soc_compensation.SOCCompensationProcessor()
  │     └─→ algorithms.preset_plateau_detector.PresetPlateauDetector()
  │
  ├─→ algorithms.utils.evaluate_performance()
  │
  └─→ utils.visualization.plot_*()
```

### 配置文件依赖

```
algorithms.soc_compensation.SOCCompensationProcessor
  ├─→ config/compensation_config.yaml
  └─→ config/plateau_ranges.yaml
```

---

## 🚫 已清理文件

以下文件已被清理或移动：

### 已删除
- `tmpclaude-*.cwd`: 临时工作目录文件（11个）

### 已移动
- `main.py` → `main_old.py`: 旧版main.py（备份）
- 各类`.md`文档 → `docs/archive/`: 历史文档归档
- 分析脚本 → `tools/analysis/`: 分析工具
- 验证脚本 → `tools/validation/`: 验证工具
- 可视化脚本 → `tools/visualization/`: 可视化工具

---

## 📝 文件命名规范

### 脚本文件
- 主程序: `main.py`
- 工具脚本: `动词_名词.py`（如 `analyze_dst_cycles.py`）
- 模块文件: `名词.py`（如 `data_loader.py`）

### 配置文件
- 格式: `.yaml`
- 命名: `功能_config.yaml`

### 输出文件
- 图片: `功能_结果.png`
- 数据: `数据类型.mat`

---

## 🔧 维护建议

### 添加新功能

1. **新算法**：添加到 `algorithms/`
2. **新工具**：添加到 `utils/`
3. **新脚本**：添加到 `tools/` 对应子目录
4. **新配置**：添加到 `config/`

### 文档更新

1. 修改 `README.md`（主文档）
2. 更新 `QUICK_START.md`（快速指南）
3. 添加详细说明到 `docs/archive/`

### 版本管理

建议使用Git管理：
```bash
git add <changed_files>
git commit -m "描述性commit message"
```

---

## ✅ 整理完成清单

- [x] 创建工具模块 `utils/`
- [x] 提取数据加载功能
- [x] 提取可视化功能
- [x] 简化 `main.py`
- [x] 组织分析脚本到 `tools/analysis/`
- [x] 组织验证脚本到 `tools/validation/`
- [x] 组织可视化脚本到 `tools/visualization/`
- [x] 清理临时文件
- [x] 归档历史文档到 `docs/archive/`
- [x] 创建统一 `README.md`
- [x] 创建 `QUICK_START.md`
- [x] 创建本文档

---

**整理日期**: 2026-01-14
**项目版本**: v2.0 (后处理架构)
**整理人**: Claude
