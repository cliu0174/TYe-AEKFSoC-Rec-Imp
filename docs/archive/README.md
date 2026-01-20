# MATLAB to Python 转换项目

电动汽车动力电池SOC估计算法 - Python实现版本

## 项目简介

本项目将原MATLAB代码的电池SOC（State of Charge，荷电状态）估计算法完整转换为Python实现，包括：

- **AEKF（自适应扩展卡尔曼滤波）** SOC估计算法
- **FFRLS（快速遗忘递推最小二乘）** 参数辨识算法（一阶/二阶RC模型）
- **ARSR（自适应平方根）** 参数辨识算法（一阶/二阶RC模型）
- **离线参数辨识** 模型测试

## 文件结构

```
MATLAB_to_Python/
├── aekf_soc_estimation.py          # AEKF SOC估计主算法
├── ffrls_function.py                # FFRLS参数辨识（二阶RC）
├── ffrls_function_one_order.py      # FFRLS参数辨识（一阶RC）
├── arsr_function.py                 # ARSR参数辨识（二阶RC）
├── arsr_function_one_order.py       # ARSR参数辨识（一阶RC）
├── offline_model_test.py            # 离线参数模型测试
├── utils.py                         # 工具函数（数据加载、可视化、评估）
├── main.py                          # 主程序入口
├── requirements.txt                 # Python依赖包
└── README.md                        # 本文档
```

## 环境要求

- Python >= 3.7
- NumPy >= 1.21.0
- SciPy >= 1.7.0
- Matplotlib >= 3.4.0

## 安装

1. 克隆或下载本项目

2. 安装依赖包：

```bash
pip install -r requirements.txt
```

## 使用方法

### 方法1：使用主程序

直接运行主程序，会自动加载数据并执行完整的SOC估计流程：

```bash
python main.py
```

**主程序功能**：
- 加载实验数据（电压、电流）
- 初始化AEKF估计器
- 执行SOC估计
- 性能评估（RMSE、MSE、MAE、MAPE、R²）
- 生成可视化图表

**输出结果**：
- `soc_estimation_results.png` - SOC估计对比图和误差图
- `voltage_estimation_results.png` - 端电压估计对比图和误差图

### 方法2：使用代码库

在自己的Python脚本中导入模块使用：

```python
import numpy as np
from aekf_soc_estimation import AEKF_SOC
from utils import evaluate_performance

# 准备数据
Current = np.array([...])  # 电流数据
Voltage = np.array([...])  # 电压数据

# 创建AEKF估计器（可选择FFRLS或ARSR参数辨识算法）
aekf = AEKF_SOC(parameter_identifier='FFRLS')

# 执行估计
results = aekf.estimate(Current, Voltage)

# 获取结果
SOC_Estimated = results['SOC_Estimated']
Vt_Estimated = results['Vt_Estimated']
Vt_Error = results['Vt_Error']

# 性能评估
performance = evaluate_performance(SOC_true, SOC_Estimated)
```

## 核心算法说明

### 1. AEKF（自适应扩展卡尔曼滤波）

**文件**: `aekf_soc_estimation.py`

**功能**：
- 基于二阶RC等效电路模型
- 实时估计SOC和内部状态（V1, V2）
- 自适应调整过程噪声协方差Q
- 支持选择FFRLS或ARSR参数辨识算法

**状态向量**：X = [SOC, V1, V2]

**主要参数**：
- 初始SOC: 0.96
- 采样时间: 1秒
- 额定容量: 230Ah

### 2. FFRLS（快速遗忘递推最小二乘）

**文件**:
- `ffrls_function.py` - 二阶RC模型
- `ffrls_function_one_order.py` - 一阶RC模型

**功能**：
- 在线辨识电池等效电路参数（R0, R1, R2, C1, C2）
- 自适应遗忘因子λ
- 基于OCV-SOC查找表

**优点**：
- 计算效率高
- 对参数变化敏感
- 适合实时应用

### 3. ARSR（自适应平方根）

**文件**:
- `arsr_function.py` - 二阶RC模型
- `arsr_function_one_order.py` - 一阶RC模型

**功能**：
- 在线辨识电池等效电路参数
- 使用平方根矩阵提高数值稳定性
- 自适应遗忘因子

