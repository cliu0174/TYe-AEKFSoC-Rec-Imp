"""
验证补偿后处理架构
===================
检查AEKF原始估计和补偿后的SOC是否独立
"""

import numpy as np
import matplotlib.pyplot as plt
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

# 4. 可视化对比
plt.figure(figsize=(15, 8))

# 子图1: 完整曲线
plt.subplot(2, 2, 1)
plt.plot(SOC_Estimated * 100, linewidth=2, label='AEKF Original', alpha=0.8)
plt.plot(SOC_Compensated * 100, linewidth=2, label='AEKF + Compensation', alpha=0.8, linestyle='--')
plt.axvspan(plateau_indices[0], plateau_indices[-1], alpha=0.2, color='yellow', label='Plateau Period')
plt.ylabel('SOC [%]', fontweight='bold')
plt.xlabel('Time [s]', fontweight='bold')
plt.legend()
plt.grid(True, alpha=0.3)
plt.title('Complete SOC Comparison')

# 子图2: 平台期放大
plt.subplot(2, 2, 2)
margin = 1000
zoom_start = max(0, plateau_indices[0] - margin)
zoom_end = min(len(SOC_Estimated), plateau_indices[-1] + margin)
time_zoom = np.arange(zoom_start, zoom_end)

plt.plot(time_zoom, SOC_Estimated[zoom_start:zoom_end] * 100, linewidth=2, label='AEKF Original', alpha=0.8)
plt.plot(time_zoom, SOC_Compensated[zoom_start:zoom_end] * 100, linewidth=2, label='AEKF + Compensation', alpha=0.8, linestyle='--')
plt.axvspan(plateau_indices[0], plateau_indices[-1], alpha=0.2, color='yellow', label='Plateau Period')
plt.ylabel('SOC [%]', fontweight='bold')
plt.xlabel('Time [s]', fontweight='bold')
plt.legend()
plt.grid(True, alpha=0.3)
plt.title('Plateau Period Zoom-in')

# 子图3: 补偿值
plt.subplot(2, 2, 3)
plt.plot(Compensation_Applied * 100, linewidth=2, color='green', alpha=0.8)
plt.axvspan(plateau_indices[0], plateau_indices[-1], alpha=0.2, color='yellow', label='Plateau Period')
plt.ylabel('Compensation [%]', fontweight='bold')
plt.xlabel('Time [s]', fontweight='bold')
plt.legend()
plt.grid(True, alpha=0.3)
plt.title('Applied Compensation')

# 子图4: SOC差异
plt.subplot(2, 2, 4)
soc_diff = (SOC_Estimated - SOC_Compensated) * 100
plt.plot(soc_diff, linewidth=2, color='purple', alpha=0.8)
plt.axvspan(plateau_indices[0], plateau_indices[-1], alpha=0.2, color='yellow', label='Plateau Period')
plt.ylabel('SOC Difference [%]', fontweight='bold')
plt.xlabel('Time [s]', fontweight='bold')
plt.legend()
plt.grid(True, alpha=0.3)
plt.title('Original - Compensated')

plt.tight_layout()
plt.savefig('output/compensation_verification.png', dpi=300)
print(f"\n验证图已保存: output/compensation_verification.png")
plt.show()

print("=" * 60)
print("验证完成!")
print("=" * 60)
