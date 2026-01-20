"""
DST工况周期分析与平台期检测 - 改进版
==========================================
改进平台期检测逻辑：考虑前一个周期的变化率
当周期i的变化率较小时，将周期i-1也纳入平台期
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat
import sys
import os

# 添加父目录到路径以导入原始模块
sys.path.insert(0, os.path.dirname(__file__))
from analyze_dst_cycles import (
    load_data,
    identify_current_states,
    compress_states,
    extract_pattern_sequence,
    pattern_to_signature,
    simple_pattern_detection,
    merge_adjacent_cycles,
    extract_cycle_features,
    visualize_pattern_division_simple,
    visualize_pattern_cycles,
    visualize_mid_stage_plateau,
    visualize_plateau_on_all_curves
)

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


def detect_mid_stage_plateau_improved(feature_values, relaxed_threshold_percentile=60):
    """
    改进的中期平台检测
    使用放宽的阈值（60-80百分位）

    改进点：
    计算的gradient代表的是从周期i-1到周期i的变化率
    当gradient[i]较小时，说明周期i-1和周期i之间变化很小
    因此应该将周期i-1也纳入平台期
    """
    slopes = np.gradient(feature_values)
    slopes_abs = np.abs(slopes)
    threshold = np.percentile(slopes_abs, relaxed_threshold_percentile)

    # 原始mask: slopes_abs[i] < threshold 表示周期i-1到i的变化小
    plateau_mask_raw = slopes_abs < threshold

    return plateau_mask_raw, slopes, threshold


def find_longest_plateau_in_middle_improved(plateau_mask, cycle_start_times, total_duration):
    """
    改进的平台期查找算法

    关键改进：
    - plateau_mask[i] = True 表示周期(i-1)→(i)的变化率小
    - 因此应该将周期i-1和周期i都纳入平台期
    - 当首次遇到plateau_mask[i]=True时，平台期应该从i-1开始
    """
    start_25_percent = total_duration * 0.25
    end_75_percent = total_duration * 0.75

    plateau_regions = []
    in_plateau = False
    start_idx = 0

    for i, (is_plateau, start_time) in enumerate(zip(plateau_mask, cycle_start_times)):
        # 跳过25%之前的周期
        if start_time < start_25_percent:
            continue
        # 超过75%时停止
        if start_time > end_75_percent:
            break

        if is_plateau and not in_plateau:
            # 进入平台期
            # 关键改进：plateau_mask[i]=True 表示(i-1)→(i)变化小
            # 因此平台期应该从周期i-1开始（如果i-1存在且在有效范围内）
            if i > 0 and cycle_start_times[i-1] >= start_25_percent:
                start_idx = i - 1  # ← 关键改进：从前一个周期开始
            else:
                start_idx = i
            in_plateau = True

        elif not is_plateau and in_plateau:
            # 离开平台期
            # 平台期范围：[start_idx, i)，即不包括当前周期i
            if i - start_idx >= 2:  # 至少2个周期
                plateau_regions.append((start_idx, i))
            in_plateau = False

    # 处理结尾情况
    if in_plateau:
        # 找到最后一个在75%范围内的周期
        last_idx = len(plateau_mask)
        for i in range(len(plateau_mask) - 1, start_idx, -1):
            if cycle_start_times[i] <= end_75_percent:
                last_idx = i + 1
                break

        if last_idx - start_idx >= 2:
            plateau_regions.append((start_idx, last_idx))

    # 返回最长的平台期
    if len(plateau_regions) > 0:
        longest = max(plateau_regions, key=lambda x: x[1] - x[0])
        return [longest]
    else:
        return []


def compare_detection_methods(voltage, features, plateau_regions_old, plateau_regions_new):
    """
    对比原始方法和改进方法的平台期检测结果
    """
    print("\n" + "="*70)
    print("平台期检测方法对比")
    print("="*70)

    print("\n[原始方法]:")
    if len(plateau_regions_old) > 0:
        for i, (start_idx, end_idx) in enumerate(plateau_regions_old, 1):
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]
            duration = end_time - start_time
            num_cycles = end_idx - start_idx

            print(f"  平台期#{i}:")
            print(f"    周期索引: {start_idx} ~ {end_idx-1} (共{num_cycles}个周期)")
            print(f"    时间范围: {start_time:.0f}s ~ {end_time:.0f}s")
            print(f"    持续时长: {duration:.0f}秒")
    else:
        print("  未检测到平台期")

    print("\n[改进方法]:")
    if len(plateau_regions_new) > 0:
        for i, (start_idx, end_idx) in enumerate(plateau_regions_new, 1):
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]
            duration = end_time - start_time
            num_cycles = end_idx - start_idx

            print(f"  平台期#{i}:")
            print(f"    周期索引: {start_idx} ~ {end_idx-1} (共{num_cycles}个周期)")
            print(f"    时间范围: {start_time:.0f}s ~ {end_time:.0f}s")
            print(f"    持续时长: {duration:.0f}秒")
    else:
        print("  未检测到平台期")

    print("\n[差异分析]:")
    if len(plateau_regions_old) > 0 and len(plateau_regions_new) > 0:
        old_start, old_end = plateau_regions_old[0]
        new_start, new_end = plateau_regions_new[0]

        print(f"  起始周期索引: {old_start} → {new_start} (改进方法{'' if new_start <= old_start else '未'}提前)")
        print(f"  结束周期索引: {old_end-1} → {new_end-1} (改进方法{'' if new_end >= old_end else '未'}延后)")
        print(f"  周期数变化: {old_end-old_start} → {new_end-new_start} (增加{(new_end-new_start)-(old_end-old_start)}个)")

        old_time_start = features['cycle_start_time'][old_start]
        new_time_start = features['cycle_start_time'][new_start]
        time_diff = old_time_start - new_time_start

        if time_diff > 0:
            print(f"  时间提前: {time_diff:.0f}秒")
            print(f"  → 改进方法将平台期起点提前了{time_diff:.0f}秒")

    print("="*70)


def visualize_comparison(voltage, current, soc, features,
                         plateau_regions_old, plateau_regions_new):
    """
    可视化对比原始方法和改进方法
    """
    fig, axes = plt.subplots(3, 1, figsize=(18, 10))
    time = np.arange(len(voltage))

    # 子图1: 电压曲线对比
    ax1 = axes[0]
    ax1.plot(time, voltage, linewidth=1, color='#2E86AB', alpha=0.8, label='Voltage')

    # 标记原始方法的平台期（红色边框）
    if len(plateau_regions_old) > 0:
        for start_idx, end_idx in plateau_regions_old:
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]
            ax1.axvspan(start_time, end_time, color='red', alpha=0.2,
                       label='原始方法' if start_idx == plateau_regions_old[0][0] else '')

    # 标记改进方法的平台期（绿色边框）
    if len(plateau_regions_new) > 0:
        for start_idx, end_idx in plateau_regions_new:
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]
            ax1.axvspan(start_time, end_time, color='green', alpha=0.2,
                       label='改进方法' if start_idx == plateau_regions_new[0][0] else '')

    ax1.set_ylabel('电压 [V]', fontsize=12, fontweight='bold')
    ax1.set_xlabel('时间 [s]', fontsize=12, fontweight='bold')
    ax1.set_title('平台期检测对比 - 电压曲线', fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=11, loc='upper right')

    # 子图2: 电流曲线对比
    ax2 = axes[1]
    ax2.plot(time, current, linewidth=1, color='#A23B72', alpha=0.8, label='Current')

    if len(plateau_regions_old) > 0:
        for start_idx, end_idx in plateau_regions_old:
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]
            ax2.axvspan(start_time, end_time, color='red', alpha=0.2,
                       label='原始方法' if start_idx == plateau_regions_old[0][0] else '')

    if len(plateau_regions_new) > 0:
        for start_idx, end_idx in plateau_regions_new:
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]
            ax2.axvspan(start_time, end_time, color='green', alpha=0.2,
                       label='改进方法' if start_idx == plateau_regions_new[0][0] else '')

    ax2.set_ylabel('电流 [A]', fontsize=12, fontweight='bold')
    ax2.set_xlabel('时间 [s]', fontsize=12, fontweight='bold')
    ax2.set_title('平台期检测对比 - 电流曲线', fontsize=14, fontweight='bold')
    ax2.grid(True, alpha=0.3)
    ax2.axhline(y=0, color='k', linestyle='-', linewidth=1)
    ax2.legend(fontsize=11, loc='upper right')

    # 子图3: SOC曲线对比
    ax3 = axes[2]
    ax3.plot(time, soc, linewidth=1, color='#16A085', alpha=0.8, label='SOC')

    if len(plateau_regions_old) > 0:
        for start_idx, end_idx in plateau_regions_old:
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]
            ax3.axvspan(start_time, end_time, color='red', alpha=0.2,
                       label='原始方法' if start_idx == plateau_regions_old[0][0] else '')

    if len(plateau_regions_new) > 0:
        for start_idx, end_idx in plateau_regions_new:
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]
            ax3.axvspan(start_time, end_time, color='green', alpha=0.2,
                       label='改进方法' if start_idx == plateau_regions_new[0][0] else '')

    ax3.set_ylabel('SOC', fontsize=12, fontweight='bold')
    ax3.set_xlabel('时间 [s]', fontsize=12, fontweight='bold')
    ax3.set_title('平台期检测对比 - SOC曲线', fontsize=14, fontweight='bold')
    ax3.grid(True, alpha=0.3)
    ax3.legend(fontsize=11, loc='upper right')

    plt.tight_layout()
    return fig


def main():
    """主函数 - 对比原始方法和改进方法"""
    print("=" * 70)
    print("DST工况平台期检测 - 方法对比")
    print("=" * 70)

    # 1. 加载数据
    print("\n[1/6] 加载数据...")
    voltage, current, soc = load_data()
    print(f"数据长度: {len(current)} 秒")
    total_duration = len(current)

    # 2-6. 执行原有的周期识别流程
    print("\n[2/6] 识别充放电模式...")
    states = identify_current_states(current, rest_threshold=0.05)
    compressed = compress_states(states)
    pattern_full = extract_pattern_sequence(compressed, min_duration=10)

    print("\n[3/6] 寻找重复模式...")
    pattern_sig, cycle_starts = simple_pattern_detection(pattern_full, window_size=8)
    merged_starts = merge_adjacent_cycles(cycle_starts)
    print(f"  识别到 {len(merged_starts)} 个合并周期")

    print("\n[4/6] 提取周期特征...")
    features = extract_cycle_features(voltage, current, pattern_full, merged_starts)

    # 7. 使用两种方法检测平台期
    print("\n[5/6] 平台期检测...")

    # 原始方法
    from analyze_dst_cycles import detect_mid_stage_plateau, find_longest_plateau_in_middle

    plateau_regions_old = []
    for percentile in [60, 70, 80]:
        plateau_mask_old, slopes_old, threshold_old = detect_mid_stage_plateau(
            features['mean_voltage'],
            relaxed_threshold_percentile=percentile
        )
        plateau_regions_old = find_longest_plateau_in_middle(
            plateau_mask_old,
            features['cycle_start_time'],
            total_duration
        )
        if len(plateau_regions_old) > 0:
            print(f"  原始方法 (阈值{percentile}%): 找到平台期")
            break

    # 改进方法
    plateau_regions_new = []
    for percentile in [60, 70, 80]:
        plateau_mask_new, slopes_new, threshold_new = detect_mid_stage_plateau_improved(
            features['mean_voltage'],
            relaxed_threshold_percentile=percentile
        )
        plateau_regions_new = find_longest_plateau_in_middle_improved(
            plateau_mask_new,
            features['cycle_start_time'],
            total_duration
        )
        if len(plateau_regions_new) > 0:
            print(f"  改进方法 (阈值{percentile}%): 找到平台期")
            break

    # 8. 对比结果
    print("\n[6/6] 对比分析...")
    compare_detection_methods(voltage, features, plateau_regions_old, plateau_regions_new)

    # 9. 可视化对比
    print("\n生成对比图表...")
    fig_comparison = visualize_comparison(voltage, current, soc, features,
                                          plateau_regions_old, plateau_regions_new)
    fig_comparison.savefig('output/plateau_detection_comparison.png', dpi=300, bbox_inches='tight')
    print("  保存图片: output/plateau_detection_comparison.png")
    plt.close()

    # 10. 生成改进方法的详细可视化
    print("\n生成改进方法的详细可视化...")
    fig_improved = visualize_plateau_on_all_curves(voltage, current, soc, features, plateau_regions_new)
    fig_improved.savefig('output/plateau_improved_method.png', dpi=300, bbox_inches='tight')
    print("  保存图片: output/plateau_improved_method.png")
    plt.close()

    print("\n" + "=" * 70)
    print("分析完成！")
    print("=" * 70)

    print("\n[关键改进]:")
    print("原始方法:")
    print("  - plateau_mask[i]=True → 将周期i纳入平台期")
    print("  - 问题：忽略了周期i-1")
    print("\n改进方法:")
    print("  - plateau_mask[i]=True 表示周期(i-1)→(i)变化小")
    print("  - 解决：将周期i-1和i都纳入平台期")
    print("  - 结果：平台期起点提前一个周期，更符合肉眼观察")


if __name__ == '__main__':
    main()
