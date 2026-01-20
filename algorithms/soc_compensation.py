"""
SOC平台期补偿后处理模块
=======================
独立于AEKF算法的补偿逻辑，作为后处理步骤应用

作者: Claude
日期: 2026-01-14
"""

import numpy as np
import yaml
from pathlib import Path


class SOCCompensationProcessor:
    """
    SOC补偿后处理器

    功能:
    1. 从配置文件加载补偿策略和平台期范围
    2. 对AEKF输出的SOC序列应用补偿
    3. 保持AEKF算法完全独立
    """

    def __init__(self, config_path='config/compensation_config.yaml'):
        """
        初始化补偿处理器

        Parameters:
        -----------
        config_path : str
            补偿配置文件路径
        """
        self.config = self._load_config(config_path)

        # 补偿策略
        self.strategy = self.config['compensation_strategy']

        # 平台期检测配置
        detection_cfg = self.config['plateau_detection']
        self.detection_enabled = detection_cfg['enabled']
        self.verbose = detection_cfg.get('verbose', False)

        # 加载平台期范围
        self.plateau_ranges = []
        if self.detection_enabled:
            preset_cfg = detection_cfg.get('preset_detection', {})
            plateau_config_file = preset_cfg.get('config_file', 'config/plateau_ranges.yaml')
            self.plateau_ranges = self._load_plateau_ranges(plateau_config_file)

        # 加载补偿模型参数
        if self.strategy == 'linear':
            params = self.config['linear_model']['params']
            self.a = params['a']
            self.b = params['b']
        elif self.strategy == 'exponential':
            params = self.config['exponential_model']['params']
            # 支持双指数模型和单指数模型
            if 'a1' in params and 'a2' in params:
                # 双指数模型: ΔQ(t) = a1*exp(-b1*t) + a2*exp(-b2*t)
                self.a1 = params['a1']
                self.b1 = params['b1']
                self.a2 = params['a2']
                self.b2 = params['b2']
                self.use_dual_exp = True
            else:
                # 单指数模型: ΔQ(t) = a*exp(-b*t) + c
                self.a = params['a']
                self.b_exp = params['b']
                self.c = params['c']
                self.use_dual_exp = False

        # 统计信息
        self.stats = {
            'total_compensations': 0,
            'compensation_values': [],
            'plateau_count': len(self.plateau_ranges)
        }

        if self.verbose:
            print(f"\n{'='*60}")
            print(f"SOC补偿后处理器已初始化")
            print(f"{'='*60}")
            print(f"补偿策略: {self._get_strategy_name()}")
            print(f"平台期检测: {'启用' if self.detection_enabled else '禁用'}")
            if self.detection_enabled:
                print(f"  检测到 {len(self.plateau_ranges)} 个预设平台期:")
                for i, pr in enumerate(self.plateau_ranges):
                    print(f"    平台期#{i+1}: {pr['start']}s - {pr['end']}s (持续{pr['duration']}秒)")
            print(f"{'='*60}\n")

    def _load_config(self, config_path):
        """加载配置文件"""
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")

        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _load_plateau_ranges(self, plateau_config_path):
        """加载平台期范围配置"""
        config_file = Path(plateau_config_path)
        if not config_file.exists():
            print(f"警告: 平台期配置文件不存在: {plateau_config_path}")
            return []

        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        return config.get('plateau_ranges', [])

    def _get_strategy_name(self):
        """获取策略名称"""
        names = {
            'none': '无补偿 (原始AEKF)',
            'linear': '线性补偿模型',
            'exponential': '指数衰减补偿模型'
        }
        return names.get(self.strategy, '未知策略')

    def _calculate_compensation(self, time_in_plateau):
        """
        计算补偿值

        Parameters:
        -----------
        time_in_plateau : int
            在平台期内的时间（秒）

        Returns:
        --------
        float : 补偿值 (ΔQ)
        """
        if self.strategy == 'linear':
            return self.a * time_in_plateau + self.b
        elif self.strategy == 'exponential':
            if self.use_dual_exp:
                # 双指数模型: ΔQ(t) = a1*exp(-b1*t) + a2*exp(-b2*t)
                term1 = self.a1 * np.exp(-self.b1 * time_in_plateau)
                term2 = self.a2 * np.exp(-self.b2 * time_in_plateau)
                return term1 + term2
            else:
                # 单指数模型: ΔQ(t) = a*exp(-b*t) + c
                return self.a * np.exp(-self.b_exp * time_in_plateau) + self.c
        else:
            return 0.0

    def apply_compensation(self, soc_estimated, time_array=None, in_plateau_override=None):
        """
        对SOC估计序列应用补偿

        Parameters:
        -----------
        soc_estimated : np.ndarray
            AEKF估计的SOC序列 (shape: (N,))
        time_array : np.ndarray, optional
            时间数组（秒），如果不提供则假设从0开始以1秒为间隔
        in_plateau_override : np.ndarray, optional
            在线检测的平台期掩码 (bool数组)，如果提供则覆盖预设平台期

        Returns:
        --------
        dict : 包含以下键的字典
            - 'soc_original': 原始SOC (不变)
            - 'soc_compensated': 补偿后的SOC
            - 'compensation_applied': 每个时间步的补偿值
            - 'in_plateau': 每个时间步是否在平台期 (bool数组)
        """
        # 策略检查
        if self.strategy == 'none' or not self.detection_enabled:
            if self.verbose:
                print("补偿策略为'none'或平台期检测未启用，返回原始SOC")
            return {
                'soc_original': soc_estimated,
                'soc_compensated': soc_estimated.copy(),
                'compensation_applied': np.zeros_like(soc_estimated),
                'in_plateau': np.zeros(len(soc_estimated), dtype=bool)
            }

        # 初始化
        N = len(soc_estimated)
        if time_array is None:
            time_array = np.arange(N)

        soc_compensated = soc_estimated.copy()
        compensation_applied = np.zeros(N)
        in_plateau_mask = np.zeros(N, dtype=bool)

        # 如果提供了在线检测结果，使用在线检测的平台期
        if in_plateau_override is not None:
            in_plateau_mask = in_plateau_override.astype(bool)

            # 找到所有连续的平台期区间（处理可能的不连续情况）
            plateau_indices = np.where(in_plateau_mask)[0]
            if len(plateau_indices) > 0:
                # 识别不连续的平台期区间
                segments = []
                segment_start = plateau_indices[0]

                for i in range(1, len(plateau_indices)):
                    # 如果当前索引与前一个索引不连续（间隔>1），则划分为新区间
                    if plateau_indices[i] - plateau_indices[i-1] > 1:
                        segments.append((segment_start, plateau_indices[i-1]))
                        segment_start = plateau_indices[i]

                # 添加最后一个区间
                segments.append((segment_start, plateau_indices[-1]))

                # 过滤掉太短的区间（最小持续时间阈值：1000秒）
                # 这样可以忽略短暂的误检，只保留主平台期
                min_segment_duration = 1000  # 秒
                filtered_segments = []
                for seg_start, seg_end in segments:
                    duration = seg_end - seg_start + 1
                    if duration >= min_segment_duration:
                        filtered_segments.append((seg_start, seg_end))
                    elif self.verbose:
                        print(f"  忽略过短的平台期区间: {seg_start}-{seg_end} 秒 (持续 {duration} 秒 < {min_segment_duration} 秒)")

                segments = filtered_segments

                if self.verbose and len(segments) > 0:
                    print(f"  应用补偿到 {len(segments)} 个主平台期区间:")
                    for i, (start, end) in enumerate(segments, 1):
                        print(f"    区间#{i}: {start}-{end} 秒 (持续 {end-start+1} 秒)")

                # 对每个连续区间独立应用补偿（每个区间从time_in_plateau=0开始）
                for seg_start_idx, seg_end_idx in segments:
                    seg_indices = plateau_indices[(plateau_indices >= seg_start_idx) &
                                                   (plateau_indices <= seg_end_idx)]

                    for i, idx in enumerate(seg_indices):
                        time_in_plateau = i  # 当前区间内的时间步数（从0开始）
                        delta_soc = self._calculate_compensation(time_in_plateau)

                        # 应用补偿（从SOC中减去误差）
                        soc_compensated[idx] = soc_estimated[idx] - delta_soc
                        compensation_applied[idx] = delta_soc

                        # 统计
                        self.stats['total_compensations'] += 1
                        self.stats['compensation_values'].append(delta_soc)
        else:
            # 使用预设平台期范围
            # 对每个平台期应用补偿
            for plateau in self.plateau_ranges:
                start_time = plateau['start']
                end_time = plateau['end']

                # 找到该平台期内的所有时间点
                plateau_mask = (time_array >= start_time) & (time_array <= end_time)
                plateau_indices = np.where(plateau_mask)[0]

                if len(plateau_indices) == 0:
                    continue

                # 对平台期内的每个点计算补偿
                for idx in plateau_indices:
                    t = time_array[idx]
                    time_in_plateau = t - start_time

                    # 计算补偿值
                    delta_soc = self._calculate_compensation(time_in_plateau)

                    # 应用补偿（从SOC中减去误差）
                    soc_compensated[idx] = soc_estimated[idx] - delta_soc
                    compensation_applied[idx] = delta_soc
                    in_plateau_mask[idx] = True

                    # 统计
                    self.stats['total_compensations'] += 1
                    self.stats['compensation_values'].append(delta_soc)

        # 限制SOC在有效范围内
        soc_compensated = np.clip(soc_compensated, 0, 1)

        return {
            'soc_original': soc_estimated,
            'soc_compensated': soc_compensated,
            'compensation_applied': compensation_applied,
            'in_plateau': in_plateau_mask
        }

    def get_statistics(self):
        """
        获取补偿统计信息

        Returns:
        --------
        dict : 统计信息
        """
        stats = {
            'strategy': self._get_strategy_name(),
            'plateau_count': self.stats['plateau_count'],
            'total_compensations': self.stats['total_compensations']
        }

        if len(self.stats['compensation_values']) > 0:
            comp_values = np.array(self.stats['compensation_values'])
            stats['avg_compensation'] = np.mean(comp_values)
            stats['max_compensation'] = np.max(np.abs(comp_values))
            stats['compensation_std'] = np.std(comp_values)

        return stats

    def print_statistics(self):
        """打印统计信息"""
        stats = self.get_statistics()

        print(f"\n{'='*60}")
        print(f"SOC补偿后处理统计")
        print(f"{'='*60}")
        print(f"补偿策略: {stats['strategy']}")
        print(f"预设平台期数量: {stats['plateau_count']}")
        print(f"总补偿次数: {stats['total_compensations']}")

        if 'avg_compensation' in stats:
            print(f"平均补偿量: {stats['avg_compensation']*100:.4f}%")
            print(f"最大补偿量: {stats['max_compensation']*100:.4f}%")
            print(f"补偿量标准差: {stats['compensation_std']*100:.4f}%")

        print(f"{'='*60}\n")


