"""
测试模式检测方法
=================
对比阈值判断和模式周期分析两种平台期检测方法

使用方法:
    python test_pattern_detection.py
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat
import yaml

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


def load_data(length=27374):
    """加载实验数据"""
    voltage_data = loadmat('data/ludj1DST.mat')
    current_data = loadmat('data/lidj1DST.mat')

    voltage_key = [k for k in voltage_data.keys() if not k.startswith('__')][0]
    current_key = [k for k in current_data.keys() if not k.startswith('__')][0]

    voltage = voltage_data[voltage_key].flatten()[:length]
    current = current_data[current_key].flatten()[:length] * 100 / 112

    return voltage, current


def test_threshold_method(voltage, current):
    """测试阈值判断方法"""
    print("\n[方法1] 阈值判断")
    print("="*60)

    # 阈值参数
    v_min, v_max = 3.262, 3.274
    soc_min, soc_max = 0.55, 0.80

    # 模拟SOC（简单线性下降）
    soc = np.linspace(0.96, 0.1, len(voltage))

    # 检测平台期
    plateau_detected = []
    for k in range(len(voltage)):
        voltage_in = v_min <= voltage[k] <= v_max
        soc_in = soc_min <= soc[k] <= soc_max
        plateau_detected.append(voltage_in and soc_in)

    plateau_detected = np.array(plateau_detected)

    # 统计
    total_plateau_time = np.sum(plateau_detected)
    plateau_ranges = []

    in_plateau = False
    start = 0
    for k, is_plateau in enumerate(plateau_detected):
        if is_plateau and not in_plateau:
            start = k
            in_plateau = True
        elif not is_plateau and in_plateau:
            plateau_ranges.append((start, k))
            in_plateau = False

    if in_plateau:
        plateau_ranges.append((start, len(plateau_detected)))

    print(f"检测到的平台期数量: {len(plateau_ranges)}")
    print(f"平台期总时长: {total_plateau_time}秒")
    print(f"\n检测到的平台期范围:")
    for i, (start, end) in enumerate(plateau_ranges[:5]):  # 只显示前5个
        print(f"  #{i+1}: {start}s - {end}s (持续{end-start}秒)")
    if len(plateau_ranges) > 5:
        print(f"  ... 还有{len(plateau_ranges)-5}个平台期")

    return plateau_detected, plateau_ranges


def test_pattern_method(voltage, current):
    """测试模式周期分析方法"""
    print("\n[方法2] 模式周期分析")
    print("="*60)

    from algorithms.online_plateau_detector import OnlinePlateauDetector

    # 创建在线检测器
    detector = OnlinePlateauDetector(
        window_size=5000,
        cycle_min_duration=300,
        gradient_percentile=60,
        verbose=False  # 关闭详细输出
    )

    # 模拟在线检测
    plateau_detected = []
    print("执行在线检测...")

    for k in range(len(voltage)):
        is_plateau = detector.update(k, voltage[k], current[k])
        plateau_detected.append(is_plateau)

        if k % 5000 == 0:
            print(f"  进度: {k}/{len(voltage)}")

    plateau_detected = np.array(plateau_detected)

    # 统计
    stats = detector.get_statistics()
    total_plateau_time = np.sum(plateau_detected)

    plateau_ranges = []
    in_plateau = False
    start = 0
    for k, is_plateau in enumerate(plateau_detected):
        if is_plateau and not in_plateau:
            start = k
            in_plateau = True
        elif not is_plateau and in_plateau:
            plateau_ranges.append((start, k))
            in_plateau = False

    if in_plateau:
        plateau_ranges.append((start, len(plateau_detected)))

    print(f"\n检测统计:")
    print(f"  检测到的周期数: {stats['total_cycles_detected']}")
    print(f"  检测到的平台期数量: {len(plateau_ranges)}")
    print(f"  平台期总时长: {total_plateau_time}秒")

    print(f"\n检测到的平台期范围:")
    for i, (start, end) in enumerate(plateau_ranges):
        print(f"  #{i+1}: {start}s - {end}s (持续{end-start}秒)")

    return plateau_detected, plateau_ranges


def visualize_comparison(voltage, current, threshold_result, pattern_result):
    """可视化两种方法的对比"""
    print("\n生成对比图表...")

    threshold_detected, threshold_ranges = threshold_result
    pattern_detected, pattern_ranges = pattern_result

    fig, axes = plt.subplots(3, 1, figsize=(18, 10))
    time = np.arange(len(voltage))

    # 子图1: 电压曲线 + 两种方法的检测结果
    ax1 = axes[0]
    ax1.plot(time, voltage, 'k-', linewidth=1, alpha=0.5, label='端电压')

    # 标记阈值方法检测的平台期（红色）
    for start, end in threshold_ranges[:3]:  # 只显示前3个避免图表过乱
        ax1.axvspan(start, end, color='red', alpha=0.2)

    ax1.set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    ax1.set_ylabel('电压 [V]', fontsize=11, fontweight='bold')
    ax1.set_title('阈值判断方法检测结果（红色区域）', fontsize=13, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)

    # 子图2: 电压曲线 + 模式方法的检测结果
    ax2 = axes[1]
    ax2.plot(time, voltage, 'k-', linewidth=1, alpha=0.5, label='端电压')

    # 标记模式方法检测的平台期（绿色）
    for start, end in pattern_ranges:
        ax2.axvspan(start, end, color='green', alpha=0.3, label='模式检测平台期' if start == pattern_ranges[0][0] else '')

    ax2.set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    ax2.set_ylabel('电压 [V]', fontsize=11, fontweight='bold')
    ax2.set_title('模式周期分析方法检测结果（绿色区域）', fontsize=13, fontweight='bold')
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3)

    # 子图3: 电流曲线用于理解周期模式
    ax3 = axes[2]
    ax3.plot(time, current, 'b-', linewidth=0.5, alpha=0.7, label='电流')

    # 标记模式方法检测的平台期
    for start, end in pattern_ranges:
        ax3.axvspan(start, end, color='green', alpha=0.2)

    ax3.axhline(y=0, color='k', linestyle='--', linewidth=1)
    ax3.set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    ax3.set_ylabel('电流 [A]', fontsize=11, fontweight='bold')
    ax3.set_title('电流曲线（显示充放电模式）', fontsize=13, fontweight='bold')
    ax3.legend(fontsize=10)
    ax3.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('output/detection_method_comparison.png', dpi=300, bbox_inches='tight')
    print("对比图表已保存: output/detection_method_comparison.png")
    plt.show()


def main():
    """主函数"""
    print("="*60)
    print("平台期检测方法对比测试")
    print("="*60)

    # 1. 加载数据
    print("\n[1/4] 加载数据...")
    voltage, current = load_data()
    print(f"数据长度: {len(voltage)}")

    # 2. 测试阈值方法
    print("\n[2/4] 测试阈值判断方法...")
    threshold_result = test_threshold_method(voltage, current)

    # 3. 测试模式方法
    print("\n[3/4] 测试模式周期分析方法...")
    pattern_result = test_pattern_method(voltage, current)

    # 4. 可视化对比
    print("\n[4/4] 生成对比可视化...")
    visualize_comparison(voltage, current, threshold_result, pattern_result)

    # 5. 总结
    print("\n" + "="*60)
    print("对比总结")
    print("="*60)

    threshold_detected, threshold_ranges = threshold_result
    pattern_detected, pattern_ranges = pattern_result

    print(f"\n阈值判断方法:")
    print(f"  检测到的平台期数量: {len(threshold_ranges)}")
    print(f"  平台期总时长: {np.sum(threshold_detected)}秒")
    if len(threshold_ranges) > 1:
        print(f"  ⚠️ 检测到多个平台期，可能存在误识别！")

    print(f"\n模式周期分析方法:")
    print(f"  检测到的平台期数量: {len(pattern_ranges)}")
    print(f"  平台期总时长: {np.sum(pattern_detected)}秒")

    print(f"\n推荐:")
    print(f"  ✅ 使用模式周期分析方法避免DST工况下的误识别")
    print(f"  ✅ 在config/compensation_config.yaml中设置: method: 'pattern'")

    print("\n" + "="*60)
    print("测试完成！")
    print("="*60)


if __name__ == '__main__':
    main()
