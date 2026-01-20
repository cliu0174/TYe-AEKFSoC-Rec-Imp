
# ==================== 平台期补偿模型 ====================
# 在平台期内使用以下补偿模型修正SOC估计
# 使用方法: 在AEKF的estimate()函数中，判断是否进入平台期，
#          如果是，则在更新SOC后应用补偿

def is_in_plateau(self, voltage, soc):
    """
    判断当前是否在平台期

    判据：
    1. 电压在特定范围内: 3.262V ~ 3.274V
    2. SOC在特定范围内: 约0.60 ~ 0.75
    """
    voltage_in_range = 3.262 <= voltage <= 3.274
    soc_in_range = 0.55 <= soc <= 0.80

    return voltage_in_range and soc_in_range


def apply_plateau_compensation_linear(self, soc_estimated, time_in_plateau):
    """
    线性补偿模型: ΔQ(t) = a*t + b

    参数:
        soc_estimated: AEKF估计的SOC
        time_in_plateau: 进入平台期后的时间（秒）

    返回:
        补偿后的SOC
    """
    a = -1.566207e-06
    b = 0.002030

    delta_soc = a * time_in_plateau + b
    soc_compensated = soc_estimated - delta_soc  # 减去误差

    return np.clip(soc_compensated, 0, 1)

# 使用示例（在AEKF_SOC.estimate()中集成）:
#
# # 在__init__中添加:
# self.in_plateau = False
# self.plateau_start_time = 0
#
# # 在estimate()中，SOC更新后添加:
# if self.is_in_plateau(voltage, self.X[0]):
#     if not self.in_plateau:
#         self.in_plateau = True
#         self.plateau_start_time = k
#
#     time_in_plateau = k - self.plateau_start_time
#     # 根据最佳模型选择对应的补偿函数
#     self.X[0] = self.apply_plateau_compensation(self.X[0], time_in_plateau)
# else:
#     self.in_plateau = False
