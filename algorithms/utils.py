"""
工具函数模块
包含数据加载、性能评估、可视化等功能
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat


def rmse(y_true, y_pred):
    """
    计算均方根误差 (RMSE)

    Parameters:
    -----------
    y_true : np.array
        真实值
    y_pred : np.array
        预测值

    Returns:
    --------
    float : RMSE值
    """
    if len(y_true) != len(y_pred):
        raise ValueError('两个向量的长度必须相同')

    errors = y_true - y_pred
    squared_errors = errors ** 2
    mean_squared_error = np.mean(squared_errors)
    rmse_value = np.sqrt(mean_squared_error)

    print(f'均方根误差 (RMSE): {rmse_value}')
    return rmse_value


def load_mat_data(voltage_file, current_file, length=27374):
    """
    加载MATLAB .mat格式的数据文件

    Parameters:
    -----------
    voltage_file : str
        电压数据文件路径
    current_file : str
        电流数据文件路径
    length : int
        数据长度（默认27374）

    Returns:
    --------
    tuple : (Measured_Voltage, Measured_Current, Measured_SOC)
    """
    # 加载电压和电流数据
    voltage_data = loadmat(voltage_file)
    current_data = loadmat(current_file)

    # 提取数据（根据实际.mat文件的键名调整）
    # MATLAB中的变量名通常保留在.mat文件中
    voltage_key = [k for k in voltage_data.keys() if not k.startswith('__')][0]
    current_key = [k for k in current_data.keys() if not k.startswith('__')][0]

    Measured_Voltage = voltage_data[voltage_key].flatten()[:length]
    Measured_Current = current_data[current_key].flatten()[:length] * 100 / 112

    # 计算SOC（库伦计数法）
    nominalCap = 230  # 额定容量 230Ah
    Measured_SOC = np.zeros(length)
    Measured_SOC[0] = 0.96  # 初始SOC

    for i in range(length - 1):
        Measured_SOC[i + 1] = Measured_SOC[i] - Measured_Current[i] / (nominalCap * 3600 / 112)
        if Measured_SOC[i + 1] < 0:
            Measured_SOC[i + 1] = 0

    return Measured_Voltage, Measured_Current, Measured_SOC


def plot_soc_comparison(Measured_SOC, SOC_Estimated, save_path=None):
    """
    绘制SOC对比图

    Parameters:
    -----------
    Measured_SOC : np.array
        库伦计数SOC
    SOC_Estimated : np.array
        估计的SOC
    save_path : str, optional
        保存图片的路径
    """
    plt.figure(figsize=(10, 6))
    plt.plot(Measured_SOC * 100, linewidth=2, label='Coulomb Counting')
    plt.plot(SOC_Estimated * 100, linewidth=2, label='Estimated AEKF')
    plt.ylabel('SOC [%]', fontsize=12, fontweight='bold')
    plt.xlabel('Time [/1s]', fontsize=12, fontweight='bold')
    plt.legend()
    plt.grid(True, which='both', alpha=0.3)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300)
    plt.show()


def plot_soc_error(Measured_SOC, SOC_Estimated, save_path=None):
    """
    绘制SOC误差图

    Parameters:
    -----------
    Measured_SOC : np.array
        库伦计数SOC
    SOC_Estimated : np.array
        估计的SOC
    save_path : str, optional
        保存图片的路径
    """
    # 确保长度一致
    min_len = min(len(Measured_SOC), len(SOC_Estimated))
    error = (Measured_SOC[:min_len] - SOC_Estimated[:min_len]) * 100

    plt.figure(figsize=(10, 6))
    plt.plot(error, linewidth=2, label='SOC_AEKF Error')
    plt.ylabel('SOC Error [%]', fontsize=12, fontweight='bold')
    plt.xlabel('Time [/1s]', fontsize=12, fontweight='bold')
    plt.legend()
    plt.grid(True, which='both', alpha=0.3)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300)
    plt.show()


def plot_voltage_comparison(Vt_Actual, Vt_Estimated, save_path=None):
    """
    绘制端电压对比图

    Parameters:
    -----------
    Vt_Actual : np.array
        实际测量电压
    Vt_Estimated : np.array
        估计的端电压
    save_path : str, optional
        保存图片的路径
    """
    plt.figure(figsize=(10, 6))
    plt.plot(Vt_Actual, linewidth=2, label='Measured Voltage')
    plt.plot(Vt_Estimated, linewidth=2, label='Estimated Voltage')
    plt.ylabel('Voltage [V]', fontsize=12, fontweight='bold')
    plt.xlabel('Time [/1s]', fontsize=12, fontweight='bold')
    plt.legend()
    plt.grid(True, which='both', alpha=0.3)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300)
    plt.show()


def plot_voltage_error(Vt_Error, save_path=None):
    """
    绘制端电压误差图

    Parameters:
    -----------
    Vt_Error : np.array
        端电压误差
    save_path : str, optional
        保存图片的路径
    """
    plt.figure(figsize=(10, 6))
    plt.plot(Vt_Error, linewidth=2, label='Voltage Error')
    plt.ylabel('Voltage Error [V]', fontsize=12, fontweight='bold')
    plt.xlabel('Time [/1s]', fontsize=12, fontweight='bold')
    plt.legend()
    plt.grid(True, which='both', alpha=0.3)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=300)
    plt.show()


def evaluate_performance(y_true, y_pred):
    """
    综合评估模型性能

    Parameters:
    -----------
    y_true : np.array
        真实值
    y_pred : np.array
        预测值

    Returns:
    --------
    dict : 包含多个性能指标的字典
    """
    # 确保长度一致
    min_len = min(len(y_true), len(y_pred))
    y_true = y_true[:min_len]
    y_pred = y_pred[:min_len]

    # 计算误差
    error = y_true - y_pred

    # RMSE
    rmse_value = np.sqrt(np.mean(error ** 2))

    # MSE
    mse_value = np.mean(error ** 2)

    # MAE
    mae_value = np.mean(np.abs(error))

    # MAPE
    mape_value = np.mean(np.abs(error / (y_true + 1e-10))) * 100

    # Max Error
    max_error = np.max(np.abs(error))

    # R²
    ss_res = np.sum(error ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    r2_value = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

    results = {
        'RMSE': rmse_value,
        'MSE': mse_value,
        'MAE': mae_value,
        'MAPE': mape_value,
        'Max_Error': max_error,
        'R2': r2_value
    }

    # 打印结果
    print("\n=== Performance Metrics ===")
    print(f"RMSE:       {rmse_value:.6f}")
    print(f"MSE:        {mse_value:.6f}")
    print(f"MAE:        {mae_value:.6f}")
    print(f"MAPE:       {mape_value:.2f}%")
    print(f"Max Error:  {max_error:.6f}")
    print(f"R2:         {r2_value:.6f}")
    print("=" * 25)

    return results
