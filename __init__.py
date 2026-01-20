"""
MATLAB to Python 转换项目
电动汽车动力电池SOC估计算法
"""

from .algorithms.aekf_soc_estimation import AEKF_SOC
from .algorithms.ffrls_function import FFRLS
from .algorithms.ffrls_function_one_order import FFRLS_OneOrder
from .algorithms.arsr_function import ARSR
from .algorithms.arsr_function_one_order import ARSR_OneOrder
from .algorithms.offline_model_test import OfflineModelTest
from .algorithms.utils import (
    rmse,
    load_mat_data,
    evaluate_performance,
    plot_soc_comparison,
    plot_soc_error,
    plot_voltage_comparison,
    plot_voltage_error
)

__version__ = '1.0.0'
__author__ = 'Converted from MATLAB'

__all__ = [
    'AEKF_SOC',
    'FFRLS',
    'FFRLS_OneOrder',
    'ARSR',
    'ARSR_OneOrder',
    'OfflineModelTest',
    'rmse',
    'load_mat_data',
    'evaluate_performance',
    'plot_soc_comparison',
    'plot_soc_error',
    'plot_voltage_comparison',
    'plot_voltage_error'
]
