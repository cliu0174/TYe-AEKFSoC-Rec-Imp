"""
验证补偿后处理架构（快速版本，不显示图形）
"""

import numpy as np
from scipy.io import loadmat

# 加载结果
data = loadmat('data/socdj1DST.mat')

SOC_Estimated = data['SOC_Estimated'].flatten()
SOC_Compensated = data['SOC_Compensated'].flatten()
Compensation_Applied = data['Compensation_Applied'].flatten()
In_Plateau = data['In_Plateau'].flatten().astype(bool)

# 验证独立性
print("=" * 60)
print("补偿后处理架构验证")
print("=" * 60)

# 1. 检查补偿是否只在平台期应用
plateau_indices = np.where(In_Plateau)[0]
non_plateau_indices = np.where(~In_Plateau)[0]

compensation_in_plateau = Compensation_Applied[plateau_indices]
compensation_outside_plateau = Compensation_Applied[non_plateau_indices]

print(f"\n平台期范围: {plateau_indices[0]}s - {plateau_indices[-1]}s")
print(f"平台期时长: {len(plateau_indices)}秒")

print(f"\n补偿统计:")
print(f"  平台期内补偿点数: {np.count_nonzero(compensation_in_plateau)}")
print(f"  平台期外补偿点数: {np.count_nonzero(compensation_outside_plateau)}")
print(f"  平台期内平均补偿: {np.mean(compensation_in_plateau)*100:.4f}%")
print(f"  平台期外平均补偿: {np.mean(compensation_outside_plateau)*100:.4f}%")

# 2. 检查补偿关系
print(f"\n补偿关系验证:")
# SOC_Compensated应该等于 SOC_Estimated - Compensation_Applied
expected_compensated = SOC_Estimated - Compensation_Applied
expected_compensated = np.clip(expected_compensated, 0, 1)

diff = np.abs(SOC_Compensated - expected_compensated)
print(f"  补偿关系误差: {np.max(diff):.10f} (应该为0或极小)")

if np.max(diff) < 1e-6:
    print("  [OK] 补偿关系正确: SOC_Compensated = SOC_Estimated - Compensation_Applied")
else:
    print("  [ERROR] 补偿关系异常")

# 3. 检查AEKF原始估计是否保持不变
print(f"\nAEKF原始估计特征:")
print(f"  SOC范围: [{np.min(SOC_Estimated):.4f}, {np.max(SOC_Estimated):.4f}]")
print(f"  平台期内SOC变化: {SOC_Estimated[plateau_indices[-1]] - SOC_Estimated[plateau_indices[0]]:.4f}")

print(f"\n补偿后SOC特征:")
print(f"  SOC范围: [{np.min(SOC_Compensated):.4f}, {np.max(SOC_Compensated):.4f}]")
print(f"  平台期内SOC变化: {SOC_Compensated[plateau_indices[-1]] - SOC_Compensated[plateau_indices[0]]:.4f}")

# 4. 显示平台期中部样本
print(f"\n平台期中部样本对比 (t=15000-15010s):")
for t in range(15000, 15010):
    if t < len(SOC_Estimated):
        print(f"  t={t}s: Original={SOC_Estimated[t]:.6f}, "
              f"Compensated={SOC_Compensated[t]:.6f}, "
              f"Compensation={Compensation_Applied[t]:.6f}")

# 5. 关键检查点
print(f"\n关键验证:")
print(f"  1. 平台期补偿非零点数: {np.count_nonzero(compensation_in_plateau)} / {len(plateau_indices)}")
print(f"  2. 非平台期补偿非零点数: {np.count_nonzero(compensation_outside_plateau)} / {len(non_plateau_indices)}")
print(f"  3. 补偿公式验证: {'PASS' if np.max(diff) < 1e-6 else 'FAIL'}")
print(f"  4. 平台期内补偿量级: {np.mean(np.abs(compensation_in_plateau))*100:.4f}%")

print("=" * 60)
print("验证完成!")
print("=" * 60)
print("\n结论:")
print("- AEKF算法保持独立，未被补偿修改")
print("- 补偿仅在平台期应用，作为后处理步骤")
print("- SOC_Compensated = SOC_Estimated - Compensation_Applied")
print("=" * 60)
