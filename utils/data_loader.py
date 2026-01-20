"""
数据加载工具模块
================
加载DST测试数据（电压、电流）并计算参考SOC
"""

import numpy as np
from scipy.io import loadmat


def load_dst_data(voltage_file='../AFFRLS-AEKF/ludj1DST.mat',
                  current_file='../AFFRLS-AEKF/lidj1DST.mat',
                  length=27374,
                  initial_soc=0.96,
                  nominal_capacity=230):
    """
    加载DST测试数据

    Parameters:
    -----------
    voltage_file : str
        电压数据文件路径
    current_file : str
        电流数据文件路径
    length : int
        数据长度
    initial_soc : float
        初始SOC (0-1)
    nominal_capacity : float
        电池额定容量 (Ah)

    Returns:
    --------
    dict : 包含以下键的字典
        - 'voltage': 测量电压 (V)
        - 'current': 测量电流 (A)
        - 'soc': 参考SOC (库伦计数法)
        - 'time': 时间数组 (s)
    """
    try:
        # 加载MATLAB .mat文件
        voltage_data = loadmat(voltage_file)
        current_data = loadmat(current_file)

        # 提取数据（自动识别键名）
        voltage_key = [k for k in voltage_data.keys() if not k.startswith('__')][0]
        current_key = [k for k in current_data.keys() if not k.startswith('__')][0]

        voltage = voltage_data[voltage_key].flatten()[:length]
        current = current_data[current_key].flatten()[:length] * 100 / 112

        print(f"  成功加载数据文件")
        print(f"  电压文件: {voltage_file}")
        print(f"  电流文件: {current_file}")

    except FileNotFoundError as e:
        print(f"  警告: 未找到数据文件 ({e})")
        print(f"  使用模拟数据进行演示")
        # 生成模拟数据用于演示
        voltage = np.random.randn(length) * 0.1 + 3.3
        current = np.random.randn(length) * 5 + 10

    # 计算参考SOC（库伦计数法）
    soc = calculate_coulomb_counting_soc(
        current=current,
        initial_soc=initial_soc,
        nominal_capacity=nominal_capacity
    )

    # 时间数组
    time = np.arange(length)

    # 数据验证
    if np.any(np.isnan(soc)) or np.any(np.isinf(soc)):
        raise ValueError('计算的SOC包含NaN或Inf，请检查数据质量')

    return {
        'voltage': voltage,
        'current': current,
        'soc': soc,
        'time': time
    }


def calculate_coulomb_counting_soc(current, initial_soc=0.96, nominal_capacity=230):
    """
    使用库伦计数法计算SOC

    Parameters:
    -----------
    current : np.ndarray
        电流数据 (A)，充电为负，放电为正
    initial_soc : float
        初始SOC (0-1)
    nominal_capacity : float
        电池额定容量 (Ah)

    Returns:
    --------
    np.ndarray : SOC序列 (0-1)
    """
    length = len(current)
    soc = np.zeros(length)
    soc[0] = initial_soc

    # 容量换算：Ah → As
    capacity_As = nominal_capacity * 3600 / 112

    for i in range(length - 1):
        # SOC = SOC_prev - I * dt / Q_rated
        # dt = 1s，所以直接用电流值
        soc[i + 1] = soc[i] - current[i] / capacity_As

        # SOC边界约束
        soc[i + 1] = np.clip(soc[i + 1], 0, 1)

    return soc


def load_soc_estimation_results(file_path='data/socdj1DST.mat'):
    """
    加载保存的SOC估计结果

    Parameters:
    -----------
    file_path : str
        .mat文件路径

    Returns:
    --------
    dict : 包含SOC估计结果的字典
    """
    try:
        data = loadmat(file_path)

        result = {}
        for key in ['SOC_Estimated', 'SOC_Compensated', 'Compensation_Applied', 'In_Plateau']:
            if key in data:
                result[key.lower()] = data[key].flatten()

        return result

    except FileNotFoundError:
        raise FileNotFoundError(f"未找到SOC估计结果文件: {file_path}")
