"""
对比平台期补偿策略效果
=========================
运行三种策略并生成对比图表:
1. 无补偿 (原始AEKF)
2. 线性补偿
3. 指数衰减补偿

使用方法:
    python compare_compensation_strategies.py
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat, savemat
import yaml
from pathlib import Path
from algorithms.aekf_soc_estimation import AEKF_SOC
from algorithms.utils import evaluate_performance

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


def load_data(voltage_file='data/ludj1DST.mat',
              current_file='data/lidj1DST.mat',
              length=27374):
    """加载实验数据"""
    try:
        voltage_data = loadmat(voltage_file)
        current_data = loadmat(current_file)

        voltage_key = [k for k in voltage_data.keys() if not k.startswith('__')][0]
        current_key = [k for k in current_data.keys() if not k.startswith('__')][0]

        Measured_Voltage = voltage_data[voltage_key].flatten()[:length]
        Measured_Current = current_data[current_key].flatten()[:length] * 100 / 112

    except FileNotFoundError:
        print("警告: 未找到数据文件，使用模拟数据")
        Measured_Voltage = np.random.randn(length) * 0.1 + 3.3
        Measured_Current = np.random.randn(length) * 5 + 10

    # 计算参考SOC（库伦计数法）
    nominalCap = 230
    Measured_SOC = np.zeros(length)
    Measured_SOC[0] = 0.96

    for i in range(length - 1):
        Measured_SOC[i + 1] = Measured_SOC[i] - Measured_Current[i] / (nominalCap * 3600 / 112)
        if Measured_SOC[i + 1] < 0:
            Measured_SOC[i + 1] = 0

    return Measured_Voltage, Measured_Current, Measured_SOC


def modify_config(strategy):
    """修改配置文件中的补偿策略"""
    config_path = Path('config/compensation_config.yaml')

    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    config['compensation_strategy'] = strategy
    config['plateau_detection']['verbose'] = False  # 关闭详细输出以减少日志

    with open(config_path, 'w', encoding='utf-8') as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

    print(f"配置已更新: compensation_strategy = '{strategy}'")


def run_single_strategy(strategy_name, Measured_Current, Measured_Voltage, Measured_SOC):
    """运行单个补偿策略"""
    print(f"\n{'='*70}")
    print(f"运行策略: {strategy_name}")
    print(f"{'='*70}")

    # 修改配置文件
    modify_config(strategy_name)

    # 创建AEKF估计器
    aekf = AEKF_SOC(parameter_identifier='FFRLS', enable_compensation=True)

    # 执行估计
    results = aekf.estimate(Measured_Current, Measured_Voltage)

    SOC_Estimated = results['SOC_Estimated']
    Vt_Estimated = results['Vt_Estimated']
    Vt_Error = results['Vt_Error']

    # 性能评估
    min_len = min(len(Measured_SOC) - 1, len(SOC_Estimated))
    performance = evaluate_performance(
        Measured_SOC[:min_len],
        SOC_Estimated[:min_len]
    )

    print(f"\n策略 '{strategy_name}' 性能:")
    print(f"  MAE:  {performance['MAE']*100:.4f}%")
    print(f"  RMSE: {performance['RMSE']*100:.4f}%")
    print(f"  MAX:  {performance['MAX']*100:.4f}%")

    return {
        'SOC_Estimated': SOC_Estimated,
        'Vt_Estimated': Vt_Estimated,
        'Vt_Error': Vt_Error,
        'performance': performance
    }


def visualize_comparison(results_dict, Measured_SOC, Measured_Voltage, Measured_Current):
    """生成对比可视化图表"""
    print(f"\n生成对比图表...")

    fig = plt.figure(figsize=(18, 12))

    strategies = ['none', 'linear', 'exponential']
    strategy_names = {
        'none': '无补偿 (原始AEKF)',
        'linear': '线性补偿',
        'exponential': '指数衰减补偿'
    }
    colors = {
        'none': '#E74C3C',
        'linear': '#3498DB',
        'exponential': '#2ECC71'
    }

    # 平台期范围（用于标记）
    plateau_start = 12846
    plateau_end = 19517

    # ==================== 子图1: SOC对比 ====================
    ax1 = plt.subplot(3, 2, 1)
    time = np.arange(len(Measured_SOC))
    ax1.plot(time, Measured_SOC * 100, 'k-', linewidth=2, label='库伦计数 (参考)', alpha=0.7)

    for strategy in strategies:
        soc = results_dict[strategy]['SOC_Estimated']
        ax1.plot(time[:len(soc)], soc * 100, linewidth=1.5,
                label=strategy_names[strategy], color=colors[strategy], alpha=0.8)

    # 标记平台期
    ax1.axvspan(plateau_start, plateau_end, color='yellow', alpha=0.2, label='平台期')

    ax1.set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    ax1.set_ylabel('SOC [%]', fontsize=11, fontweight='bold')
    ax1.set_title('SOC估计对比', fontsize=13, fontweight='bold')
    ax1.legend(fontsize=9, loc='upper right')
    ax1.grid(True, alpha=0.3)

    # ==================== 子图2: 平台期内SOC放大 ====================
    ax2 = plt.subplot(3, 2, 2)
    ax2.plot(time, Measured_SOC * 100, 'k-', linewidth=2, label='库伦计数', alpha=0.7)

    for strategy in strategies:
        soc = results_dict[strategy]['SOC_Estimated']
        ax2.plot(time[:len(soc)], soc * 100, linewidth=2,
                label=strategy_names[strategy], color=colors[strategy], alpha=0.8)

    ax2.axvspan(plateau_start, plateau_end, color='yellow', alpha=0.3)
    ax2.set_xlim(plateau_start - 500, plateau_end + 500)
    ax2.set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    ax2.set_ylabel('SOC [%]', fontsize=11, fontweight='bold')
    ax2.set_title('平台期SOC放大视图', fontsize=13, fontweight='bold')
    ax2.legend(fontsize=9, loc='upper right')
    ax2.grid(True, alpha=0.3)

    # ==================== 子图3: SOC误差对比 ====================
    ax3 = plt.subplot(3, 2, 3)

    for strategy in strategies:
        soc = results_dict[strategy]['SOC_Estimated']
        min_len = min(len(Measured_SOC) - 1, len(soc))
        error = (Measured_SOC[:min_len] - soc[:min_len]) * 100
        ax3.plot(time[:min_len], error, linewidth=1.5,
                label=strategy_names[strategy], color=colors[strategy], alpha=0.8)

    ax3.axvspan(plateau_start, plateau_end, color='yellow', alpha=0.2, label='平台期')
    ax3.axhline(y=0, color='k', linestyle='--', linewidth=1)
    ax3.set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    ax3.set_ylabel('SOC误差 [%]', fontsize=11, fontweight='bold')
    ax3.set_title('SOC误差对比', fontsize=13, fontweight='bold')
    ax3.legend(fontsize=9, loc='best')
    ax3.grid(True, alpha=0.3)

    # ==================== 子图4: 平台期内误差放大 ====================
    ax4 = plt.subplot(3, 2, 4)

    for strategy in strategies:
        soc = results_dict[strategy]['SOC_Estimated']
        min_len = min(len(Measured_SOC) - 1, len(soc))
        error = (Measured_SOC[:min_len] - soc[:min_len]) * 100
        ax4.plot(time[:min_len], error, linewidth=2,
                label=strategy_names[strategy], color=colors[strategy], alpha=0.8)

    ax4.axvspan(plateau_start, plateau_end, color='yellow', alpha=0.3)
    ax4.axhline(y=0, color='k', linestyle='--', linewidth=1)
    ax4.set_xlim(plateau_start - 500, plateau_end + 500)
    ax4.set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    ax4.set_ylabel('SOC误差 [%]', fontsize=11, fontweight='bold')
    ax4.set_title('平台期误差放大视图', fontsize=13, fontweight='bold')
    ax4.legend(fontsize=9, loc='best')
    ax4.grid(True, alpha=0.3)

    # ==================== 子图5: 性能指标对比柱状图 ====================
    ax5 = plt.subplot(3, 2, 5)

    metrics = ['MAE', 'RMSE', 'MAX']
    x = np.arange(len(metrics))
    width = 0.25

    for i, strategy in enumerate(strategies):
        perf = results_dict[strategy]['performance']
        values = [perf['MAE']*100, perf['RMSE']*100, perf['MAX']*100]
        ax5.bar(x + i*width, values, width, label=strategy_names[strategy],
               color=colors[strategy], alpha=0.8)

    ax5.set_xlabel('性能指标', fontsize=11, fontweight='bold')
    ax5.set_ylabel('误差 [%]', fontsize=11, fontweight='bold')
    ax5.set_title('性能指标对比', fontsize=13, fontweight='bold')
    ax5.set_xticks(x + width)
    ax5.set_xticklabels(metrics)
    ax5.legend(fontsize=9)
    ax5.grid(True, alpha=0.3, axis='y')

    # ==================== 子图6: 性能提升百分比 ====================
    ax6 = plt.subplot(3, 2, 6)

    baseline = results_dict['none']['performance']
    improvements = {
        'linear': {},
        'exponential': {}
    }

    for strategy in ['linear', 'exponential']:
        perf = results_dict[strategy]['performance']
        for metric in ['MAE', 'RMSE', 'MAX']:
            improvement = (baseline[metric] - perf[metric]) / baseline[metric] * 100
            improvements[strategy][metric] = improvement

    x = np.arange(len(metrics))
    for i, strategy in enumerate(['linear', 'exponential']):
        values = [improvements[strategy]['MAE'],
                 improvements[strategy]['RMSE'],
                 improvements[strategy]['MAX']]
        ax6.bar(x + i*width, values, width, label=strategy_names[strategy],
               color=colors[strategy], alpha=0.8)

    ax6.axhline(y=0, color='k', linestyle='-', linewidth=1)
    ax6.set_xlabel('性能指标', fontsize=11, fontweight='bold')
    ax6.set_ylabel('改进率 [%]', fontsize=11, fontweight='bold')
    ax6.set_title('相对原始AEKF的改进率', fontsize=13, fontweight='bold')
    ax6.set_xticks(x + width/2)
    ax6.set_xticklabels(metrics)
    ax6.legend(fontsize=9)
    ax6.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    plt.savefig('output/compensation_strategies_comparison.png', dpi=300, bbox_inches='tight')
    print(f"对比图表已保存: output/compensation_strategies_comparison.png")
    plt.show()


def main():
    """主函数"""
    print("="*70)
    print("平台期补偿策略对比实验")
    print("="*70)

    # 1. 加载数据
    print("\n[1/4] 加载数据...")
    Measured_Voltage, Measured_Current, Measured_SOC = load_data()
    print(f"数据长度: {len(Measured_Voltage)}")

    # 2. 运行三种策略
    print("\n[2/4] 运行三种补偿策略...")
    results = {}

    strategies = ['none', 'linear', 'exponential']
    for strategy in strategies:
        results[strategy] = run_single_strategy(
            strategy, Measured_Current, Measured_Voltage, Measured_SOC
        )

    # 3. 生成对比图表
    print("\n[3/4] 生成对比可视化...")
    visualize_comparison(results, Measured_SOC, Measured_Voltage, Measured_Current)

    # 4. 保存结果
    print("\n[4/4] 保存对比结果...")
    savemat('output/compensation_comparison.mat', {
        'SOC_None': results['none']['SOC_Estimated'],
        'SOC_Linear': results['linear']['SOC_Estimated'],
        'SOC_Exponential': results['exponential']['SOC_Estimated'],
        'SOC_Reference': Measured_SOC
    })
    print("对比数据已保存: output/compensation_comparison.mat")

    # 5. 打印总结
    print("\n" + "="*70)
    print("实验总结")
    print("="*70)
    print("\n性能对比表:")
    print(f"{'策略':<20} {'MAE (%)':<12} {'RMSE (%)':<12} {'MAX (%)':<12}")
    print("-"*70)
    for strategy in strategies:
        perf = results[strategy]['performance']
        name = {'none': '无补偿', 'linear': '线性补偿', 'exponential': '指数衰减补偿'}[strategy]
        print(f"{name:<20} {perf['MAE']*100:<12.4f} {perf['RMSE']*100:<12.4f} {perf['MAX']*100:<12.4f}")

    print("\n改进率 (相对无补偿):")
    baseline = results['none']['performance']
    for strategy in ['linear', 'exponential']:
        perf = results[strategy]['performance']
        name = {'linear': '线性补偿', 'exponential': '指数衰减补偿'}[strategy]
        mae_imp = (baseline['MAE'] - perf['MAE']) / baseline['MAE'] * 100
        rmse_imp = (baseline['RMSE'] - perf['RMSE']) / baseline['RMSE'] * 100
        max_imp = (baseline['MAX'] - perf['MAX']) / baseline['MAX'] * 100
        print(f"  {name}: MAE改进{mae_imp:+.2f}%, RMSE改进{rmse_imp:+.2f}%, MAX改进{max_imp:+.2f}%")

    print("\n" + "="*70)
    print("实验完成！")
    print("="*70)
    print("\n生成的文件:")
    print("  - output/compensation_strategies_comparison.png (对比图表)")
    print("  - output/compensation_comparison.mat (对比数据)")


if __name__ == '__main__':
    main()
