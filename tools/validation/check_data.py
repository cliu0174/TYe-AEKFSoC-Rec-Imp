"""
检查保存的数据结构
"""

import numpy as np
from scipy.io import loadmat

# 加载结果
data = loadmat('data/socdj1DST.mat')

print("=" * 60)
print("数据文件内容检查")
print("=" * 60)

print("\n文件中的变量:")
for key in data.keys():
    if not key.startswith('__'):
        value = data[key]
        print(f"  {key}: shape={value.shape}, dtype={value.dtype}")

print("\nSOC_Estimated:")
SOC_Estimated = data['SOC_Estimated'].flatten()
print(f"  长度: {len(SOC_Estimated)}")
print(f"  范围: [{np.min(SOC_Estimated):.4f}, {np.max(SOC_Estimated):.4f}]")
print(f"  前5个值: {SOC_Estimated[:5]}")

print("\nSOC_Compensated:")
SOC_Compensated = data['SOC_Compensated'].flatten()
print(f"  长度: {len(SOC_Compensated)}")
print(f"  范围: [{np.min(SOC_Compensated):.4f}, {np.max(SOC_Compensated):.4f}]")
print(f"  前5个值: {SOC_Compensated[:5]}")

print("\nCompensation_Applied:")
Compensation_Applied = data['Compensation_Applied'].flatten()
print(f"  长度: {len(Compensation_Applied)}")
print(f"  非零点数: {np.count_nonzero(Compensation_Applied)}")
print(f"  范围: [{np.min(Compensation_Applied):.6f}, {np.max(Compensation_Applied):.6f}]")
print(f"  前5个值: {Compensation_Applied[:5]}")

print("\nIn_Plateau:")
In_Plateau = data['In_Plateau'].flatten()
print(f"  长度: {len(In_Plateau)}")
print(f"  数据类型: {In_Plateau.dtype}")
print(f"  唯一值: {np.unique(In_Plateau)}")
print(f"  True的数量: {np.sum(In_Plateau > 0)}")
print(f"  前20个值: {In_Plateau[:20]}")

# 找到补偿非零的位置
nonzero_comp = np.where(Compensation_Applied != 0)[0]
if len(nonzero_comp) > 0:
    print(f"\n补偿非零的位置:")
    print(f"  起始: {nonzero_comp[0]}")
    print(f"  结束: {nonzero_comp[-1]}")
    print(f"  数量: {len(nonzero_comp)}")

print("=" * 60)
