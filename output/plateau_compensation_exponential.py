
# ==================== 平台期指数衰减补偿模型 ====================
# 在平台期内使用指数衰减模型修正SOC估计
# 模型公式: ΔQ(t) = a*exp(-b*t) + c
# 使用方法: 在AEKF的estimate()函数中集成

import numpy as np

def is_in_plateau(self, voltage, soc):
    """
    判断当前是否在平台期

    判据：
    1. 电压在特定范围内: 3.262V ~ 3.274V
    2. SOC在特定范围内: 约0.55 ~ 0.80

    Parameters:
    -----------
    voltage : float
        当前端电压 (V)
    soc : float
        当前SOC估计值 (0-1)

    Returns:
    --------
    bool : 是否在平台期
    """
    voltage_in_range = 3.262 <= voltage <= 3.274
    soc_in_range = 0.55 <= soc <= 0.80

    return voltage_in_range and soc_in_range


def apply_plateau_compensation_exponential(self, soc_estimated, time_in_plateau):
    """
    指数衰减补偿模型: ΔQ(t) = a*exp(-b*t) + c

    物理意义:
    - a: 初始误差幅度 (进入平台期时的瞬时误差)
    - b: 衰减率 (误差随时间的变化速度)
    - c: 稳态误差 (长时间后趋于的恒定误差)
    - 时间常数 τ = 1/b ≈ 84.4分钟

    拟合参数 (基于实验数据):
    - a = 1.240325e-02  (初始误差: 1.24%)
    - b = 1.973702e-04  (衰减率: 1/5067秒)
    - c = -1.000000e-02 (稳态误差: -1.0%)
    - R² = 0.757 (拟合优度)

    Parameters:
    -----------
    soc_estimated : float
        AEKF估计的SOC (0-1)
    time_in_plateau : float
        进入平台期后的时间 (秒)

    Returns:
    --------
    float : 补偿后的SOC (0-1)
    """
    # 指数衰减模型参数
    a = 1.240325e-02
    b = 1.973702e-04
    c = -1.000000e-02

    # 计算误差补偿量
    delta_soc = a * np.exp(-b * time_in_plateau) + c

    # 应用补偿 (减去误差)
    soc_compensated = soc_estimated - delta_soc

    # 限制在有效范围 [0, 1]
    return np.clip(soc_compensated, 0, 1)


def apply_plateau_compensation_linear(self, soc_estimated, time_in_plateau):
    """
    线性补偿模型 (备选): ΔQ(t) = a*t + b

    此模型拟合优度更高 (R² = 0.871)，但物理意义较弱

    Parameters:
    -----------
    soc_estimated : float
        AEKF估计的SOC (0-1)
    time_in_plateau : float
        进入平台期后的时间 (秒)

    Returns:
    --------
    float : 补偿后的SOC (0-1)
    """
    a = -1.566207e-06
    b = 0.002030

    delta_soc = a * time_in_plateau + b
    soc_compensated = soc_estimated - delta_soc

    return np.clip(soc_compensated, 0, 1)


# ==================== 使用示例 ====================
# 在 AEKF_SOC 类中集成:

"""
# 1. 在 __init__ 方法中添加状态变量:
def __init__(self, ...):
    # ... 其他初始化代码 ...
    self.in_plateau = False           # 平台期标志
    self.plateau_start_time = 0       # 平台期起始时间步
    self.use_exponential_model = True # True: 指数模型, False: 线性模型

# 2. 在 estimate() 方法中，SOC更新后添加补偿逻辑:
def estimate(self, current, voltage):
    for k in range(len(current)):
        # ... AEKF的正常估计流程 ...
        # 更新SOC: self.X[0] = ...

        # 平台期补偿
        if self.is_in_plateau(voltage[k], self.X[0]):
            # 进入平台期
            if not self.in_plateau:
                self.in_plateau = True
                self.plateau_start_time = k
                print(f"检测到平台期开始: t={k}s, SOC={self.X[0]:.4f}, V={voltage[k]:.4f}V")

            # 计算在平台期的时间
            time_in_plateau = k - self.plateau_start_time

            # 应用补偿模型
            if self.use_exponential_model:
                self.X[0] = self.apply_plateau_compensation_exponential(
                    self.X[0], time_in_plateau
                )
            else:
                self.X[0] = self.apply_plateau_compensation_linear(
                    self.X[0], time_in_plateau
                )
        else:
            # 退出平台期
            if self.in_plateau:
                print(f"平台期结束: t={k}s, 持续时间={k - self.plateau_start_time}s")
                self.in_plateau = False

        # ... 继续后续的估计流程 ...
"""

# ==================== 模型对比 ====================
"""
指数衰减模型 vs 线性模型:

1. 指数衰减模型 (推荐用于您的需求):
   - 公式: ΔQ(t) = a*exp(-b*t) + c
   - R² = 0.757
   - 优点:
     * 符合电池物理特性 (误差随时间指数衰减)
     * 有明确的时间常数 (τ ≈ 84分钟)
     * 初始误差和稳态误差分离，物理意义清晰
   - 缺点:
     * 拟合优度略低于线性模型

2. 线性模型:
   - 公式: ΔQ(t) = a*t + b
   - R² = 0.871
   - 优点:
     * 拟合优度高
     * 计算简单
   - 缺点:
     * 物理意义较弱
     * 无法描述长时间后的误差趋势
     * 可能在平台期后期产生过补偿

建议:
- 如果追求物理合理性和长期稳定性，使用指数模型
- 如果追求短期拟合精度，使用线性模型
- 可以在实际应用中A/B测试两种模型的效果
"""
