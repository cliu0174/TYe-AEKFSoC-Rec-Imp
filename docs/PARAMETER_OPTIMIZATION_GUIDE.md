# AEKF参数优化使用指南

## 📋 目录

- [简介](#简介)
- [快速开始](#快速开始)
- [安装依赖](#安装依赖)
- [运行优化](#运行优化)
- [理解结果](#理解结果)
- [应用最优参数](#应用最优参数)
- [高级选项](#高级选项)
- [常见问题](#常见问题)

---

## 🎯 简介

本参数优化工具使用**Optuna（贝叶斯优化）**自动搜索AEKF算法的最优噪声协方差参数。

### 优化的参数

| 参数 | 物理意义 | 代码中的位置 |
|------|---------|-------------|
| **σ_V** | 电压测量噪声标准差 | `R_x = σ_V²` |
| **σ_SOC** | SOC过程噪声标准差 | `Q_x[0,0] = σ_SOC²` |
| **σ_R** | 极化电压过程噪声标准差 | `Q_x[1,1] = Q_x[2,2] = σ_R²` |

### 优化目标

```
J = w1·RMSE_normal + w2·|NIS-1| + w3·I(K̄<K_min) + w4·RMSE_robust
```

其中：
- **RMSE_normal**：正常工况的RMSE（对CC reference）
- **NIS**：归一化创新平方（统计一致性指标）
- **K̄**：卡尔曼增益平均值（防止退化为CC）
- **RMSE_robust**：鲁棒性验证集的RMSE（初值误差等场景）

---

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

这会安装以下新增依赖：
- `optuna>=3.0.0`：贝叶斯优化框架
- `pyyaml>=5.3.0`：配置文件解析（已有）

### 2. 运行优化（默认100次试验）

```bash
python optimize_parameters.py
```

### 3. 查看结果

优化完成后，会在 `output/optimization/` 目录生成：
- `optimization_results.txt`：文本结果
- `optimization_analysis.png`：可视化分析图
- `optimized_parameters.py`：最优参数代码

---

## 📦 安装依赖

### 方法1：使用pip（推荐）

```bash
pip install -r requirements.txt
```

### 方法2：手动安装

```bash
pip install optuna>=3.0.0
```

### 验证安装

```bash
python -c "import optuna; print(f'Optuna版本: {optuna.__version__}')"
```

---

## ▶️ 运行优化

### 基础用法

```bash
python optimize_parameters.py
```

**默认设置**：
- 试验次数：100
- 输出目录：`output/optimization/`

### 自定义试验次数

```bash
# 快速测试（50次）
python optimize_parameters.py --trials 50

# 精细优化（200次）
python optimize_parameters.py --trials 200
```

### 自定义输出目录

```bash
python optimize_parameters.py --output my_optimization_results
```

### 组合选项

```bash
python optimize_parameters.py --trials 150 --output output/exp1
```

---

## 📊 理解结果

### 1. 控制台输出

优化过程中会显示：

```
==============================================================
AEKF 参数优化程序
==============================================================
试验次数: 100
输出目录: output/optimization

[1/5] 加载数据...
  数据长度: 27374 秒

[2/5] 开始参数优化（共 100 次试验）...
  当前参数: σ_V=20.00mV, σ_SOC=0.63%, σ_R=14.00mV

  评估当前参数...
  [评估] σ_V=20.00mV, σ_SOC=0.63%, σ_R=14.00mV
    RMSE_normal: 0.005639
    NIS: 1.234 (惩罚: 0.234)
    K_mean: 0.0456 (退化: False)
    RMSE_robust: 0.008123
    目标函数 J: 0.006956

  当前参数目标函数值: J = 0.006956

[Progress Bar] 100%|████████████████| 100/100 [05:23<00:00, 3.23s/trial]

[3/5] 分析优化结果...

============================================================
优化完成！
============================================================

最优参数:
  σ_V:   15.34 mV
  σ_SOC: 0.42 %
  σ_R:   18.56 mV

对应的协方差矩阵值:
  R_x = 2.352356e-04
  Q[0,0] = 1.764000e-05
  Q[1,1] = Q[2,2] = 3.444736e-04

目标函数值:
  当前: J = 0.006956
  最优: J = 0.005234
  改善: 24.76%

详细指标（最优参数）:
  RMSE_normal:  0.003987
  NIS:          1.034
  K_mean:       0.0523
  RMSE_robust:  0.006234
  是否退化:     False

详细指标（当前参数）:
  RMSE_normal:  0.005639
  NIS:          1.234
  K_mean:       0.0456
  RMSE_robust:  0.008123
  是否退化:     False

RMSE改善: 29.31%
```

### 2. 文本结果文件

`output/optimization/optimization_results.txt` 包含：
- 最优参数值
- 协方差矩阵值
- 性能改善百分比

### 3. 可视化分析图

`output/optimization/optimization_analysis.png` 包含6个子图：

1. **优化历史**：目标函数值随试验次数的变化
2. **σ_V 参数分布**：不同 σ_V 值对应的目标函数值
3. **σ_SOC 参数分布**：不同 σ_SOC 值对应的目标函数值
4. **σ_R 参数分布**：不同 σ_R 值对应的目标函数值
5. **RMSE 对比**：当前参数 vs 最优参数
6. **多指标雷达图**：综合性能对比

### 4. 最优参数代码

`output/optimization/optimized_parameters.py` 包含可直接复制的代码：

```python
# ============================================================
# AEKF 最优噪声参数（优化后）
# ============================================================
# 优化时间: 2026-01-20 10:30:45
# 优化方法: Optuna (Bayesian Optimization)
# 试验次数: 100
# ============================================================

# 测量噪声协方差（方差）
self.R_x = 2.352356e-04  # σ_V = 15.34 mV

# 过程噪声协方差矩阵（方差）
self.Q_x = np.array([
    [1.764000e-05, 0, 0],  # σ_SOC = 0.42 %
    [0, 3.444736e-04, 0],  # σ_R1 = 18.56 mV
    [0, 0, 3.444736e-04]   # σ_R2 = 18.56 mV
])

# ============================================================
# 性能改善:
#   RMSE: 0.005639 → 0.003987
#   改善率: 29.31%
# ============================================================
```

---

## 🔧 应用最优参数

### 方法1：手动复制（推荐）

1. 打开 `output/optimization/optimized_parameters.py`
2. 复制代码
3. 打开 `algorithms/aekf_soc_estimation.py`
4. 找到第34-40行（原始参数定义）：

```python
# 原始代码（第34-40行）
self.R_x = 4e-4  # 测量噪声协方差
self.P_x = np.array([[4e-5, 0, 0],
                     [0, 2e-4, 0],
                     [0, 0, 2e-4]])
self.Q_x = np.array([[4e-5, 0, 0],
                     [0, 2e-4, 0],
                     [0, 0, 2e-4]])
```

5. 替换为最优参数：

```python
# 优化后的代码
self.R_x = 2.352356e-04  # σ_V = 15.34 mV
self.P_x = np.array([[1.764000e-05, 0, 0],
                     [0, 3.444736e-04, 0],
                     [0, 0, 3.444736e-04]])
self.Q_x = np.array([[1.764000e-05, 0, 0],
                     [0, 3.444736e-04, 0],
                     [0, 0, 3.444736e-04]])
```

6. 运行主程序验证：

```bash
python main.py
```

### 方法2：创建配置文件（高级）

如果不想修改源代码，可以创建配置文件：

1. 在 `config/` 目录创建 `aekf_params.yaml`：

```yaml
# AEKF最优参数
noise_parameters:
  R_x: 2.352356e-04
  Q_x:
    - [1.764000e-05, 0, 0]
    - [0, 3.444736e-04, 0]
    - [0, 0, 3.444736e-04]
```

2. 修改 `aekf_soc_estimation.py` 加载配置（需要额外开发）

---

## ⚙️ 高级选项

### 1. 调整目标函数权重

编辑 `optimize_parameters.py` 第47-52行：

```python
# 目标函数权重
self.weights = {
    'rmse': 1.0,      # RMSE权重（增大→更注重精度）
    'nis': 0.2,       # NIS权重（增大→更注重统计一致性）
    'kalman': 5.0,    # 卡尔曼增益惩罚权重（增大→更防退化）
    'robust': 0.5     # 鲁棒性权重（增大→更注重鲁棒性）
}
```

**示例调整**：

- **注重精度**：`rmse=2.0, nis=0.1, kalman=3.0, robust=0.3`
- **注重鲁棒性**：`rmse=1.0, nis=0.2, kalman=5.0, robust=1.0`
- **注重理论一致性**：`rmse=1.0, nis=0.5, kalman=5.0, robust=0.3`

### 2. 调整搜索范围

编辑 `optimize_parameters.py` 第72-74行：

```python
# 当前搜索范围（围绕当前值的上下10倍）
sigma_v_mv = trial.suggest_float('sigma_v_mV', 2, 200, log=True)
sigma_soc_pct = trial.suggest_float('sigma_soc_percent', 0.06, 6.3, log=True)
sigma_r_mv = trial.suggest_float('sigma_r_mV', 1.4, 140, log=True)
```

**缩小搜索范围**（更快收敛）：
```python
sigma_v_mv = trial.suggest_float('sigma_v_mV', 10, 50, log=True)
sigma_soc_pct = trial.suggest_float('sigma_soc_percent', 0.3, 2.0, log=True)
sigma_r_mv = trial.suggest_float('sigma_r_mV', 7, 30, log=True)
```

### 3. 修改鲁棒性场景

编辑 `algorithms/parameter_optimizer.py` 第130-177行的 `create_robustness_scenarios()` 方法。

**当前场景**：
- 初值误差 ±20%
- 容量误差 ±5%
- 电流偏置 ±2A

**自定义场景**：
```python
# 增加更极端的场景
scenarios.append({
    'name': 'extreme_init',
    'description': '初值极端错误30%',
    'SOC_Init': max(0.0, base_config.get('SOC_Init', 0.96) - 0.30),
    'Qn_rated': base_config.get('Qn_rated', 230 * 3600 / 112),
    'I_bias': 0.0
})
```

---

## ❓ 常见问题

### Q1: 优化需要多长时间？

**答**：取决于试验次数和电脑性能：
- 笔记本（RTX2050）：约 3-5 秒/试验
- 100次试验：约 **5-8 分钟**
- 200次试验：约 **10-17 分钟**

**建议**：
- 快速测试：50次（2-4分钟）
- 正常优化：100次（5-8分钟）
- 精细优化：200次（10-17分钟）

### Q2: 优化后RMSE反而变差了？

**可能原因**：
1. **过拟合到训练数据**：降低 `robust` 权重
2. **目标函数权重不合理**：调整权重平衡
3. **搜索范围太大**：缩小搜索范围
4. **试验次数太少**：增加到200次

**解决方法**：
```bash
# 重新优化，调整权重
python optimize_parameters.py --trials 150
```

然后手动编辑权重，增大 `rmse` 权重。

### Q3: NIS指标是什么意思？

**答**：NIS（Normalized Innovation Squared）是卡尔曼滤波器的统计一致性指标。

- **NIS ≈ 1**：滤波器统计一致，R和Q设置合理 ✅
- **NIS >> 1**：滤波器过于自信，R太小或Q太大 ❌
- **NIS << 1**：滤波器不够自信，R太大或Q太小 ❌

**物理意义**：
- NIS衡量"创新序列（innovation）"是否符合预期的统计分布
- 如果NIS偏离1太多，说明噪声参数设置不合理

### Q4: 卡尔曼增益退化是什么？

**答**：当R太大时，卡尔曼滤波器会"不相信"测量值，卡尔曼增益K接近0，此时滤波器退化为库仑计（CC）。

**检测方法**：
- 计算 K̄（卡尔曼增益平均值）
- 如果 K̄ < 0.01，则判定为退化

**优化策略**：
- 增大 `kalman` 权重（如5.0 → 10.0）
- 这会惩罚退化现象

### Q5: 如何验证优化效果？

**方法1：运行主程序**
```bash
python main.py
```
对比优化前后的RMSE。

**方法2：对比可视化图**
查看 `output/optimization/optimization_analysis.png` 的第5个子图（RMSE对比）。

**方法3：鲁棒性测试**
运行工具脚本测试不同工况下的性能。

### Q6: 能用GPU加速吗？

**答**：当前实现是CPU版本，因为：
1. AEKF算法本身是串行的（时间步依赖）
2. 单次估计只需3-5秒，GPU收益不大

**如果想加速**：
- 增加CPU核心数（Optuna支持并行试验）
- 使用更快的CPU
- 减少试验次数

**未来改进**：
- 实现批量并行评估（需要重构AEKF代码）

### Q7: 优化参数后需要重新训练吗？

**答**：**不需要**。AEKF是无监督算法，参数直接用于估计，无需训练。

步骤：
1. 运行优化 → 得到最优参数
2. 替换代码 → 更新 `aekf_soc_estimation.py`
3. 运行主程序 → 验证效果

### Q8: 不同工况需要不同参数吗？

**答**：理论上，**噪声参数应该是固定的**（由硬件特性决定）。

**但实际中**：
- 不同电池、不同工况可能需要微调
- 建议：用多个工况数据联合优化

**解决方法**：
修改 `optimize_parameters.py`，加载多个数据集进行优化。

---

## 📚 参考资料

### 相关论文
1. Kalman Filter Consistency (Maybeck, 1979)
2. Innovation-based Adaptive Kalman Filter (Mohamed & Schwarz, 1999)
3. Optuna: A Next-generation Hyperparameter Optimization Framework (Akiba et al., 2019)

### 代码结构
```
MATLAB_to_Python/
├── optimize_parameters.py           # 主优化程序
├── algorithms/
│   ├── parameter_optimizer.py       # 优化器核心模块
│   └── aekf_soc_estimation.py       # AEKF算法（被优化对象）
├── output/optimization/             # 优化结果输出目录
│   ├── optimization_results.txt     # 文本结果
│   ├── optimization_analysis.png    # 可视化分析
│   └── optimized_parameters.py      # 最优参数代码
└── docs/
    └── PARAMETER_OPTIMIZATION_GUIDE.md  # 本文档
```

---

## 🤝 反馈与改进

如有问题或建议，请：
1. 查看本文档的常见问题部分
2. 检查控制台输出的错误信息
3. 提交Issue到项目仓库

---

**最后更新**: 2026-01-20
**版本**: v1.0
