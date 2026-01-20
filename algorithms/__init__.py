"""
MATLAB to Python 转换项目 - 算法模块
电动汽车动力电池SOC估计算法
"""

from .aekf_soc_estimation import AEKF_SOC
from .ffrls_function import FFRLS
from .ffrls_function_one_order import FFRLS_OneOrder
from .arsr_function import ARSR
from .arsr_function_one_order import ARSR_OneOrder
from .online_plateau_detector import OnlinePlateauDetector
from .soc_compensation import SOCCompensationProcessor
from .utils import (
    rmse,
    load_mat_data,
    evaluate_performance,
    plot_soc_comparison,
    plot_soc_error,
    plot_voltage_comparison,
    plot_voltage_error
)

__all__ = [
    'AEKF_SOC',
    'FFRLS',
    'FFRLS_OneOrder',
    'ARSR',
    'ARSR_OneOrder',
    'OnlinePlateauDetector',
    'SOCCompensationProcessor',
    'rmse',
    'load_mat_data',
    'evaluate_performance',
    'plot_soc_comparison',
    'plot_soc_error',
    'plot_voltage_comparison',
    'plot_voltage_error'
]