def test_compensation_processor():
    """测试补偿处理器"""
    print("\n测试SOC补偿后处理器\n")

    # 创建处理器
    processor = SOCCompensationProcessor('config/compensation_config.yaml')

    # 模拟AEKF输出的SOC序列
    N = 20000
    time_array = np.arange(N)

    # 模拟SOC下降（带平台期误差）
    soc_estimated = np.linspace(0.96, 0.1, N)

    # 在平台期内添加误差（模拟AEKF在平台期的高估）
    plateau_start = 12846
    plateau_end = 19517
    plateau_mask = (time_array >= plateau_start) & (time_array <= plateau_end)
    soc_estimated[plateau_mask] += 0.01  # 模拟1%的高估

    # 应用补偿
    result = processor.apply_compensation(soc_estimated, time_array)

    # 打印结果
    processor.print_statistics()

    # 显示补偿前后的对比
    print("补偿效果示例（平台期中部）:")
    mid_plateau = (plateau_start + plateau_end) // 2
    for t in range(mid_plateau, mid_plateau + 10):
        idx = t
        print(f"  t={t}s: SOC_original={result['soc_original'][idx]:.6f} → "
              f"SOC_compensated={result['soc_compensated'][idx]:.6f} "
              f"(Δ={result['compensation_applied'][idx]:.6f})")


if __name__ == '__main__':
    test_compensation_processor()
