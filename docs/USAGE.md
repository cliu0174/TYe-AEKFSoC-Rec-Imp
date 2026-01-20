# 使用说明

## 当前状态

MATLAB代码已成功转换为Python，但需要注意以下事项：

### ⚠️ 重要提示

1. **需要真实数据**: 算法需要使用真实的电池测试数据（.mat文件）才能正常工作
2. **模拟数据问题**: 简单的随机模拟数据会导致参数辨识失败，因为：
   - 缺乏真实的电池特性（OCV-SOC关系）
   - 参数辨识算法对数据质量敏感
   - 需要合理的初始条件和数据范围

### ✅ 正确使用方法

#### 方法1：使用MATLAB数据文件

确保你有以下数据文件：
- `lidj1DST.mat` - 电流数据
- `ludj1DST.mat` - 电压数据

然后修改 `main.py` 中的文件路径：

```python
def load_data(voltage_file='../AFFRLS-AEKF/ludj1DST.mat',
              current_file='../AFFRLS-AEKF/lidj1DST.mat',
              length=27374):
    ...
```

运行：
```bash
python main.py
```

#### 方法2：使用自己的数据

如果你有CSV格式的数据，可以这样加载：

```python
import pandas as pd
import numpy as np
from aekf_soc_estimation import AEKF_SOC

# 加载数据
df = pd.read_csv('your_battery_data.csv')
Measured_Current = df['current'].values  # 单位：A
Measured_Voltage = df['voltage'].values  # 单位：V

# 确保数据质量
# 1. 电压应该在合理范围内（例如 2.5V - 4.2V）
# 2. 电流数据应该是连续的
# 3. 数据长度应该足够长（建议 > 1000 个点）

# 创建估计器
aekf = AEKF_SOC(parameter_identifier='FFRLS')

# 执行估计
results = aekf.estimate(Measured_Current, Measured_Voltage)

# 获取结果
SOC_Estimated = results['SOC_Estimated']
Vt_Estimated = results['Vt_Estimated']
```

## 算法参数说明

### 可调参数

在 [aekf_soc_estimation.py](aekf_soc_estimation.py:14-25) 中：

```python
self.SOC_Init = 0.96      # 初始SOC（0-1）
self.DeltaT = 1           # 采样时间（秒）
self.Qn_rated = 230 * 3600 / 112  # 额定容量
self.R_x = 4e-4           # 测量噪声协方差
self.P_x = np.array([     # 状态估计误差协方差
    [4e-5, 0, 0],
    [0, 2e-4, 0],
    [0, 0, 2e-4]
])
self.Q_x = np.array([     # 过程噪声协方差
    [4e-5, 0, 0],
    [0, 2e-4, 0],
    [0, 0, 2e-4]
])
```

### OCV-SOC曲线

在 [aekf_soc_estimation.py](aekf_soc_estimation.py:33-35) 中定义了OCV-SOC查找表：

```python
self.ocv_lut = np.array([2.789261, 3.20478, 3.242465, ...])
self.soc_lut = np.arange(0, 1.1, 0.1)
```

**如果你的电池不同，需要修改这个查找表！**

## 数据要求

### 电流数据
- 单位：安培(A)
- 正值表示放电，负值表示充电（根据你的传感器定义）
- 采样频率：建议1Hz或更高
- 数据应该连续，无大幅跳变

### 电压数据
- 单位：伏特(V)
- 应该是单体电芯端电压
- 范围：通常 2.5V ~ 4.2V (锂电池)
- 与电流数据同步采样

## 故障排除

### 问题1：估计结果为NaN

**可能原因**：
1. 输入数据质量差（含NaN、Inf或不合理值）
2. 初始参数不合适
3. OCV-SOC曲线与实际电池不匹配

**解决方法**：
1. 检查输入数据
```python
print(f"Current range: {Measured_Current.min():.2f} ~ {Measured_Current.max():.2f} A")
print(f"Voltage range: {Measured_Voltage.min():.2f} ~ {Measured_Voltage.max():.2f} V")
print(f"Contains NaN: {np.any(np.isnan(Measured_Current)) or np.any(np.isnan(Measured_Voltage))}")
```

2. 调整初始协方差矩阵（增大P_x和Q_x的值）

3. 使用适合你电池的OCV-SOC曲线

### 问题2：估计精度低

**可能原因**：
1. 参数辨识算法选择不当
2. 噪声协方差设置不合理
3. 采样频率过低

**解决方法**：
1. 尝试切换算法
```python
# 使用ARSR替代FFRLS
aekf = AEKF_SOC(parameter_identifier='ARSR')
```

2. 调整噪声协方差

3. 增加数据采样频率

### 问题3：编码错误

如果遇到 `UnicodeEncodeError`，请在脚本开头添加：

```python
# -*- coding: utf-8 -*-
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

## 已知限制

1. **数值稳定性**: 某些极端情况下可能出现数值不稳定
2. **实时性**: Python版本比MATLAB慢约2-3倍
3. **内存**: 长时间序列数据会消耗较多内存

## 下一步改进

如需提高代码质量，建议：

1. 添加更多数值保护和边界检查
2. 实现自适应参数调整
3. 添加数据预处理和平滑
4. 优化性能（使用Numba/Cython加速）
5. 添加更多可视化功能

## 联系支持

如有问题，请检查：
1. 数据格式是否正确
2. 参数设置是否合理
3. Python环境和依赖包版本

建议先使用原MATLAB代码验证数据质量，然后再使用Python版本。
