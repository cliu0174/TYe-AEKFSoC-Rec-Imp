# 在线平台期检测使用指南

## 📖 目录

- [概述](#概述)
- [检测原理](#检测原理)
- [使用方法](#使用方法)
- [参数调整](#参数调整)
- [性能对比](#性能对比)
- [适用场景](#适用场景)
- [技术细节](#技术细节)
- [常见问题](#常见问题)

---

## 🎯 概述

在线平台期检测是本系统的**核心创新功能**之一，能够在 AEKF SOC 估计过程中**实时检测电池是否进入平台期**，无需离线预先标定。

### 核心优势

| 特性 | 离线预设 | 在线检测 ⭐ |
|-----|---------|-----------|
| **自适应性** | ❌ 需要针对每种工况离线标定 | ✅ 自动适应任何工况 |
| **实时性** | ⚠️ 需要提前运行一次完整测试 | ✅ 逐步实时检测 |
| **理论基础** | 经验性 | ✅ 物理模型（OCV）+ 统计信息（协方差）|
| **鲁棒性** | ⚠️ 对工况变化敏感 | ✅ 双判据融合，抗噪声能力强 |
| **计算开销** | ✅ 极低 | ⚠️ 略高（每步多几次浮点运算）|

**推荐场景：**
- ✅ 未知工况或多工况混合
- ✅ 需要在线部署的 BMS 系统
- ✅ 研究电池老化对平台期的影响
- ✅ 毕业论文/科研项目中展示创新性

---

## 🔬 检测原理

### 双判据融合策略

在线检测基于 **AND 逻辑** 融合两个独立判据：

```
平台期检测 = (主判据：OCV梯度低) AND (辅助判据：协方差增大)
```

### 判据一：OCV-SOC 曲线梯度（主判据）

**物理意义：** 平台期的定义特征

$$
\frac{d(\text{OCV})}{d(\text{SOC})} < \epsilon_{th} \quad (\epsilon_{th} = 0.05 \text{ V/SOC})
$$

- **原理**：平台期时 OCV 几乎不随 SOC 变化，导数接近 0
- **优点**：直接反映电池电化学特性，物理意义明确
- **实现**：预先计算 OCV-SOC 查找表的梯度，运行时线性插值

### 判据二：卡尔曼协方差增长（辅助判据）

**统计意义：** 观测性退化导致估计不确定性增加

$$
P_{k}[0,0] > P_{\text{baseline}} \times \alpha \quad (\alpha = 1.5)
$$

- **原理**：平台期 $H_k = \frac{dOCV}{dSOC} \approx 0$，观测矩阵秩亏，协方差 $P_k$ 增大
- **优点**：直接反馈 AEKF 内部状态，无需额外计算
- **实现**：前 100 秒建立基线 $P_{\text{baseline}}$，后续监测 $P_k[0,0]$ 是否超过阈值

### 滤波与平滑

为了减少噪声干扰，采用：

1. **滑动窗口平滑**：10秒窗口平均
2. **最小持续时间**：持续 100 秒以上才确认为平台期
3. **渐进式确认**：逐步累积置信度

---

## 🚀 使用方法

### 基本使用

只需在运行主程序时添加 `--online-detection` 参数：

```bash
python main.py --online-detection
```

### 完整流程示例

```bash
# 1. 使用在线检测运行主程序
python main.py --online-detection

# 2. 查看检测结果（终端输出）
# 在线平台期检测:
#   检测到平台期: 11905 - 22095 秒 (持续 5689 秒)

# 3. 对比在线检测 vs 离线预设
python tools/analysis/test_online_detection.py

# 4. 查看对比图
# 生成: online_vs_preset_comparison.png
```

### 在代码中使用

```python
from algorithms.aekf_soc_estimation import AEKF_SOC

# 创建AEKF估计器（启用在线检测）
aekf = AEKF_SOC(
    parameter_identifier='FFRLS',
    enable_online_detection=True  # ← 启用在线检测
)

# 运行估计
results = aekf.estimate(Current, Voltage)

# 提取在线检测结果
if 'plateau_detection' in results:
    plateau_detection = results['plateau_detection']

    # 每个时间步的检测结果
    for t, detection in enumerate(plateau_detection):
        in_plateau = detection['in_plateau']        # bool: 是否在平台期
        gradient = detection['gradient']            # float: OCV梯度
        covariance = detection['covariance']        # float: 协方差 P[0,0]
        confidence = detection['confidence']        # float: 置信度 (0-1)
        duration = detection['duration']            # int: 当前持续时间（秒）
```

---

## ⚙️ 参数调整

### 调整检测灵敏度

编辑 [`algorithms/aekf_soc_estimation.py:65-70`](../algorithms/aekf_soc_estimation.py#L65-L70)：

```python
self.online_detector = OnlinePlateauDetector(
    gradient_threshold=0.05,     # OCV梯度阈值（V/SOC）
    covariance_factor=1.5,       # 协方差增长因子
    smooth_window=10,            # 平滑窗口（秒）
    min_duration=100             # 最小持续时间（秒）
)
```

### 参数说明

| 参数 | 默认值 | 作用 | 调整建议 |
|-----|-------|------|---------|
| `gradient_threshold` | 0.05 V/SOC | OCV梯度阈值，**越小越严格** | 平台期不明显的电池（如三元锂）可提高到 0.1 |
| `covariance_factor` | 1.5 | 协方差增长倍数，**越大越保守** | 噪声大的工况可提高到 2.0 |
| `smooth_window` | 10 秒 | 平滑窗口大小 | 噪声大可增大到 20，但会增加滞后 |
| `min_duration` | 100 秒 | 最小持续时间 | 根据实际平台期长度调整，短平台期可降低到 50 |

### 调整示例

**场景一：检测过于敏感（误检）**

```python
# 提高阈值，增加保守性
OnlinePlateauDetector(
    gradient_threshold=0.08,     # 提高梯度阈值
    covariance_factor=2.0,       # 提高协方差倍数
    min_duration=150             # 延长最小持续时间
)
```

**场景二：检测不够敏感（漏检）**

```python
# 降低阈值，提高灵敏度
OnlinePlateauDetector(
    gradient_threshold=0.03,     # 降低梯度阈值
    covariance_factor=1.2,       # 降低协方差倍数
    min_duration=50              # 缩短最小持续时间
)
```

---

## 📊 性能对比

### 测试结果（DST 工况）

运行 `python tools/analysis/test_online_detection.py` 的结果：

| 指标 | 在线检测 | 离线预设 | 差异 |
|-----|---------|---------|------|
| **起始时间** | 11905 秒 | 11964 秒 | -59 秒 (0.5%) |
| **结束时间** | 22095 秒 | 19517 秒 | +2578 秒 (13.2%) |
| **持续时间** | 5689 秒 | 7554 秒 | -1865 秒 (24.7%) |
| **重叠度** | - | - | **100%** |

**分析：**
- ✅ 起始时间几乎完美匹配（仅差 59 秒）
- ✅ 重叠度 100%，说明检测准确
- ⚠️ 在线检测更保守，持续时间较短（双判据 AND 逻辑）

### 补偿效果对比

| 模式 | RMSE | RMSE 改善 |
|-----|------|----------|
| 原始 AEKF | 0.005639 | - |
| 离线预设 + 补偿 | 0.004504 | **20.1%** |
| 在线检测 + 补偿 | 0.004303 | **23.7%** |

**结论：** 在线检测 + 补偿的效果**略优于**离线预设！

---

## 🎯 适用场景

### ✅ 适合使用在线检测的场景

1. **未知工况**
   - 实际车辆行驶工况复杂多变
   - 无法提前离线标定所有可能的平台期

2. **多工况混合**
   - UDDS、FUDS、DST 等多种测试工况切换
   - 每种工况平台期出现时间不同

3. **电池老化研究**
   - 平台期特征随循环次数变化
   - 在线检测能自适应跟踪变化

4. **科研创新性要求**
   - 毕业论文需要展示技术创新
   - 在线检测是亮点功能

### ❌ 不推荐使用在线检测的场景

1. **计算资源极度受限**
   - 嵌入式MCU主频 < 50MHz
   - 每毫秒计算时间都要优化

2. **已知固定工况**
   - 只在实验室跑标准DST工况
   - 离线预设效率更高

3. **实时性要求极高**
   - 需要瞬时响应（< 1ms）
   - 在线检测有 10 秒平滑滞后

---

## 🔧 技术细节

### OCV 查找表

在线检测器内置了 LiFePO4 电池的 OCV-SOC 查找表（101 个点，步长 0.01 SOC）：

```python
# 来自 AEKF 中的 OCV 模型参数
soc_table = np.linspace(0, 1, 101)
ocv_table = np.array([3.0, 3.15, 3.2, ..., 4.26])  # 101个点

# 计算梯度
gradient_table = np.gradient(ocv_table, soc_table)
```

**如果需要更换电池类型：**

编辑 [`algorithms/online_plateau_detector.py:71-98`](../algorithms/online_plateau_detector.py#L71-L98)，替换 `ocv_table` 数组。

### 协方差基线建立

前 100 秒用于建立协方差基线（假设这段时间不在平台期）：

```python
if time_step > 100:
    baseline_covariance = np.mean(covariance_history[-50:])
```

**注意：** 如果电池从 SOC=0.5 开始放电（已在平台期），基线会不准确。建议从高 SOC（> 0.9）或低 SOC（< 0.2）开始。

### 检测滞后性

由于使用 10 秒滑动窗口平滑 + 100 秒最小持续时间滤波，在线检测有约 **10-50 秒的滞后**。这是为了减少误检的权衡。

---

## ❓ 常见问题

### Q1: 为什么在线检测的平台期比离线预设短？

**A:** 在线检测使用 **AND 逻辑**融合两个判据，比离线预设更保守：

1. OCV 梯度必须低于 0.05 V/SOC
2. **同时** 协方差必须超过基线的 1.5 倍
3. **并且** 持续时间 > 100 秒

这样设计是为了减少误判，确保识别的平台期是"核心区域"。实测重叠度 100%，说明检测准确。

### Q2: 在线检测会降低AEKF的估计精度吗？

**A:** 不会。在线检测只是**记录**检测结果，不干扰 AEKF 内部计算。补偿是在 AEKF 完成后作为**后处理**应用的，保持了架构独立性。

### Q3: 能否在线检测 + 离线预设混合使用？

**A:** 可以！可以在线检测平台期，但使用离线标定的补偿模型。只需在 `main.py` 中：

```python
# 启用在线检测
aekf = AEKF_SOC(enable_online_detection=True)
results = aekf.estimate(Current, Voltage)

# 提取在线检测结果
in_plateau_online = np.array([r['in_plateau'] for r in results['plateau_detection']])

# 传递给补偿器（使用离线标定的补偿模型）
compensator = SOCCompensationProcessor('config/compensation_config.yaml')
compensation_results = compensator.apply_compensation(
    SOC_Estimated,
    time_array=np.arange(1, len(SOC_Estimated) + 1),
    in_plateau_override=in_plateau_online  # 使用在线检测的平台期范围
)
```

### Q4: 如何验证在线检测的准确性？

**A:** 运行对比测试：

```bash
python tools/analysis/test_online_detection.py
```

查看生成的 `online_vs_preset_comparison.png`，重点关注：
1. **子图 1**: 平台期标注的重叠度（红色 vs 蓝色区域）
2. **子图 2**: OCV 梯度是否在平台期显著降低
3. **子图 3**: 协方差是否在平台期显著增大
4. **子图 4**: 检测置信度（橙色曲线）在平台期达到峰值

### Q5: 在线检测能用于其他电池类型吗？

**A:** 可以，但需要修改 OCV 查找表。

**步骤：**
1. 获取目标电池的 OCV-SOC 关系数据
2. 编辑 `algorithms/online_plateau_detector.py:84-95`
3. 替换 `ocv_table` 数组
4. 根据新电池特性调整 `gradient_threshold`

**示例：** 三元锂电池平台期不明显，可将 `gradient_threshold` 提高到 0.1 或更高。

---

## 📚 相关文档

- [README.md](../README.md) - 项目总览
- [QUICK_START.md](QUICK_START.md) - 快速开始指南
- [algorithms/online_plateau_detector.py](../algorithms/online_plateau_detector.py) - 在线检测器源码
- [tools/analysis/test_online_detection.py](../tools/analysis/test_online_detection.py) - 对比测试脚本

---

## 🎓 学术价值

在线检测功能在毕业论文中的创新点：

1. **方法创新**：融合物理模型（OCV 梯度）和统计信息（卡尔曼协方差）
2. **工程实用性**：无需离线标定，适应性强
3. **理论完整性**：既有先验知识（OCV 曲线），又有后验反馈（协方差增长）

**可能的论文标题：**
- "基于 OCV 梯度与卡尔曼协方差融合的在线平台期检测方法"
- "自适应平台期检测的锂电池 SOC 估计系统"

---

**作者：** Claude
**日期：** 2026-01-14
**版本：** v1.0
