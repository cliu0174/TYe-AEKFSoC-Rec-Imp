# 快速开始指南

## 🚀 5分钟上手

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行主程序

**方式一：使用离线预设平台期（默认）**

```bash
python main.py
```

**方式二：使用在线平台期检测** ⭐ **新功能**

```bash
python main.py --online-detection
```

这会自动执行：
- ✅ 加载DST测试数据
- ✅ 运行AEKF SOC估计
- ✅ 检测/识别平台期（在线或离线）
- ✅ 应用平台期补偿
- ✅ 性能评估
- ✅ 生成对比图表

### 3. 查看结果

**生成的文件：**
- `soc_estimation_results.png` - SOC对比图（4个子图）
- `voltage_estimation_results.png` - 电压对比图
- `data/socdj1DST.mat` - 估计结果数据

**终端输出：**
```
[5/6] 性能评估...
  原始AEKF: RMSE=0.005639
  补偿后AEKF: RMSE=0.004504
  RMSE改善: 20.1%
```

---

## 🎛️ 配置补偿策略

编辑 `config/compensation_config.yaml`：

```yaml
# 选择补偿策略
compensation_strategy: 'exponential'  # 可选: 'none', 'linear', 'exponential'
```

**三种策略对比：**

| 策略 | 特点 | RMSE改善 | 适用场景 |
|-----|------|---------|---------|
| `none` | 原始AEKF | 0% | Baseline对比 |
| `linear` | 线性模型 | ~18% | 短期精度优先 |
| `exponential` | 指数衰减 | ~20% | 物理意义强（推荐）|

修改后重新运行 `python main.py` 即可看到不同策略的效果。

---

## 🔍 分析工具

### 查看DST工况周期分析

```bash
python tools/analysis/analyze_dst_cycles.py
```

输出：
- `output/pattern_division_simple.png` - 周期划分示意图
- `output/mid_stage_plateau.png` - 平台期检测详细分析
- `output/plateau_on_all_curves.png` - 平台期标识图

### 对比补偿策略

```bash
python tools/analysis/compare_compensation_strategies.py
```

输出：
- 不同策略的性能对比表
- 误差分析图表

### 测试在线平台期检测 ⭐ **新增**

```bash
python tools/analysis/test_online_detection.py
```

输出：
- `online_vs_preset_comparison.png` - 在线检测 vs 离线预设对比图
  - SOC估计轨迹 + 平台期标注
  - OCV梯度变化
  - 卡尔曼协方差变化
  - 检测结果对比
- 终端显示检测统计和差异分析

### 快速验证补偿效果

```bash
python tools/validation/verify_compensation_quick.py
```

输出：
- 补偿统计信息
- 关键验证结果
- 一致性检查

---

## 📊 主要输出图表说明

### SOC估计结果图 (soc_estimation_results.png)

**4个子图：**
1. **左上**: SOC对比 - 库伦计数 vs AEKF原始 vs AEKF+补偿
2. **右上**: SOC误差对比 - 原始误差 vs 补偿后误差
3. **左下**: 平台期局部放大 - 清晰显示补偿效果
4. **右下**: 补偿值曲线 - 应用的补偿量随时间变化

**黄色区域** = 平台期（补偿生效区域）

### 电压估计结果图 (voltage_estimation_results.png)

**2个子图：**
1. **左**: 端电压对比 - 测量值 vs 估计值
2. **右**: 电压误差曲线

---

## ⚙️ 常用配置

### 修改平台期范围

编辑 `config/plateau_ranges.yaml`：

```yaml
plateau_ranges:
- start: 11964      # 起始时间（秒）
  end: 19517        # 结束时间（秒）
  duration: 7553    # 持续时长（秒）
```

### 更换数据文件

编辑 `utils/data_loader.py` 第17-18行：

```python
def load_dst_data(voltage_file='你的电压文件.mat',
                  current_file='你的电流文件.mat',
                  ...):
```

---

## 📈 性能指标解读

运行后会显示性能评估：

```
原始AEKF性能:
  RMSE:       0.005639
  MAE:        0.004406
  MAPE:       1.21%
  R2:         0.999515

补偿后AEKF性能:
  RMSE:       0.004504
  MAE:        0.003457
  MAPE:       1.02%
  R2:         0.999690
```

**指标说明：**
- **RMSE** (均方根误差): 越小越好，主要评估指标
- **MAE** (平均绝对误差): 越小越好，直观误差
- **MAPE** (平均绝对百分比误差): 相对误差
- **R²** (决定系数): 越接近1越好，拟合优度

---

## 🛠️ 故障排除

### 问题1: 找不到数据文件

**错误**：`FileNotFoundError: ...`

**解决**：
1. 确保数据文件在正确位置：`../AFFRLS-AEKF/`
2. 或修改 `utils/data_loader.py` 中的路径
3. 或使用模拟数据（程序会自动生成）

### 问题2: 补偿未生效

**症状**：原始和补偿后性能相同

**检查**：
1. 确认 `config/compensation_config.yaml` 中策略不是 `'none'`
2. 确认 `plateau_detection.enabled: true`
3. 运行验证脚本：`python tools/validation/check_data.py`

### 问题3: 中文乱码

**解决**：
```python
# 在 utils/visualization.py 顶部添加
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False
```

或使用系统支持的中文字体。

---

## 📚 进阶使用

### 自定义补偿模型

1. 在 `config/compensation_config.yaml` 添加新模型参数
2. 在 `algorithms/soc_compensation.py` 的 `_calculate_compensation()` 添加计算逻辑
3. 更新策略选项

### 集成到BMS系统

关键接口：

```python
from algorithms.aekf_soc_estimation import AEKF_SOC
from algorithms.soc_compensation import SOCCompensationProcessor

# 初始化
aekf = AEKF_SOC(parameter_identifier='FFRLS')
compensator = SOCCompensationProcessor('config/compensation_config.yaml')

# 实时估计（每秒调用）
results = aekf.estimate(current_array, voltage_array)
soc_raw = results['SOC_Estimated'][-1]  # 最新估计值

# 应用补偿
comp_result = compensator.apply_compensation(
    np.array([soc_raw]),
    time_array=np.array([current_time])
)
soc_final = comp_result['soc_compensated'][0]
```

---

## 🔗 更多资源

- 📖 **完整文档**: 查看 `README.md`
- 🔧 **工具脚本**: `tools/` 目录
- 📊 **技术文档**: `docs/archive/` 目录
- 💬 **问题反馈**: 提交Issue

---

**祝使用愉快！** 🎉
