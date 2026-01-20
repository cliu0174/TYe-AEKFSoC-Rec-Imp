"""
数据可视化脚本：分别绘制电压、电流、SOC的变化曲线
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


def load_data(voltage_file='data/ludj1DST.mat',
              current_file='data/lidj1DST.mat',
              length=27374):
    """
    加载实验数据

    Parameters:
    -----------
    voltage_file : str
        电压数据文件路径
    current_file : str
        电流数据文件路径
    length : int
        数据长度

    Returns:
    --------
    tuple : (Measured_Voltage, Measured_Current, Measured_SOC, time)
    """
    try:
        # 加载MATLAB .mat文件
        voltage_data = loadmat(voltage_file)
        current_data = loadmat(current_file)

        # 提取数据
        voltage_key = [k for k in voltage_data.keys() if not k.startswith('__')][0]
        current_key = [k for k in current_data.keys() if not k.startswith('__')][0]

        Measured_Voltage = voltage_data[voltage_key].flatten()[:length]
        Measured_Current = current_data[current_key].flatten()[:length] * 100 / 112

        print(f"成功加载数据文件")
        print(f"  电压文件: {voltage_file}")
        print(f"  电流文件: {current_file}")

    except FileNotFoundError:
        print("警告: 未找到数据文件，使用模拟数据进行演示")
        # 生成模拟数据
        Measured_Voltage = np.random.randn(length) * 0.1 + 3.3
        Measured_Current = np.random.randn(length) * 5 + 10

    # 计算SOC（库伦计数法）
    nominalCap = 230  # 额定容量 230Ah
    Measured_SOC = np.zeros(length)
    Measured_SOC[0] = 0.96  # 初始SOC

    for i in range(length - 1):
        Measured_SOC[i + 1] = Measured_SOC[i] - Measured_Current[i] / (nominalCap * 3600 / 112)
        if Measured_SOC[i + 1] < 0:
            Measured_SOC[i + 1] = 0

    # 时间轴（单位：秒）
    time = np.arange(length)

    return Measured_Voltage, Measured_Current, Measured_SOC, time


def plot_voltage_curve(voltage, time, save_path='output/voltage_curve.png'):
    """
    绘制电压变化曲线

    Parameters:
    -----------
    voltage : np.array
        电压数据
    time : np.array
        时间数据
    save_path : str
        保存路径
    """
    plt.figure(figsize=(12, 6))
    plt.plot(time, voltage, linewidth=1.5, color='#2E86AB', label='Terminal Voltage')
    plt.xlabel('Time [s]', fontsize=12, fontweight='bold')
    plt.ylabel('Voltage [V]', fontsize=12, fontweight='bold')
    plt.title('Battery Terminal Voltage vs Time', fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.legend(fontsize=11)

    # 添加统计信息
    avg_voltage = np.mean(voltage)
    max_voltage = np.max(voltage)
    min_voltage = np.min(voltage)

    info_text = f'Max: {max_voltage:.3f}V\nMin: {min_voltage:.3f}V\nAvg: {avg_voltage:.3f}V'
    plt.text(0.02, 0.98, info_text, transform=plt.gca().transAxes,
             verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
             fontsize=10)

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"电压曲线已保存: {save_path}")
    plt.close()


def plot_current_curve(current, time, save_path='output/current_curve.png'):
    """
    绘制电流变化曲线

    Parameters:
    -----------
    current : np.array
        电流数据
    time : np.array
        时间数据
    save_path : str
        保存路径
    """
    plt.figure(figsize=(12, 6))
    plt.plot(time, current, linewidth=1.5, color='#A23B72', label='Current')
    plt.xlabel('Time [s]', fontsize=12, fontweight='bold')
    plt.ylabel('Current [A]', fontsize=12, fontweight='bold')
    plt.title('Battery Current vs Time', fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.legend(fontsize=11)
    plt.axhline(y=0, color='k', linestyle='-', linewidth=0.5)

    # 添加统计信息
    avg_current = np.mean(current)
    max_current = np.max(current)
    min_current = np.min(current)

    info_text = f'Max: {max_current:.3f}A\nMin: {min_current:.3f}A\nAvg: {avg_current:.3f}A'
    plt.text(0.02, 0.98, info_text, transform=plt.gca().transAxes,
             verticalalignment='top', bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.5),
             fontsize=10)

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"电流曲线已保存: {save_path}")
    plt.close()


def plot_soc_curve(soc, time, save_path='output/soc_curve.png'):
    """
    绘制SOC变化曲线

    Parameters:
    -----------
    soc : np.array
        SOC数据
    time : np.array
        时间数据
    save_path : str
        保存路径
    """
    plt.figure(figsize=(12, 6))
    plt.plot(time, soc * 100, linewidth=1.5, color='#F18F01', label='SOC (Coulomb Counting)')
    plt.xlabel('Time [s]', fontsize=12, fontweight='bold')
    plt.ylabel('SOC [%]', fontsize=12, fontweight='bold')
    plt.title('Battery State of Charge (SOC) vs Time', fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.legend(fontsize=11)
    plt.ylim([0, 100])

    # 添加统计信息
    initial_soc = soc[0] * 100
    final_soc = soc[-1] * 100
    avg_soc = np.mean(soc) * 100
    soc_change = initial_soc - final_soc

    info_text = f'Initial: {initial_soc:.2f}%\nFinal: {final_soc:.2f}%\nAvg: {avg_soc:.2f}%\nChange: {soc_change:.2f}%'
    plt.text(0.02, 0.98, info_text, transform=plt.gca().transAxes,
             verticalalignment='top', bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.5),
             fontsize=10)

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"SOC曲线已保存: {save_path}")
    plt.close()


def plot_all_in_one(voltage, current, soc, time, save_path='output/all_curves_combined.png'):
    """
    将三条曲线绘制在一张图的三个子图中

    Parameters:
    -----------
    voltage : np.array
        电压数据
    current : np.array
        电流数据
    soc : np.array
        SOC数据
    time : np.array
        时间数据
    save_path : str
        保存路径
    """
    fig, axes = plt.subplots(3, 1, figsize=(14, 10))

    # 子图1：电压
    axes[0].plot(time, voltage, linewidth=1.5, color='#2E86AB', label='Terminal Voltage')
    axes[0].set_ylabel('Voltage [V]', fontsize=11, fontweight='bold')
    axes[0].set_title('Battery Terminal Voltage', fontsize=12, fontweight='bold')
    axes[0].grid(True, alpha=0.3, linestyle='--')
    axes[0].legend(fontsize=10)

    # 子图2：电流
    axes[1].plot(time, current, linewidth=1.5, color='#A23B72', label='Current')
    axes[1].set_ylabel('Current [A]', fontsize=11, fontweight='bold')
    axes[1].set_title('Battery Current', fontsize=12, fontweight='bold')
    axes[1].grid(True, alpha=0.3, linestyle='--')
    axes[1].legend(fontsize=10)
    axes[1].axhline(y=0, color='k', linestyle='-', linewidth=0.5)

    # 子图3：SOC
    axes[2].plot(time, soc * 100, linewidth=1.5, color='#F18F01', label='SOC (Coulomb Counting)')
    axes[2].set_xlabel('Time [s]', fontsize=11, fontweight='bold')
    axes[2].set_ylabel('SOC [%]', fontsize=11, fontweight='bold')
    axes[2].set_title('Battery State of Charge (SOC)', fontsize=12, fontweight='bold')
    axes[2].grid(True, alpha=0.3, linestyle='--')
    axes[2].legend(fontsize=10)
    axes[2].set_ylim([0, 100])

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"组合图已保存: {save_path}")
    plt.close()


def main():
    """主函数"""
    print("=" * 60)
    print("电池数据可视化脚本")
    print("=" * 60)

    # 加载数据
    print("\n[1/5] 加载数据...")
    voltage, current, soc, time = load_data()
    print(f"数据长度: {len(voltage)} 个数据点")
    print(f"时间范围: 0 - {time[-1]} 秒 ({time[-1]/3600:.2f} 小时)")

    # 绘制电压曲线
    print("\n[2/5] 绘制电压曲线...")
    plot_voltage_curve(voltage, time)

    # 绘制电流曲线
    print("\n[3/5] 绘制电流曲线...")
    plot_current_curve(current, time)

    # 绘制SOC曲线
    print("\n[4/5] 绘制SOC曲线...")
    plot_soc_curve(soc, time)

    # 绘制组合图
    print("\n[5/5] 绘制组合图...")
    plot_all_in_one(voltage, current, soc, time)

    print("\n" + "=" * 60)
    print("所有图表已生成完成！")
    print("输出文件:")
    print("  - output/voltage_curve.png       (电压曲线)")
    print("  - output/current_curve.png       (电流曲线)")
    print("  - output/soc_curve.png           (SOC曲线)")
    print("  - output/all_curves_combined.png (组合图)")
    print("=" * 60)


if __name__ == '__main__':
    main()