**优点**：
- 数值稳定性好
- 适合长时间运行

### 4. 离线参数辨识

**文件**: `offline_model_test.py`

**功能**：
- 使用预先拟合的参数多项式
- 模型测试和验证
- 性能评估

## 数据格式

程序支持MATLAB .mat格式的数据文件。数据文件应包含：

- **电压数据** (`ludj1DST.mat`): 单体电芯端电压，单位V
- **电流数据** (`lidj1DST.mat`): 电池包电流，单位A

数据会自动进行以下处理：
- 电流换算：`Current = lidj1DST * 100/112`（从电池包到单体）
- 长度裁剪：默认27374个数据点
- SOC计算：基于库伦计数法

## 性能指标

程序会自动计算以下性能指标：

- **RMSE** (均方根误差)
- **MSE** (均方误差)
- **MAE** (平均绝对误差)
- **MAPE** (平均绝对百分比误差)
- **Max Error** (最大误差)
- **R²** (决定系数)

## 可视化功能

`utils.py` 提供了丰富的可视化函数：

- `plot_soc_comparison()` - SOC对比图
- `plot_soc_error()` - SOC误差图
- `plot_voltage_comparison()` - 端电压对比图
- `plot_voltage_error()` - 端电压误差图

## 与MATLAB版本的差异

1. **语法转换**：
   - MATLAB的矩阵操作 → NumPy数组操作
   - MATLAB的persistent变量 → Python类的实例变量
   - MATLAB的polyfit/polyval → numpy.polyfit/polyval

2. **面向对象设计**：
   - Python版本使用类封装算法
   - 更好的代码复用性
   - 更清晰的状态管理

3. **数据加载**：
   - 使用scipy.io.loadmat加载.mat文件
   - 支持CSV等其他格式（可扩展）

4. **可视化**：
   - 使用Matplotlib替代MATLAB绘图
   - 支持图片保存和自定义样式

## 常见问题

### Q1: 如何加载自己的数据？

修改`main.py`中的`load_data()`函数，或直接传入NumPy数组：

```python
# 从CSV加载
import pandas as pd
df = pd.read_csv('your_data.csv')
Current = df['current'].values
Voltage = df['voltage'].values

# 使用
aekf = AEKF_SOC()
results = aekf.estimate(Current, Voltage)
```

### Q2: 如何切换参数辨识算法？

在创建AEKF对象时指定：

```python
# 使用FFRLS（默认）
aekf = AEKF_SOC(parameter_identifier='FFRLS')

# 使用ARSR
aekf = AEKF_SOC(parameter_identifier='ARSR')
```

### Q3: 如何调整初始参数？

修改类的初始化参数：

```python
aekf = AEKF_SOC()
aekf.SOC_Init = 0.8  # 修改初始SOC
aekf.Q_x = np.diag([1e-4, 1e-3, 1e-3])  # 修改过程噪声协方差
```

### Q4: 数据长度不匹配怎么办？

确保电流和电压数组长度一致，程序会自动处理SOC数组长度：

```python
assert len(Current) == len(Voltage), "电流和电压数组长度必须一致"
```

## 扩展功能

### 一阶RC模型

如果只需要一阶RC模型，可以使用：

```python
from ffrls_function_one_order import FFRLS_OneOrder

ffrls = FFRLS_OneOrder()
params = ffrls.identify(Vol, Cur, Step)  # 返回[R0, R1, C1, lamda]
```

### 离线参数测试

使用预先拟合的参数进行模型测试：

```python
from offline_model_test import OfflineModelTest

tester = OfflineModelTest()
results = tester.test(Current, Measured_Voltage)
performance = tester.evaluate(results['Vt_Estimated'], Measured_Voltage)
tester.plot_results(results['Vt_Estimated'], Measured_Voltage)
```

## 引用

如果本代码对您的研究有帮助，请引用原始论文或注明代码来源。

## 许可证

本项目仅供学术研究使用。

## 联系方式

如有问题或建议，请通过GitHub Issues反馈。

---

**注意**：本项目是MATLAB代码的直接转换，保留了原有算法的逻辑和参数设置。如需优化或修改算法，请参考相关学术文献。
