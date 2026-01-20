"""
测试在线平台期检测功能
======================
对比离线预设检测和在线实时检测的结果

使用方法:
    python tools/analysis/test_online_detection.py

输出:
    - 终端显示检测统计对比
    - online_vs_preset_comparison.png: 可视化对比图
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../'))

import numpy as np
import matplotlib.pyplot as plt

from algorithms.aekf_soc_estimation import AEKF_SOC
from algorithms.preset_plateau_detector import PresetPlateauDetector
from utils.data_loader import load_dst_data


def main():
    print("=" * 70)
    print("在线平台期检测 vs 离线预设检测 对比测试")
    print("=" * 70)

    # 1. 加载数据
    print("\n[1/4] 加载DST测试数据...")
    data = load_dst_data()
    Measured_Voltage = data['voltage']
    Measured_Current = data['current']
    Measured_SOC = data['soc']
    print(f"  数据长度: {len(Measured_Voltage)} 秒")

    # 2. 运行AEKF（启用在线检测）
    print("\n[2/4] 运行AEKF（启用在线平台期检测）...")
    aekf_online = AEKF_SOC(
        parameter_identifier='FFRLS',
        enable_online_detection=True  # 启用在线检测
    )
    results_online = aekf_online.estimate(Measured_Current, Measured_Voltage)
    SOC_Estimated = results_online['SOC_Estimated']
    plateau_detection = results_online.get('plateau_detection', [])

    if not plateau_detection:
        print("  错误: 未获取到在线检测结果")
        return

    # 提取在线检测结果
    in_plateau_online = np.array([r['in_plateau'] for r in plateau_detection])
    gradients = np.array([r['gradient'] for r in plateau_detection])
    covariances = np.array([r['covariance'] for r in plateau_detection])
    confidences = np.array([r['confidence'] for r in plateau_detection])

    # 统计在线检测的平台期
    if np.any(in_plateau_online):
        plateau_indices = np.where(in_plateau_online)[0]
        online_start = plateau_indices[0]
        online_end = plateau_indices[-1]
        online_duration = len(plateau_indices)
        print(f"\n  在线检测平台期:")
        print(f"    起始时间: {online_start} 秒")
        print(f"    结束时间: {online_end} 秒")
        print(f"    持续时间: {online_duration} 秒")
    else:
        print("\n  警告: 在线检测未识别到平台期")
        online_start = online_end = online_duration = 0

    # 3. 离线预设检测（用于对比）
    print("\n[3/4] 加载离线预设平台期检测结果...")
    preset_detector = PresetPlateauDetector.from_config('config/plateau_ranges.yaml')

    # 为每个时间步判断是否在平台期
    in_plateau_preset = []
    for t in range(1, len(SOC_Estimated) + 1):
        preset_detector.update(t)
        in_plateau_preset.append(preset_detector.is_in_plateau())
    in_plateau_preset = np.array(in_plateau_preset)

    if np.any(in_plateau_preset):
        plateau_indices_preset = np.where(in_plateau_preset)[0]
        preset_start = plateau_indices_preset[0]
        preset_end = plateau_indices_preset[-1]
        preset_duration = len(plateau_indices_preset)
        print(f"\n  离线预设平台期:")
        print(f"    起始时间: {preset_start} 秒")
        print(f"    结束时间: {preset_end} 秒")
        print(f"    持续时间: {preset_duration} 秒")
    else:
        print("\n  警告: 离线预设未配置平台期")
        preset_start = preset_end = preset_duration = 0

    # 4. 对比分析
    print("\n[4/4] 对比分析...")
    if online_duration > 0 and preset_duration > 0:
        start_diff = abs(online_start - preset_start)
        end_diff = abs(online_end - preset_end)
        duration_diff = abs(online_duration - preset_duration)

        print(f"\n  差异分析:")
        print(f"    起始时间差: {start_diff} 秒")
        print(f"    结束时间差: {end_diff} 秒")
        print(f"    持续时间差: {duration_diff} 秒")
        print(f"    持续时间相对差: {duration_diff / preset_duration * 100:.2f}%")

        # 计算重叠区域
        overlap_start = max(online_start, preset_start)
        overlap_end = min(online_end, preset_end)
        if overlap_end > overlap_start:
            overlap_duration = overlap_end - overlap_start
            overlap_ratio = overlap_duration / max(online_duration, preset_duration)
            print(f"    重叠区域: {overlap_duration} 秒 ({overlap_ratio * 100:.1f}%)")
        else:
            print(f"    警告: 两种检测方法没有重叠区域")

    # 5. 可视化对比
    print("\n[5/5] 生成可视化对比图...")
    fig = plt.figure(figsize=(16, 12))

    # 子图1: SOC估计轨迹 + 平台期标注
    ax1 = plt.subplot(4, 1, 1)
    ax1.plot(Measured_SOC * 100, label='Coulomb Counting', linewidth=1.5, alpha=0.7)
    ax1.plot(SOC_Estimated * 100, label='AEKF Estimated', linewidth=1.5)

    # 标注在线检测的平台期
    if online_duration > 0:
        ax1.axvspan(online_start, online_end, alpha=0.2, color='red',
                   label=f'Online Detection ({online_start}-{online_end}s)')

    # 标注预设平台期
    if preset_duration > 0:
        ax1.axvspan(preset_start, preset_end, alpha=0.15, color='blue',
                   label=f'Preset Detection ({preset_start}-{preset_end}s)')

    ax1.set_ylabel('SOC (%)', fontsize=12)
    ax1.set_title('SOC Estimation with Plateau Period Detection Comparison', fontsize=14, fontweight='bold')
    ax1.legend(loc='best')
    ax1.grid(True, alpha=0.3)

    # 子图2: OCV 梯度 (dOCV/dSOC)
    ax2 = plt.subplot(4, 1, 2, sharex=ax1)
    ax2.plot(gradients, label='OCV Gradient', color='green', linewidth=1)
    ax2.axhline(aekf_online.online_detector.gradient_threshold,
               color='r', linestyle='--', linewidth=1.5,
               label=f'Threshold = {aekf_online.online_detector.gradient_threshold} V/SOC')
    ax2.set_ylabel('dOCV/dSOC (V)', fontsize=12)
    ax2.set_title('OCV Gradient (Primary Criterion)', fontsize=12, fontweight='bold')
    ax2.legend(loc='best')
    ax2.grid(True, alpha=0.3)
    ax2.set_yscale('log')

    # 子图3: 卡尔曼协方差 P[0,0]
    ax3 = plt.subplot(4, 1, 3, sharex=ax1)
    ax3.plot(covariances, label='Covariance P[0,0]', color='purple', linewidth=1)
    if aekf_online.online_detector.baseline_covariance is not None:
        baseline = aekf_online.online_detector.baseline_covariance
        factor = aekf_online.online_detector.covariance_factor
        ax3.axhline(baseline, color='gray', linestyle=':', linewidth=1,
                   label=f'Baseline = {baseline:.2e}')
        ax3.axhline(baseline * factor, color='r', linestyle='--', linewidth=1.5,
                   label=f'Threshold = {baseline * factor:.2e}')
    ax3.set_ylabel('Covariance', fontsize=12)
    ax3.set_title('Kalman Filter Covariance (Secondary Criterion)', fontsize=12, fontweight='bold')
    ax3.legend(loc='best')
    ax3.grid(True, alpha=0.3)
    ax3.set_yscale('log')

    # 子图4: 检测结果对比
    ax4 = plt.subplot(4, 1, 4, sharex=ax1)
    ax4.fill_between(range(len(in_plateau_online)), 0, in_plateau_online.astype(float),
                     alpha=0.3, color='red', label='Online Detection', step='post')
    ax4.fill_between(range(len(in_plateau_preset)), 0, in_plateau_preset.astype(float) * 0.8,
                     alpha=0.3, color='blue', label='Preset Detection', step='post')
    ax4.plot(confidences, label='Detection Confidence', color='orange', linewidth=1, alpha=0.7)
    ax4.set_ylabel('Detection Status', fontsize=12)
    ax4.set_xlabel('Time (s)', fontsize=12)
    ax4.set_title('Plateau Detection Results Comparison', fontsize=12, fontweight='bold')
    ax4.set_ylim([-0.1, 1.1])
    ax4.legend(loc='best')
    ax4.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('online_vs_preset_comparison.png', dpi=300, bbox_inches='tight')
    print("  对比图已保存: online_vs_preset_comparison.png")

    print("\n" + "=" * 70)
    print("测试完成！")
    print("=" * 70)


if __name__ == '__main__':
    main()
