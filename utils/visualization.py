"""
可视化工具模块
==============
绘制SOC估计、电压估计、补偿效果等图表
"""

import numpy as np
import matplotlib.pyplot as plt

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


def plot_soc_comparison(measured_soc, soc_estimated, soc_compensated=None,
                        compensation_applied=None, in_plateau=None,
                        save_path='soc_estimation_results.png', show=True):
    """
    绘制SOC对比图（包含补偿前后对比）

    Parameters:
    -----------
    measured_soc : np.ndarray
        参考SOC（库伦计数法）
    soc_estimated : np.ndarray
        AEKF估计的SOC
    soc_compensated : np.ndarray, optional
        补偿后的SOC
    compensation_applied : np.ndarray, optional
        应用的补偿值
    in_plateau : np.ndarray, optional
        平台期标记
    save_path : str
        保存路径
    show : bool
        是否显示图表
    """
    fig = plt.figure(figsize=(15, 10))

    min_len = min(len(measured_soc), len(soc_estimated))

    # 子图1: SOC对比
    plt.subplot(2, 2, 1)
    plt.plot(measured_soc[:min_len] * 100, linewidth=2,
             label='Coulomb Counting', alpha=0.8)
    plt.plot(soc_estimated[:min_len] * 100, linewidth=2,
             label='AEKF (Original)', alpha=0.8)

    if soc_compensated is not None:
        plt.plot(soc_compensated[:min_len] * 100, linewidth=2,
                 label='AEKF + Compensation', alpha=0.8, linestyle='--')

    # 标记平台期
    if in_plateau is not None and np.any(in_plateau):
        plateau_indices = np.where(in_plateau)[0]
        plt.axvspan(plateau_indices[0], plateau_indices[-1],
                   alpha=0.2, color='yellow', label='Plateau Period')

    plt.ylabel('SOC [%]', fontsize=10, fontweight='bold')
    plt.xlabel('Time [s]', fontsize=10, fontweight='bold')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.title('SOC Estimation Comparison')

    # 子图2: SOC误差对比
    plt.subplot(2, 2, 2)
    error_original = (measured_soc[:min_len] - soc_estimated[:min_len]) * 100
    plt.plot(error_original, linewidth=2,
             label='AEKF Error (Original)', alpha=0.8)

    if soc_compensated is not None:
        error_compensated = (measured_soc[:min_len] - soc_compensated[:min_len]) * 100
        plt.plot(error_compensated, linewidth=2,
                 label='AEKF Error (Compensated)', alpha=0.8, linestyle='--')

    # 标记平台期
    if in_plateau is not None and np.any(in_plateau):
        plt.axvspan(plateau_indices[0], plateau_indices[-1],
                   alpha=0.2, color='yellow', label='Plateau Period')

    plt.ylabel('SOC Error [%]', fontsize=10, fontweight='bold')
    plt.xlabel('Time [s]', fontsize=10, fontweight='bold')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.title('SOC Estimation Error')

    # 子图3: 平台期局部放大
    if in_plateau is not None and np.any(in_plateau):
        plt.subplot(2, 2, 3)
        plateau_start = plateau_indices[0]
        plateau_end = plateau_indices[-1]
        margin = 1000  # 前后各1000秒
        zoom_start = max(0, plateau_start - margin)
        zoom_end = min(len(soc_estimated), plateau_end + margin)

        time_zoom = np.arange(zoom_start, zoom_end)
        plt.plot(time_zoom, measured_soc[zoom_start:zoom_end] * 100,
                linewidth=2, label='Coulomb Counting', alpha=0.8)
        plt.plot(time_zoom, soc_estimated[zoom_start:zoom_end] * 100,
                linewidth=2, label='AEKF (Original)', alpha=0.8)

        if soc_compensated is not None:
            plt.plot(time_zoom, soc_compensated[zoom_start:zoom_end] * 100,
                    linewidth=2, label='AEKF + Compensation', alpha=0.8, linestyle='--')

        plt.axvspan(plateau_start, plateau_end, alpha=0.2,
                   color='yellow', label='Plateau Period')
        plt.ylabel('SOC [%]', fontsize=10, fontweight='bold')
        plt.xlabel('Time [s]', fontsize=10, fontweight='bold')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.title('Plateau Period Zoom-in')

    # 子图4: 补偿值
    plt.subplot(2, 2, 4)
    if compensation_applied is not None:
        plt.plot(compensation_applied * 100, linewidth=2, color='green', alpha=0.8)
        plt.ylabel('Compensation [%]', fontsize=10, fontweight='bold')
        plt.xlabel('Time [s]', fontsize=10, fontweight='bold')
        plt.grid(True, alpha=0.3)
        plt.title('Applied Compensation Value')

        # 标记平台期
        if in_plateau is not None and np.any(in_plateau):
            plt.axvspan(plateau_indices[0], plateau_indices[-1],
                       alpha=0.2, color='yellow', label='Plateau Period')
            plt.legend()
    else:
        plt.text(0.5, 0.5, 'No Compensation Applied',
                ha='center', va='center', fontsize=14, transform=plt.gca().transAxes)

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"  保存图片: {save_path}")

    if show:
        plt.show()
    else:
        plt.close()


