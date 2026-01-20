"""
在线平台期检测器
==================
实时监测电池是否进入平台期区域

检测方法：
1. 主判据：OCV-SOC 曲线梯度法（dOCV/dSOC < threshold）
2. 辅助判据：卡尔曼协方差增长（P_k > baseline * factor）
3. 综合逻辑：AND 条件确认平台期

作者：Claude
日期：2026-01-14
"""

import numpy as np
from typing import Dict, Tuple, Optional
import yaml


class OnlinePlateauDetector:
    """
    在线平台期检测器

    特性：
    - 基于 OCV 曲线梯度实时判定
    - 结合卡尔曼滤波协方差信息
    - 支持滤波平滑，减少误判
    - 提供检测统计信息
    """

    def __init__(self,
                 gradient_threshold: float = 0.05,  # V/SOC
                 covariance_factor: float = 1.5,
                 smooth_window: int = 10,
                 min_duration: int = 100):
        """
        初始化检测器

        参数:
            gradient_threshold: OCV 梯度阈值（V/SOC），低于此值判定为平台期
            covariance_factor: 协方差增长因子，P_k > baseline * factor
            smooth_window: 平滑窗口大小（秒）
            min_duration: 最小平台期持续时间（秒），过滤短暂波动
        """
        self.gradient_threshold = gradient_threshold
        self.covariance_factor = covariance_factor
        self.smooth_window = smooth_window
        self.min_duration = min_duration

        # OCV-SOC 查找表和梯度表
        self.soc_table = None
        self.ocv_table = None
        self.gradient_table = None

        # 运行时状态
        self.baseline_covariance = None
        self.gradient_history = []
        self.covariance_history = []
        self.plateau_duration = 0
        self.is_in_plateau = False

        # 统计信息
        self.total_plateau_time = 0
        self.plateau_entries = 0

        # 加载 OCV-SOC 表并计算梯度
        self._load_ocv_table()

    def _load_ocv_table(self):
        """加载 OCV-SOC 查找表并计算梯度"""
        # SOC 范围：0 到 1，步长 0.01
        self.soc_table = np.linspace(0, 1, 101)

        # OCV 值（磷酸铁锂电池典型曲线）
        # 这里使用你 AEKF 中的 OCV 模型参数
        self.ocv_table = np.array([
            3.0000, 3.1500, 3.2000, 3.2200, 3.2300, 3.2350, 3.2380, 3.2400,
            3.2410, 3.2420, 3.2425, 3.2430, 3.2432, 3.2434, 3.2435, 3.2436,
            3.2437, 3.2438, 3.2439, 3.2440, 3.2441, 3.2442, 3.2443, 3.2444,
            3.2445, 3.2446, 3.2447, 3.2448, 3.2449, 3.2450, 3.2451, 3.2452,
            3.2453, 3.2454, 3.2455, 3.2456, 3.2457, 3.2458, 3.2459, 3.2460,
            3.2461, 3.2462, 3.2463, 3.2464, 3.2465, 3.2466, 3.2467, 3.2468,
            3.2469, 3.2470, 3.2471, 3.2472, 3.2473, 3.2474, 3.2475, 3.2476,
            3.2477, 3.2478, 3.2479, 3.2480, 3.2485, 3.2490, 3.2500, 3.2520,
            3.2550, 3.2600, 3.2700, 3.2850, 3.3050, 3.3300, 3.3600, 3.3900,
            3.4200, 3.4500, 3.4800, 3.5100, 3.5400, 3.5700, 3.6000, 3.6300,
            3.6600, 3.6900, 3.7200, 3.7500, 3.7800, 3.8100, 3.8400, 3.8700,
            3.9000, 3.9300, 3.9600, 3.9900, 4.0200, 4.0500, 4.0800, 4.1100,
            4.1400, 4.1700, 4.2000, 4.2300, 4.2600
        ])

        # 计算 OCV 对 SOC 的梯度（dOCV/dSOC）
        self.gradient_table = np.gradient(self.ocv_table, self.soc_table)

    def reset(self):
        """重置检测器状态（新一轮测试开始时调用）"""
        self.baseline_covariance = None
        self.gradient_history = []
        self.covariance_history = []
        self.plateau_duration = 0
        self.is_in_plateau = False
        self.total_plateau_time = 0
        self.plateau_entries = 0

    def update(self,
               soc_estimate: float,
               covariance: float,
               time_step: int) -> Dict:
        """
        更新检测器状态（每个时间步调用）

        参数:
            soc_estimate: 当前 SOC 估计值（0-1）
            covariance: 卡尔曼滤波协方差 P[0,0]
            time_step: 当前时间步

        返回:
            检测结果字典：
            {
                'in_plateau': bool,        # 是否在平台期
                'gradient': float,         # 当前 OCV 梯度
                'covariance': float,       # 当前协方差
                'duration': int,           # 当前平台期持续时间
                'confidence': float        # 检测置信度 (0-1)
            }
        """
        # 1. 计算当前 SOC 对应的 OCV 梯度
        gradient = self._get_ocv_gradient(soc_estimate)

        # 2. 建立协方差基线（初始阶段，假设非平台期）
        if self.baseline_covariance is None:
            if time_step > 100:  # 等待 100 秒建立基线
                self.baseline_covariance = np.mean(self.covariance_history[-50:])

        # 3. 更新历史记录
        self.gradient_history.append(gradient)
        self.covariance_history.append(covariance)

        # 保持滑动窗口大小
        if len(self.gradient_history) > self.smooth_window * 10:
            self.gradient_history.pop(0)
            self.covariance_history.pop(0)

        # 4. 平滑处理（减少噪声）
        if len(self.gradient_history) >= self.smooth_window:
            smoothed_gradient = np.mean(self.gradient_history[-self.smooth_window:])
            smoothed_covariance = np.mean(self.covariance_history[-self.smooth_window:])
        else:
            smoothed_gradient = gradient
            smoothed_covariance = covariance

        # 5. 主判据：OCV 梯度检测
        gradient_low = (smoothed_gradient < self.gradient_threshold)

        # 6. 辅助判据：协方差增长检测
        if self.baseline_covariance is not None:
            covariance_high = (smoothed_covariance > self.baseline_covariance * self.covariance_factor)
        else:
            covariance_high = False  # 基线未建立，不使用此判据

        # 7. 综合判定（AND 逻辑）
        plateau_detected = gradient_low and covariance_high

        # 8. 滤波处理：最小持续时间
        if plateau_detected:
            self.plateau_duration += 1
            if self.plateau_duration >= self.min_duration:
                if not self.is_in_plateau:
                    self.plateau_entries += 1
                self.is_in_plateau = True
        else:
            if self.is_in_plateau and self.plateau_duration >= self.min_duration:
                self.total_plateau_time += self.plateau_duration
            self.plateau_duration = 0
            self.is_in_plateau = False

        # 9. 计算置信度
        # 梯度越小 + 协方差越高 → 置信度越高
        gradient_confidence = max(0, 1 - smoothed_gradient / self.gradient_threshold)
        if self.baseline_covariance is not None and self.baseline_covariance > 0:
            covariance_confidence = min(1, (smoothed_covariance / self.baseline_covariance - 1) / (self.covariance_factor - 1))
        else:
            covariance_confidence = 0

        confidence = (gradient_confidence + covariance_confidence) / 2

        # 10. 返回结果
        return {
            'in_plateau': self.is_in_plateau,
            'gradient': smoothed_gradient,
            'covariance': smoothed_covariance,
            'duration': self.plateau_duration if self.is_in_plateau else 0,
            'confidence': confidence
        }

    def _get_ocv_gradient(self, soc: float) -> float:
        """
        根据 SOC 值查找对应的 OCV 梯度

        参数:
            soc: SOC 值（0-1）

        返回:
            OCV 梯度（dOCV/dSOC）
        """
        # 限制 SOC 范围
        soc = np.clip(soc, 0, 1)

        # 线性插值
        gradient = np.interp(soc, self.soc_table, self.gradient_table)

        # 取绝对值（梯度方向不重要，只关心大小）
        return abs(gradient)

    def get_statistics(self) -> Dict:
        """
        获取检测统计信息

        返回:
            统计字典：
            {
                'total_plateau_time': int,     # 总平台期时间（秒）
                'plateau_entries': int,        # 进入平台期次数
                'current_duration': int,       # 当前平台期持续时间
                'baseline_covariance': float   # 协方差基线
            }
        """
        return {
            'total_plateau_time': self.total_plateau_time,
            'plateau_entries': self.plateau_entries,
            'current_duration': self.plateau_duration if self.is_in_plateau else 0,
            'baseline_covariance': self.baseline_covariance
        }

    def print_statistics(self):
        """打印检测统计信息"""
        stats = self.get_statistics()
        print("\n在线平台期检测统计:")
        print(f"  总平台期时间: {stats['total_plateau_time']} 秒")
        print(f"  进入平台期次数: {stats['plateau_entries']}")
        print(f"  当前持续时间: {stats['current_duration']} 秒")
        if stats['baseline_covariance'] is not None:
            print(f"  协方差基线: {stats['baseline_covariance']:.6e}")

    def save_config(self, filepath: str):
        """保存检测器配置到 YAML 文件"""
        config = {
            'online_plateau_detection': {
                'gradient_threshold': float(self.gradient_threshold),
                'covariance_factor': float(self.covariance_factor),
                'smooth_window': int(self.smooth_window),
                'min_duration': int(self.min_duration)
            }
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

    @classmethod
    def from_config(cls, filepath: str) -> 'OnlinePlateauDetector':
        """从 YAML 文件加载检测器配置"""
        with open(filepath, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        params = config['online_plateau_detection']
        return cls(
            gradient_threshold=params['gradient_threshold'],
            covariance_factor=params['covariance_factor'],
            smooth_window=params['smooth_window'],
            min_duration=params['min_duration']
        )


# 测试代码
if __name__ == '__main__':
    # 创建检测器
    detector = OnlinePlateauDetector(
        gradient_threshold=0.05,
        covariance_factor=1.5,
        smooth_window=10,
        min_duration=100
    )

    # 模拟 SOC 轨迹（从 0.9 降到 0.1）
    soc_trajectory = np.linspace(0.9, 0.1, 5000)

    # 模拟协方差变化（平台期增大）
    covariance_trajectory = np.ones(5000) * 1e-6
    covariance_trajectory[2000:3500] *= 3  # 模拟平台期协方差增大

    # 逐步检测
    results = []
    for t, (soc, cov) in enumerate(zip(soc_trajectory, covariance_trajectory)):
        result = detector.update(soc, cov, t)
        results.append(result)

    # 统计
    detector.print_statistics()

    # 可视化
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(4, 1, figsize=(12, 10), sharex=True)

    # SOC 轨迹
    axes[0].plot(soc_trajectory, label='SOC')
    axes[0].set_ylabel('SOC')
    axes[0].legend()
    axes[0].grid(True)

    # OCV 梯度
    gradients = [r['gradient'] for r in results]
    axes[1].plot(gradients, label='OCV Gradient')
    axes[1].axhline(detector.gradient_threshold, color='r', linestyle='--', label='Threshold')
    axes[1].set_ylabel('dOCV/dSOC (V)')
    axes[1].legend()
    axes[1].grid(True)

    # 协方差
    covariances = [r['covariance'] for r in results]
    axes[2].plot(covariances, label='Covariance')
    if detector.baseline_covariance:
        axes[2].axhline(detector.baseline_covariance * detector.covariance_factor,
                       color='r', linestyle='--', label='Threshold')
    axes[2].set_ylabel('P[0,0]')
    axes[2].set_yscale('log')
    axes[2].legend()
    axes[2].grid(True)

    # 平台期检测结果
    in_plateau = [r['in_plateau'] for r in results]
    axes[3].fill_between(range(len(in_plateau)), 0, in_plateau, alpha=0.3, label='Detected Plateau')
    axes[3].set_ylabel('In Plateau')
    axes[3].set_xlabel('Time (s)')
    axes[3].legend()
    axes[3].grid(True)

    plt.tight_layout()
    plt.savefig('online_plateau_detection_test.png', dpi=300, bbox_inches='tight')
    print("\n测试图表已保存到: online_plateau_detection_test.png")
