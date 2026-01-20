"""
验证调整后的补偿值是否全部为正
"""

import numpy as np
from scipy.io import loadmat

# 加载结果
data = loadmat('data/socdj1DST.mat')

Compensation_Applied = data['Compensation_Applied'].flatten()
In_Plateau = data['In_Plateau'].flatten().astype(bool)

# 获取平台期内的补偿值
plateau_compensation = Compensation_Applied[In_Plateau]

print("=" * 60)
print("调整后的补偿值验证")
print("=" * 60)

print(f"\n补偿统计:")
print(f"  平台期补偿点数: {len(plateau_compensation)}")
print(f"  最小补偿值: {np.min(plateau_compensation):.6f}")
print(f"  最大补偿值: {np.max(plateau_compensation):.6f}")
print(f"  平均补偿值: {np.mean(plateau_compensation):.6f}")
print(f"  负补偿点数: {np.sum(plateau_compensation < 0)}")

# 显示关键时间点的补偿值
plateau_indices = np.where(In_Plateau)[0]
plateau_start_idx = plateau_indices[0]

print(f"\n关键时间点补偿值:")
time_points = [0, 2000, 4000, 6000, 6671]
for t in time_points:
    idx = plateau_start_idx + t
    if idx < len(Compensation_Applied):
        comp_val = Compensation_Applied[idx]
        print(f"  t = {t}s: ΔQ = {comp_val:.6f} ({comp_val*100:.4f}%)")

print(f"\n结论:")
if np.all(plateau_compensation >= 0):
    print("  ✓ 所有补偿值均为正值或零")
    print("  ✓ 补偿曲线成功调整")
else:
    print("  ✗ 仍存在负补偿值")
    print(f"  负值数量: {np.sum(plateau_compensation < 0)}")

print("=" * 60)

# 计算理论值对比
print("\n理论计算验证:")
a = 1.240325e-02
b = 1.973702e-04
c = -4.000000e-03

for t in time_points:
    theoretical = a * np.exp(-b * t) + c
    print(f"  t = {t}s: ΔQ_theory = {theoretical:.6f} ({theoretical*100:.4f}%)")

print("=" * 60)