def plot_voltage_comparison(measured_voltage, voltage_estimated, voltage_error,
                           save_path='voltage_estimation_results.png', show=True):
    """
    绘制电压对比图

    Parameters:
    -----------
    measured_voltage : np.ndarray
        测量电压
    voltage_estimated : np.ndarray
        估计电压
    voltage_error : np.ndarray
        电压误差
    save_path : str
        保存路径
    show : bool
        是否显示图表
    """
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    # 子图1: 端电压对比
    axes[0].plot(measured_voltage[1:len(voltage_estimated)+1],
                linewidth=2, label='Measured', alpha=0.8)
    axes[0].plot(voltage_estimated, linewidth=2, label='Estimated', alpha=0.8)
    axes[0].set_ylabel('Voltage [V]', fontsize=10, fontweight='bold')
    axes[0].set_xlabel('Time [s]', fontsize=10, fontweight='bold')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    axes[0].set_title('Terminal Voltage Comparison')

    # 子图2: 电压误差
    axes[1].plot(voltage_error, linewidth=2, label='Voltage Error', alpha=0.8)
    axes[1].set_ylabel('Voltage Error [V]', fontsize=10, fontweight='bold')
    axes[1].set_xlabel('Time [s]', fontsize=10, fontweight='bold')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)
    axes[1].set_title('Terminal Voltage Error')

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"  保存图片: {save_path}")

    if show:
        plt.show()
    else:
        plt.close()


def plot_simple_curves(voltage, current, soc,
                      save_path='data_curves.png', show=True):
    """
    绘制简单的电压、电流、SOC曲线

    Parameters:
    -----------
    voltage : np.ndarray
        电压数据
    current : np.ndarray
        电流数据
    soc : np.ndarray
        SOC数据
    save_path : str
        保存路径
    show : bool
        是否显示图表
    """
    fig, axes = plt.subplots(3, 1, figsize=(12, 10))

    time = np.arange(len(voltage))

    # 电压曲线
    axes[0].plot(time, voltage, linewidth=1, color='#2E86AB', alpha=0.8)
    axes[0].set_ylabel('电压 [V]', fontsize=11, fontweight='bold')
    axes[0].set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    axes[0].set_title('电压曲线', fontsize=12, fontweight='bold')
    axes[0].grid(True, alpha=0.3)

    # 电流曲线
    axes[1].plot(time, current, linewidth=1, color='#A23B72', alpha=0.8)
    axes[1].axhline(y=0, color='k', linestyle='-', linewidth=1)
    axes[1].set_ylabel('电流 [A]', fontsize=11, fontweight='bold')
    axes[1].set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    axes[1].set_title('电流曲线', fontsize=12, fontweight='bold')
    axes[1].grid(True, alpha=0.3)

    # SOC曲线
    axes[2].plot(time, soc, linewidth=1, color='#16A085', alpha=0.8)
    axes[2].set_ylabel('SOC', fontsize=11, fontweight='bold')
    axes[2].set_xlabel('时间 [s]', fontsize=11, fontweight='bold')
    axes[2].set_title('SOC曲线', fontsize=12, fontweight='bold')
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"  保存图片: {save_path}")

    if show:
        plt.show()
    else:
        plt.close()
