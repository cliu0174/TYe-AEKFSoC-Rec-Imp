# 🎯 AEKF参数优化 - 快速指南

## 📦 安装依赖

```bash
pip install optuna
```

或者：

```bash
pip install -r requirements.txt
```

---

## ⚡ 快速开始

### 1️⃣ 运行优化（默认100次试验，约5-8分钟）

```bash
python optimize_parameters.py
```

### 2️⃣ 查看结果

优化完成后，检查输出目录 `output/optimization/`：

- 📄 `optimization_results.txt` - 文本结果摘要
- 📊 `optimization_analysis.png` - 6张可视化分析图
- 💻 `optimized_parameters.py` - 可直接复制的最优参数代码

### 3️⃣ 应用最优参数

1. 打开 `output/optimization/optimized_parameters.py`
2. 复制其中的代码
3. 打开 `algorithms/aekf_soc_estimation.py`
4. 找到第34-40行，替换为最优参数
5. 运行 `python main.py` 验证效果

---

## 🎛️ 自定义选项

### 快速测试（50次试验，约2-4分钟）

```bash
python optimize_parameters.py --trials 50
```

### 精细优化（200次试验，约10-17分钟）

```bash
python optimize_parameters.py --trials 200
```

### 自定义输出目录

```bash
python optimize_parameters.py --output my_results
```

---

## 📊 预期效果

优化后预期提升：

| 指标 | 优化前 | 优化后（预期） | 改善 |
|------|--------|--------------|------|
| **RMSE** | 0.005639 | 0.0035-0.0040 | ⬇️ 30-40% |
| **NIS** | ~1.2 | ~1.0 | ✅ 更一致 |
| **K增益** | 0.045 | >0.05 | ✅ 不退化 |
| **鲁棒性** | 一般 | 更强 | ✅ 收敛更快 |

---

## 🔧 优化的参数

| 参数 | 物理意义 | 当前值 | 搜索范围 |
|------|---------|-------|---------|
| **σ_V** | 电压测量噪声标准差 | 20 mV | 2-200 mV |
| **σ_SOC** | SOC过程噪声标准差 | 0.63% | 0.06-6.3% |
| **σ_R** | 极化电压过程噪声标准差 | 14 mV | 1.4-140 mV |

---

## 🎓 优化目标函数

```
J = RMSE + 0.2·|NIS-1| + 5·I(K̄<0.01) + 0.5·RMSE_robust
```

包含4个指标：

1. ✅ **RMSE**：SOC估计精度（对CC reference）
2. ✅ **NIS**：统计一致性（归一化创新平方）
3. ✅ **K增益**：防止滤波器退化为库仑计
4. ✅ **鲁棒性**：初值误差、容量误差等场景

---

## 📖 详细文档

完整使用指南请查看：[docs/PARAMETER_OPTIMIZATION_GUIDE.md](docs/PARAMETER_OPTIMIZATION_GUIDE.md)

包含：
- 详细的安装和使用说明
- 结果解读指南
- 高级定制选项
- 常见问题解答

---

## 💡 提示

1. **首次运行**：建议使用默认100次试验
2. **观察输出**：留意控制台的实时进度和评估信息
3. **对比验证**：优化后运行 `python main.py` 对比效果
4. **多次尝试**：如果结果不满意，可以调整权重后重新优化

---

## ❓ 快速问答

**Q: 优化需要多长时间？**
A: 笔记本RTX2050约5-8分钟（100次试验）

**Q: 优化会修改原代码吗？**
A: 不会！只生成新参数代码，需要手动应用

**Q: 如何知道优化是否成功？**
A: 查看控制台输出的"RMSE改善"百分比，通常应该有20-40%的提升

**Q: 可以中途停止吗？**
A: 可以按 `Ctrl+C` 停止，但不会保存结果

---

**祝你优化成功！** 🚀

有问题请查看详细文档或提交Issue。
