"""
DST工况周期分析与平台期检测
整合了基于模式的周期识别和中期平台期检测功能
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


# ==================== 数据加载 ====================

def load_data(voltage_file='data/ludj1DST.mat',
              current_file='data/lidj1DST.mat',
              soc_file='data/socdj1DST.mat',
              length=27374):
    """加载电压、电流和SOC数据"""
    voltage_data = loadmat(voltage_file)
    current_data = loadmat(current_file)

    voltage_key = [k for k in voltage_data.keys() if not k.startswith('__')][0]
    current_key = [k for k in current_data.keys() if not k.startswith('__')][0]

    voltage = voltage_data[voltage_key].flatten()[:length]
    current = current_data[current_key].flatten()[:length] * 100 / 112

    # 尝试加载SOC数据
    soc = None
    try:
        soc_data = loadmat(soc_file)
        soc_key = [k for k in soc_data.keys() if not k.startswith('__')][0]
        soc_raw = soc_data[soc_key].flatten()

        # SOC数据可能比voltage/current少1个点（AEKF从第2个点开始估计）
        if len(soc_raw) == length - 1:
            # 在开头补充初始SOC值（0.96）
            soc = np.concatenate([[0.96], soc_raw])
        else:
            soc = soc_raw[:length]

        print("  已加载SOC数据文件（AEKF估计结果）")
    except Exception as e:
        print(f"  警告: 未找到SOC数据文件 ({e})")
        print("  请先运行 main.py 生成SOC估计结果")
        print("  当前使用线性估计值作为替代")
        soc = np.linspace(1.0, 0.1, length)

    return voltage, current, soc


# ==================== 模式周期识别 ====================

def identify_current_states(current, rest_threshold=0.05):
    """
    将电流序列转换为状态序列

    状态定义:
    - 'C': Charge (充电, current < -rest_threshold)
    - 'D': Discharge (放电, current > rest_threshold)
    - 'R': Rest (静置, |current| <= rest_threshold)
    """
    states = []
    for i in current:
        if i > rest_threshold:
            states.append('D')
        elif i < -rest_threshold:
            states.append('C')
        else:
            states.append('R')
    return np.array(states)


def compress_states(states):
    """
    压缩状态序列，合并连续相同的状态
    返回: list of (state, duration, start_index)
    """
    if len(states) == 0:
        return []

    compressed = []
    current_state = states[0]
    count = 1
    start_idx = 0

    for i in range(1, len(states)):
        if states[i] == current_state:
            count += 1
        else:
            compressed.append((current_state, count, start_idx))
            current_state = states[i]
            start_idx = i
            count = 1

    compressed.append((current_state, count, start_idx))
    return compressed


def extract_pattern_sequence(compressed_states, min_duration=10):
    """
    提取模式序列（忽略很短的瞬态）
    只保留持续时间 >= min_duration 的状态段
    """
    pattern = []
    for state, duration, start_idx in compressed_states:
        if duration >= min_duration:
            pattern.append({
                'state': state,
                'duration': duration,
                'start': start_idx,
                'end': start_idx + duration
            })
    return pattern


def pattern_to_signature(pattern):
    """将模式转换为签名字符串"""
    signature = '-'.join([p['state'] for p in pattern])
    return signature


def simple_pattern_detection(pattern_full, window_size=8):
    """用滑动窗口寻找重复模式"""
    from collections import Counter

    signatures = [pattern_to_signature(pattern_full[i:i+window_size])
                  for i in range(len(pattern_full) - window_size + 1)]

    sig_counts = Counter(signatures)
    if len(sig_counts) == 0:
        return None, []

    most_common_sig, count = sig_counts.most_common(1)[0]

    cycle_starts = []
    for i, sig in enumerate(signatures):
        if sig == most_common_sig:
            cycle_starts.append(i)

    return most_common_sig, cycle_starts


def merge_adjacent_cycles(cycle_starts):
    """合并相邻的两个周期"""
    merged_starts = cycle_starts[::2]
    return merged_starts


# ==================== 特征提取 ====================

def extract_cycle_features(voltage, current, pattern_full, merged_starts):
    """提取每个合并周期的特征"""
    features = {
        'mean_voltage': [],
        'max_voltage': [],
        'min_voltage': [],
        'voltage_range': [],
        'cycle_start_time': [],
        'cycle_end_time': [],
        'cycle_duration': []
    }

    for i in range(len(merged_starts)):
        start_idx = merged_starts[i]

        if i < len(merged_starts) - 1:
            end_idx = merged_starts[i + 1]
        else:
            end_idx = len(pattern_full)

        if start_idx >= len(pattern_full):
            break

        start_time = pattern_full[start_idx]['start']

        if end_idx >= len(pattern_full):
            end_time = len(voltage)
        else:
            end_time = pattern_full[end_idx]['start']

        cycle_voltage = voltage[start_time:end_time]

        if len(cycle_voltage) > 0:
            features['mean_voltage'].append(np.mean(cycle_voltage))
            features['max_voltage'].append(np.max(cycle_voltage))
            features['min_voltage'].append(np.min(cycle_voltage))
            features['voltage_range'].append(np.max(cycle_voltage) - np.min(cycle_voltage))
            features['cycle_start_time'].append(start_time)
            features['cycle_end_time'].append(end_time)
            features['cycle_duration'].append(end_time - start_time)

    for key in features:
        features[key] = np.array(features[key])

    return features


# ==================== 平台期检测 ====================

def detect_mid_stage_plateau(feature_values, relaxed_threshold_percentile=60):
    """
    检测中期平台
    使用放宽的阈值（60-80百分位）
    """
    slopes = np.gradient(feature_values)
    slopes_abs = np.abs(slopes)
    threshold = np.percentile(slopes_abs, relaxed_threshold_percentile)
    plateau_mask = slopes_abs < threshold

    return plateau_mask, slopes, threshold


def find_longest_plateau_in_middle(plateau_mask, cycle_start_times, total_duration):
    """
    在中期（25%-75%时间范围）寻找最长的连续平台
    """
    start_25_percent = total_duration * 0.25
    end_75_percent = total_duration * 0.75

    plateau_regions = []
    in_plateau = False
    start_idx = 0

    for i, (is_plateau, start_time) in enumerate(zip(plateau_mask, cycle_start_times)):
        if start_time < start_25_percent:
            continue
        if start_time > end_75_percent:
            break

        if is_plateau and not in_plateau:
            start_idx = i
            in_plateau = True
        elif not is_plateau and in_plateau:
            if i - start_idx >= 2:
                plateau_regions.append((start_idx, i))
            in_plateau = False

    if in_plateau and len(plateau_mask) - start_idx >= 2:
        last_idx = len(plateau_mask)
        for i in range(len(plateau_mask) - 1, start_idx, -1):
            if cycle_start_times[i] <= end_75_percent:
                last_idx = i + 1
                break
        if last_idx - start_idx >= 2:
            plateau_regions.append((start_idx, last_idx))

    if len(plateau_regions) > 0:
        longest = max(plateau_regions, key=lambda x: x[1] - x[0])
        return [longest]
    else:
        return []


# ==================== 可视化 ====================

def visualize_pattern_cycles(current, voltage, pattern_full, cycle_starts):
    """可视化基于模式的周期划分"""
    fig, axes = plt.subplots(3, 1, figsize=(18, 10))

    time = np.arange(len(current))

    # 子图1: 电流曲线 + 循环边界
    ax1 = axes[0]
    ax1.plot(time, current, linewidth=0.8, color='#A23B72', alpha=0.7)

    for i, start_idx in enumerate(cycle_starts):
        if start_idx < len(pattern_full):
            actual_time = pattern_full[start_idx]['start']
            ax1.axvline(x=actual_time, color='red', linestyle='--', alpha=0.5, linewidth=1.5)
            if i < 15:
                ax1.text(actual_time, ax1.get_ylim()[1]*0.9, f'C{i}',
                        ha='left', fontsize=8, color='red', fontweight='bold')

    ax1.set_ylabel('Current [A]', fontsize=11, fontweight='bold')
    ax1.set_xlabel('Time [s]', fontsize=11, fontweight='bold')
    ax1.set_title('Current Profile with Pattern-Based Cycle Boundaries', fontsize=12, fontweight='bold')
    ax1.grid(True, alpha=0.3)
    ax1.axhline(y=0, color='k', linestyle='-', linewidth=0.8)

    # 子图2: 电压曲线 + 循环边界
    ax2 = axes[1]
    ax2.plot(time, voltage, linewidth=0.8, color='#2E86AB', alpha=0.7)

    for start_idx in cycle_starts:
        if start_idx < len(pattern_full):
            actual_time = pattern_full[start_idx]['start']
            ax2.axvline(x=actual_time, color='red', linestyle='--', alpha=0.5, linewidth=1.5)

    ax2.set_ylabel('Voltage [V]', fontsize=11, fontweight='bold')
    ax2.set_xlabel('Time [s]', fontsize=11, fontweight='bold')
    ax2.set_title('Voltage Profile with Pattern-Based Cycle Boundaries', fontsize=12, fontweight='bold')
    ax2.grid(True, alpha=0.3)

    # 子图3: 循环持续时间
    ax3 = axes[2]

    if len(cycle_starts) > 1:
        cycle_durations = []
        cycle_centers = []

        for i in range(len(cycle_starts) - 1):
            start = pattern_full[cycle_starts[i]]['start']
            end = pattern_full[cycle_starts[i+1]]['start']
            duration = end - start
            center = (start + end) / 2

            cycle_durations.append(duration)
            cycle_centers.append(center)

        ax3.plot(cycle_centers, cycle_durations, 'o-', linewidth=2, markersize=6, color='#16A085')
        ax3.axhline(y=np.mean(cycle_durations), color='red', linestyle='--', linewidth=2,
                   label=f'Mean: {np.mean(cycle_durations):.0f}s')

        ax3.set_ylabel('Cycle Duration [s]', fontsize=11, fontweight='bold')
        ax3.set_xlabel('Time [s]', fontsize=11, fontweight='bold')
        ax3.set_title(f'Pattern-Based Cycle Duration (Mean: {np.mean(cycle_durations):.0f}s, Std: {np.std(cycle_durations):.0f}s)',
                     fontsize=12, fontweight='bold')
        ax3.grid(True, alpha=0.3)
        ax3.legend(fontsize=10)

    plt.tight_layout()
    return fig


def visualize_mid_stage_plateau(current, voltage, pattern_full, merged_starts, features, plateau_regions):
    """可视化中期平台期"""
    fig = plt.figure(figsize=(18, 10))
    gs = fig.add_gridspec(3, 1, hspace=0.3)

    time = np.arange(len(current))

    # 子图1: 电压曲线 - 原始数据 + 平台期标注
    ax1 = fig.add_subplot(gs[0])
    ax1.plot(time, voltage, linewidth=1, color='#2E86AB', alpha=0.6, label='Original Voltage')

    for start_idx, end_idx in plateau_regions:
        start_time = features['cycle_start_time'][start_idx]
        end_time = features['cycle_end_time'][end_idx - 1]

        ax1.axvspan(start_time, end_time, color='yellow', alpha=0.3, label='Plateau Region' if start_idx == plateau_regions[0][0] else '')

        mid_time = (start_time + end_time) / 2
        mid_voltage = np.mean(voltage[int(start_time):int(end_time)])

        duration = end_time - start_time
        num_cycles = end_idx - start_idx

        ax1.annotate(
            f'平台期\n{start_time:.0f}-{end_time:.0f}秒\n持续{duration:.0f}秒\n({num_cycles}个周期)',
            xy=(mid_time, mid_voltage),
            xytext=(mid_time, mid_voltage + 0.03),
            fontsize=10,
            color='red',
            fontweight='bold',
            ha='center',
            bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.8, edgecolor='red', linewidth=2),
            arrowprops=dict(arrowstyle='->', color='red', lw=2)
        )

    ax1.set_ylabel('Voltage [V]', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Time [s]', fontsize=12, fontweight='bold')
    ax1.set_title('Battery Voltage with Mid-Stage Plateau Detection', fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=11, loc='upper right')

    # 子图2: 每个周期的平均电压 + 斜率
    ax2 = fig.add_subplot(gs[1])
    cycle_times = features['cycle_start_time']

    ax2_twin = ax2.twinx()

    line1 = ax2.plot(cycle_times, features['mean_voltage'], 'o-',
                     linewidth=2.5, markersize=7, color='#2E86AB', label='Mean Voltage per Cycle')

    slopes = np.gradient(features['mean_voltage'])
    line2 = ax2_twin.plot(cycle_times, slopes * 1000, 's-',
                          linewidth=2, markersize=5, color='#F18F01', alpha=0.7, label='Voltage Change Rate')

    for start_idx, end_idx in plateau_regions:
        start_time = features['cycle_start_time'][start_idx]
        end_time = features['cycle_end_time'][end_idx - 1]

        ax2.axvspan(start_time, end_time, color='yellow', alpha=0.3)
        ax2_twin.axvspan(start_time, end_time, color='yellow', alpha=0.3)

    ax2.set_ylabel('Mean Voltage [V]', fontsize=11, fontweight='bold', color='#2E86AB')
    ax2.set_xlabel('Time [s]', fontsize=11, fontweight='bold')
    ax2.tick_params(axis='y', labelcolor='#2E86AB')

    ax2_twin.set_ylabel('Voltage Change Rate [mV/cycle]', fontsize=11, fontweight='bold', color='#F18F01')
    ax2_twin.tick_params(axis='y', labelcolor='#F18F01')
    ax2_twin.axhline(y=0, color='k', linestyle='--', linewidth=1, alpha=0.5)

    ax2.set_title('Cycle-wise Mean Voltage and Change Rate', fontsize=12, fontweight='bold')
    ax2.grid(True, alpha=0.3)

    lines = line1 + line2
    labels = [l.get_label() for l in lines]
    ax2.legend(lines, labels, loc='upper right', fontsize=10)

    # 子图3: 放大平台期区域
    ax3 = fig.add_subplot(gs[2])

    if len(plateau_regions) > 0:
        start_idx, end_idx = plateau_regions[0]
        start_time = features['cycle_start_time'][start_idx]
        end_time = features['cycle_end_time'][end_idx - 1]

        margin = (end_time - start_time) * 0.1
        plot_start = int(max(0, start_time - margin))
        plot_end = int(min(len(voltage), end_time + margin))

        time_zoom = np.arange(plot_start, plot_end)
        voltage_zoom = voltage[plot_start:plot_end]

        ax3.plot(time_zoom, voltage_zoom, linewidth=1.5, color='#2E86AB')
        ax3.axvspan(start_time, end_time, color='yellow', alpha=0.3, label='Plateau')

        start_v = voltage[int(start_time)]
        end_v = voltage[int(end_time) - 1]
        ax3.plot(start_time, start_v, 'go', markersize=10, label=f'Start: {start_v:.4f}V')
        ax3.plot(end_time, end_v, 'ro', markersize=10, label=f'End: {end_v:.4f}V')

        voltage_drop = start_v - end_v
        ax3.set_title(f'Zoomed-In Plateau Region (Voltage Drop: {voltage_drop*1000:.2f}mV over {(end_time-start_time):.0f}s)',
                     fontsize=12, fontweight='bold')
    else:
        ax3.text(0.5, 0.5, 'No Plateau Detected', ha='center', va='center',
                fontsize=14, transform=ax3.transAxes)
        ax3.set_title('Plateau Region (Zoomed)', fontsize=12, fontweight='bold')

    ax3.set_ylabel('Voltage [V]', fontsize=11, fontweight='bold')
    ax3.set_xlabel('Time [s]', fontsize=11, fontweight='bold')
    ax3.grid(True, alpha=0.3)
    ax3.legend(fontsize=10)

    fig.suptitle('Mid-Stage Plateau Detection and Analysis',
                 fontsize=16, fontweight='bold', y=0.995)

    plt.tight_layout()
    return fig


def visualize_pattern_division_simple(voltage, current, pattern_full, cycle_starts):
    """
    简洁的模式周期划分示意图
    使用红色虚线标记周期边界
    """
    fig, axes = plt.subplots(2, 1, figsize=(18, 8))

    time = np.arange(len(current))

    # 子图1: 电压曲线 + 红色虚线周期边界
    ax1 = axes[0]
    ax1.plot(time, voltage, linewidth=1, color='#2E86AB', alpha=0.8, label='Voltage')

    for i, start_idx in enumerate(cycle_starts):
        if start_idx < len(pattern_full):
            actual_time = pattern_full[start_idx]['start']
            ax1.axvline(x=actual_time, color='red', linestyle='--', alpha=0.7, linewidth=2)
            # 只在前10个周期标注编号
            if i < 10:
                ax1.text(actual_time, ax1.get_ylim()[1]*0.95, f'周期{i+1}',
                        ha='left', fontsize=9, color='red', fontweight='bold',
                        rotation=0, va='top')

    ax1.set_ylabel('电压 [V]', fontsize=12, fontweight='bold')
    ax1.set_xlabel('时间 [s]', fontsize=12, fontweight='bold')
    ax1.set_title('电压曲线的模式周期划分', fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3, linestyle=':', linewidth=0.8)
    ax1.legend(fontsize=11, loc='upper right')

    # 子图2: 电流曲线 + 红色虚线周期边界
    ax2 = axes[1]
    ax2.plot(time, current, linewidth=1, color='#A23B72', alpha=0.8, label='Current')

    for i, start_idx in enumerate(cycle_starts):
        if start_idx < len(pattern_full):
            actual_time = pattern_full[start_idx]['start']
            ax2.axvline(x=actual_time, color='red', linestyle='--', alpha=0.7, linewidth=2)
            # 只在前10个周期标注编号
            if i < 10:
                ax2.text(actual_time, ax2.get_ylim()[1]*0.9, f'周期{i+1}',
                        ha='left', fontsize=9, color='red', fontweight='bold',
                        rotation=0, va='top')

    ax2.set_ylabel('电流 [A]', fontsize=12, fontweight='bold')
    ax2.set_xlabel('时间 [s]', fontsize=12, fontweight='bold')
    ax2.set_title('电流曲线的模式周期划分', fontsize=14, fontweight='bold')
    ax2.grid(True, alpha=0.3, linestyle=':', linewidth=0.8)
    ax2.axhline(y=0, color='k', linestyle='-', linewidth=1)
    ax2.legend(fontsize=11, loc='upper right')

    plt.tight_layout()
    return fig


def visualize_plateau_on_all_curves(voltage, current, soc, features, plateau_regions):
    """
    在电压、电流和SOC曲线上标记平台期（黄色区域）
    """
    fig, axes = plt.subplots(3, 1, figsize=(18, 10))

    time = np.arange(len(voltage))

    # 子图1: 电压曲线 + 平台期标记
    ax1 = axes[0]
    ax1.plot(time, voltage, linewidth=1, color='#2E86AB', alpha=0.8, label='Voltage')

    # 标记平台期（黄色区域）
    if len(plateau_regions) > 0:
        for start_idx, end_idx in plateau_regions:
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]

            ax1.axvspan(start_time, end_time, color='yellow', alpha=0.4,
                       label='平台期' if start_idx == plateau_regions[0][0] else '')

            # 添加标注
            mid_time = (start_time + end_time) / 2
            mid_voltage = np.mean(voltage[int(start_time):int(end_time)])

            ax1.annotate('平台期', xy=(mid_time, mid_voltage),
                        xytext=(mid_time, mid_voltage + 0.02),
                        fontsize=11, color='red', fontweight='bold',
                        ha='center',
                        bbox=dict(boxstyle='round,pad=0.4', facecolor='yellow',
                                 alpha=0.8, edgecolor='red', linewidth=2))

    ax1.set_ylabel('电压 [V]', fontsize=12, fontweight='bold')
    ax1.set_xlabel('时间 [s]', fontsize=12, fontweight='bold')
    ax1.set_title('电压曲线与平台期标识', fontsize=14, fontweight='bold')
    ax1.grid(True, alpha=0.3, linestyle=':', linewidth=0.8)
    ax1.legend(fontsize=11, loc='upper right')

    # 子图2: 电流曲线 + 平台期标记
    ax2 = axes[1]
    ax2.plot(time, current, linewidth=1, color='#A23B72', alpha=0.8, label='Current')

    if len(plateau_regions) > 0:
        for start_idx, end_idx in plateau_regions:
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]

            ax2.axvspan(start_time, end_time, color='yellow', alpha=0.4,
                       label='平台期' if start_idx == plateau_regions[0][0] else '')

    ax2.set_ylabel('电流 [A]', fontsize=12, fontweight='bold')
    ax2.set_xlabel('时间 [s]', fontsize=12, fontweight='bold')
    ax2.set_title('电流曲线与平台期标识', fontsize=14, fontweight='bold')
    ax2.grid(True, alpha=0.3, linestyle=':', linewidth=0.8)
    ax2.axhline(y=0, color='k', linestyle='-', linewidth=1)
    ax2.legend(fontsize=11, loc='upper right')

    # 子图3: SOC曲线 + 平台期标记
    ax3 = axes[2]
    ax3.plot(time, soc, linewidth=1, color='#16A085', alpha=0.8, label='SOC')

    if len(plateau_regions) > 0:
        for start_idx, end_idx in plateau_regions:
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]

            ax3.axvspan(start_time, end_time, color='yellow', alpha=0.4,
                       label='平台期' if start_idx == plateau_regions[0][0] else '')

            # 添加标注
            mid_time = (start_time + end_time) / 2
            mid_soc = np.mean(soc[int(start_time):int(end_time)])

            ax3.annotate('平台期', xy=(mid_time, mid_soc),
                        xytext=(mid_time, mid_soc - 0.03),
                        fontsize=11, color='red', fontweight='bold',
                        ha='center',
                        bbox=dict(boxstyle='round,pad=0.4', facecolor='yellow',
                                 alpha=0.8, edgecolor='red', linewidth=2))

    ax3.set_ylabel('SOC', fontsize=12, fontweight='bold')
    ax3.set_xlabel('时间 [s]', fontsize=12, fontweight='bold')
    ax3.set_title('SOC曲线与平台期标识', fontsize=14, fontweight='bold')
    ax3.grid(True, alpha=0.3, linestyle=':', linewidth=0.8)
    ax3.legend(fontsize=11, loc='upper right')

    plt.tight_layout()
    return fig


# ==================== 主函数 ====================

def main():
    """主函数 - 执行完整的DST周期分析流程"""
    print("=" * 70)
    print("DST工况周期分析与平台期检测")
    print("=" * 70)

    # 1. 加载数据
    print("\n[1/10] 加载数据...")
    voltage, current, soc = load_data()
    print(f"数据长度: {len(current)} 秒 = {len(current)/3600:.2f} 小时")
    total_duration = len(current)

    # 2. 识别电流状态
    print("\n[2/10] 识别电流状态序列...")
    states = identify_current_states(current, rest_threshold=0.05)

    state_counts = {
        'D': np.sum(states == 'D'),
        'R': np.sum(states == 'R'),
        'C': np.sum(states == 'C')
    }

    print(f"  放电(D)状态: {state_counts['D']} 秒 ({state_counts['D']/len(states)*100:.1f}%)")
    print(f"  静置(R)状态: {state_counts['R']} 秒 ({state_counts['R']/len(states)*100:.1f}%)")
    print(f"  充电(C)状态: {state_counts['C']} 秒 ({state_counts['C']/len(states)*100:.1f}%)")

    # 3. 压缩状态序列
    print("\n[3/10] 压缩状态序列...")
    compressed = compress_states(states)
    print(f"  原始状态点数: {len(states)}")
    print(f"  压缩后段数: {len(compressed)}")

    # 4. 提取模式
    print("\n[4/10] 提取模式序列...")
    pattern_full = extract_pattern_sequence(compressed, min_duration=10)
    print(f"  有效模式段数: {len(pattern_full)}")

    # 5. 寻找重复模式
    print("\n[5/10] 寻找重复的充放电模式...")
    best_window = 8
    pattern_sig, cycle_starts = simple_pattern_detection(pattern_full, window_size=best_window)

    print(f"  最常见的模式: {pattern_sig}")
    print(f"  识别到 {len(cycle_starts)} 个周期")

    if len(cycle_starts) > 1:
        durations = []
        for i in range(len(cycle_starts) - 1):
            start_time = pattern_full[cycle_starts[i]]['start']
            end_time = pattern_full[cycle_starts[i+1]]['start']
            durations.append(end_time - start_time)

        print(f"  平均循环时长: {np.mean(durations):.0f}秒")
        print(f"  时长标准差: {np.std(durations):.0f}秒")

    # 6. 合并相邻周期
    print("\n[6/10] 合并相邻两个周期...")
    merged_starts = merge_adjacent_cycles(cycle_starts)
    print(f"  合并后周期数: {len(merged_starts)}")

    # 7. 生成模式周期划分示意图（红色虚线）
    print("\n[7/10] 生成模式周期划分示意图...")
    fig_division = visualize_pattern_division_simple(voltage, current, pattern_full, merged_starts)
    fig_division.savefig('output/pattern_division_simple.png', dpi=300, bbox_inches='tight')
    print("  保存图片: output/pattern_division_simple.png")
    plt.close()

    # 生成详细的模式周期可视化
    print("\n  生成详细模式周期可视化...")
    fig1 = visualize_pattern_cycles(current, voltage, pattern_full, merged_starts)
    fig1.savefig('output/pattern_merged_cycles.png', dpi=300, bbox_inches='tight')
    print("  保存图片: output/pattern_merged_cycles.png")
    plt.close()

    # 8. 提取特征
    print("\n[8/10] 提取周期特征并检测中期平台...")
    features = extract_cycle_features(voltage, current, pattern_full, merged_starts)

    # 尝试不同的阈值百分位数寻找平台
    plateau_regions = []
    for percentile in [60, 70, 80]:
        print(f"\n  尝试阈值百分位: {percentile}%")
        plateau_mask, slopes, threshold = detect_mid_stage_plateau(
            features['mean_voltage'],
            relaxed_threshold_percentile=percentile
        )

        print(f"    斜率阈值: {threshold*1000:.4f} mV/cycle")

        plateau_regions = find_longest_plateau_in_middle(
            plateau_mask,
            features['cycle_start_time'],
            total_duration
        )

        if len(plateau_regions) > 0:
            print(f"    [OK] 找到平台期")
            break

    # 9. 打印平台期信息
    print("\n[9/10] 平台期分析结果:")
    print("=" * 70)

    if len(plateau_regions) > 0:
        for i, (start_idx, end_idx) in enumerate(plateau_regions, 1):
            start_time = features['cycle_start_time'][start_idx]
            end_time = features['cycle_end_time'][end_idx - 1]

            duration = end_time - start_time
            num_cycles = end_idx - start_idx

            mean_v = features['mean_voltage'][start_idx:end_idx]
            avg_voltage = np.mean(mean_v)
            voltage_change = mean_v[0] - mean_v[-1]
            max_v = np.max(mean_v)
            min_v = np.min(mean_v)

            print(f"\n平台期 #{i} (中期平台):")
            print(f"  时间范围: {start_time:.1f} ~ {end_time:.1f} 秒")
            print(f"            ({start_time/60:.1f} ~ {end_time/60:.1f} 分钟)")
            print(f"  持续时间: {duration:.1f} 秒 ({duration/60:.1f} 分钟)")
            print(f"  包含周期: {num_cycles} 个合并周期")
            print(f"  平均电压: {avg_voltage:.4f}V")
            print(f"  电压范围: {min_v:.4f}V ~ {max_v:.4f}V")
            print(f"  总电压降: {voltage_change*1000:.2f}mV")
            print(f"  平均下降速率: {voltage_change*1000/num_cycles:.3f}mV/周期")
            print(f"  在总时长中占比: {duration/total_duration*100:.1f}%")
    else:
        print("\n  未检测到明显的中期平台区")

    # 生成详细平台期可视化
    print("\n  生成详细平台期可视化图表...")
    fig2 = visualize_mid_stage_plateau(current, voltage, pattern_full, merged_starts, features, plateau_regions)
    fig2.savefig('output/mid_stage_plateau.png', dpi=300, bbox_inches='tight')
    print("  保存图片: output/mid_stage_plateau.png")
    plt.close()

    # 10. 生成平台期在所有曲线上的标识图
    print("\n[10/10] 生成平台期在电压、电流、SOC曲线上的标识图...")
    fig_all = visualize_plateau_on_all_curves(voltage, current, soc, features, plateau_regions)
    fig_all.savefig('output/plateau_on_all_curves.png', dpi=300, bbox_inches='tight')
    print("  保存图片: output/plateau_on_all_curves.png")
    plt.close()

    print("\n" + "=" * 70)
    print("分析完成！")
    print("=" * 70)

    print("\n[生成的图片]:")
    print("1. output/pattern_division_simple.png - 模式周期划分示意图（红色虚线）")
    print("2. output/pattern_merged_cycles.png - 详细模式周期分析")
    print("3. output/mid_stage_plateau.png - 中期平台期检测详细分析")
    print("4. output/plateau_on_all_curves.png - 平台期在电压/电流/SOC曲线上的标识")

    print("\n[总结]:")
    print("1. 基于充放电模式识别DST周期（非固定时间间隔）")
    print("2. 合并相邻周期以获得更稳定的特征")
    print("3. 提取每个周期的电压特征")
    print("4. 在放电中期（25%-75%时间范围）检测平台期")
    print("5. 平台期表征电池SOC变化缓慢的稳定区域")


if __name__ == '__main__':
    main()
