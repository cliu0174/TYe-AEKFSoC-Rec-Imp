"""
参数优化模块
==================
用于优化AEKF算法的噪声协方差参数（R_x, Q_x）

优化目标：
1. 最小化 RMSE（对 CC reference）
2. 保证统计一致性（NIS ≈ 1）
3. 防止滤波器退化（K̄ > K_min）
4. 提升鲁棒性（初值误差、容量误差等场景）

作者：Claude
日期：2026-01-20
"""

import numpy as np
import copy
from typing import Dict, Tuple, Optional, List
from scipy.linalg import inv


class ParameterOptimizer:
    """
    AEKF参数优化器

    功能：
    - 计算NIS（归一化创新平方）指标
    - 计算卡尔曼增益统计
    - 生成鲁棒性验证集
    - 评估多目标函数
    """

    def __init__(self):
        """初始化优化器"""
        self.history = []  # 存储优化历史

    def calculate_nis(self,
                     results: Dict,
                     measured_voltage: np.ndarray,
                     measured_current: np.ndarray,
                     R_x: float) -> float:
        """
        计算归一化创新平方（NIS）指标

        NIS = v_k^T * S_k^(-1) * v_k
        其中：
        - v_k = y_k - ŷ_k (创新序列/innovation)
        - S_k = H * P_k * H^T + R_x (创新协方差)

        理论上，对于一致的滤波器，NIS 的期望值应该等于测量维度（这里是1）

        参数:
            results: AEKF估计结果字典
            measured_voltage: 实际测量电压
            measured_current: 实际测量电流
            R_x: 测量噪声协方差

        返回:
            float: NIS平均值
        """
        vt_estimated = results['Vt_Estimated']
        vt_error = results['Vt_Error']

        # 创新序列（innovation）
        innovations = vt_error  # v_k = y_k - ŷ_k

        # 计算NIS
        nis_values = []
        for k in range(len(innovations)):
            v_k = innovations[k]

            # 从Q历史中提取协方差
            if k < len(results['Q']) // 3:
                P_k = results['Q'][3*k:3*(k+1), :]  # 提取P_k（这里用Q_history近似）

                # 计算观测矩阵H（dOCV/dSOC, -1, -1）的形式
                # 简化：假设 H * P_k * H^T ≈ P_k[0,0]（主要是SOC的不确定性）
                S_k = P_k[0, 0] + R_x  # 创新协方差（标量）

                # NIS = v_k^T * S_k^(-1) * v_k（标量情况）
                if S_k > 1e-10 and not np.isnan(S_k) and not np.isinf(S_k):  # 避免除零和异常值
                    nis_k = (v_k ** 2) / S_k
                    # 过滤异常的NIS值
                    if not np.isnan(nis_k) and not np.isinf(nis_k) and nis_k < 1e6:
                        nis_values.append(nis_k)

        # 返回平均NIS
        if len(nis_values) > 0:
            return np.mean(nis_values)
        else:
            return 1.0  # 默认值

    def calculate_kalman_gain_stats(self,
                                    soc_estimated: np.ndarray,
                                    vt_error: np.ndarray,
                                    threshold: float = 0.01) -> Dict:
        """
        计算卡尔曼增益统计信息

        通过SOC更新量和电压误差推断卡尔曼增益的大小
        K_soc ≈ ΔSOC / Vt_error

        参数:
            soc_estimated: SOC估计序列
            vt_error: 电压误差序列
            threshold: 增益过小的阈值

        返回:
            Dict: {
                'mean': 平均增益,
                'median': 中位数增益,
                'below_threshold': 低于阈值的比例,
                'is_degenerate': 是否退化为CC
            }
        """
        # 计算SOC增量（更新量）
        soc_updates = np.diff(soc_estimated)
        vt_errors = vt_error[:-1]  # 对齐长度

        # 估算卡尔曼增益（针对SOC状态）
        kalman_gains = []
        for i in range(len(soc_updates)):
            if abs(vt_errors[i]) > 1e-6:  # 避免除零
                K_est = abs(soc_updates[i] / vt_errors[i])
                if K_est < 10:  # 过滤异常值
                    kalman_gains.append(K_est)

        if len(kalman_gains) == 0:
            return {
                'mean': 0.0,
                'median': 0.0,
                'below_threshold': 1.0,
                'is_degenerate': True
            }

        kalman_gains = np.array(kalman_gains)

        # 统计
        K_mean = np.mean(kalman_gains)
        K_median = np.median(kalman_gains)
        below_threshold_ratio = np.sum(kalman_gains < threshold) / len(kalman_gains)
        is_degenerate = K_mean < threshold

        return {
            'mean': K_mean,
            'median': K_median,
            'below_threshold': below_threshold_ratio,
            'is_degenerate': is_degenerate
        }

    def create_robustness_scenarios(self,
                                   base_config: Dict) -> List[Dict]:
        """
        创建鲁棒性验证场景

        验证场景：
        1. 初值误差：SOC_init ± 20%
        2. 容量误差：Qn ± 5%
        3. 电流偏置：I_bias ± 2A

        参数:
            base_config: 基础配置（包含SOC_Init, Qn_rated等）

        返回:
            List[Dict]: 验证场景列表
        """
        scenarios = []

        # 场景1：初值过高（+20%）
        scenarios.append({
            'name': 'init_high',
            'description': '初值过高20%',
            'SOC_Init': min(1.0, base_config.get('SOC_Init', 0.96) + 0.20),
            'Qn_rated': base_config.get('Qn_rated', 230 * 3600 / 112),
            'I_bias': 0.0
        })

        # 场景2：初值过低（-20%）
        scenarios.append({
            'name': 'init_low',
            'description': '初值过低20%',
            'SOC_Init': max(0.0, base_config.get('SOC_Init', 0.96) - 0.20),
            'Qn_rated': base_config.get('Qn_rated', 230 * 3600 / 112),
            'I_bias': 0.0
        })

        # 场景3：容量过高（+5%）
        scenarios.append({
            'name': 'capacity_high',
            'description': '容量过高5%',
            'SOC_Init': base_config.get('SOC_Init', 0.96),
            'Qn_rated': base_config.get('Qn_rated', 230 * 3600 / 112) * 1.05,
            'I_bias': 0.0
        })

        # 场景4：容量过低（-5%）
        scenarios.append({
            'name': 'capacity_low',
            'description': '容量过低5%',
            'SOC_Init': base_config.get('SOC_Init', 0.96),
            'Qn_rated': base_config.get('Qn_rated', 230 * 3600 / 112) * 0.95,
            'I_bias': 0.0
        })

        # 场景5：电流正偏置（+2A）
        scenarios.append({
            'name': 'current_bias_positive',
            'description': '电流正偏置+2A',
            'SOC_Init': base_config.get('SOC_Init', 0.96),
            'Qn_rated': base_config.get('Qn_rated', 230 * 3600 / 112),
            'I_bias': 2.0
        })

        # 场景6：电流负偏置（-2A）
        scenarios.append({
            'name': 'current_bias_negative',
            'description': '电流负偏置-2A',
            'SOC_Init': base_config.get('SOC_Init', 0.96),
            'Qn_rated': base_config.get('Qn_rated', 230 * 3600 / 112),
            'I_bias': -2.0
        })

        return scenarios

    def evaluate_objective(self,
                          sigma_v: float,
                          sigma_soc: float,
                          sigma_r: float,
                          aekf_class,
                          measured_current: np.ndarray,
                          measured_voltage: np.ndarray,
                          measured_soc: np.ndarray,
                          weights: Optional[Dict] = None,
                          verbose: bool = False) -> Tuple[float, Dict]:
        """
        评估目标函数

        J = w1*RMSE_normal + w2*|NIS-1| + w3*I(K̄<K_min) + w4*RMSE_robust

        参数:
            sigma_v: 电压测量噪声标准差（V）
            sigma_soc: SOC过程噪声标准差（无量纲）
            sigma_r: 极化电压过程噪声标准差（V）
            aekf_class: AEKF类（用于创建实例）
            measured_current: 测量电流
            measured_voltage: 测量电压
            measured_soc: 真实SOC（CC参考）
            weights: 目标函数权重 {'rmse': w1, 'nis': w2, 'kalman': w3, 'robust': w4}
            verbose: 是否打印详细信息

        返回:
            Tuple[float, Dict]: (目标函数值, 详细指标字典)
        """
        # 默认权重
        if weights is None:
            weights = {
                'rmse': 1.0,      # RMSE权重
                'nis': 0.2,       # NIS权重
                'kalman': 5.0,    # 卡尔曼增益惩罚权重
                'robust': 0.5     # 鲁棒性权重
            }

        # ====================
        # 1. 正常工况评估
        # ====================
        try:
            aekf = aekf_class(parameter_identifier='FFRLS', enable_online_detection=False)

            # 设置噪声参数（添加下限保护）
            aekf.R_x = max(sigma_v ** 2, 1e-8)  # 防止过小
            aekf.Q_x = np.diag([
                max(sigma_soc**2, 1e-10),
                max(sigma_r**2, 1e-8),
                max(sigma_r**2, 1e-8)
            ])
            aekf.P_x = aekf.Q_x.copy()  # 同步初始协方差

            # 运行估计（添加数值检查）
            results = aekf.estimate(measured_current, measured_voltage)
            soc_estimated = results['SOC_Estimated']

            # 检查结果有效性
            if np.any(np.isnan(soc_estimated)) or np.any(np.isinf(soc_estimated)):
                if verbose:
                    print("  [警告] SOC估计包含NaN或Inf，返回惩罚值")
                return 1e6, {'J': 1e6, 'error': 'NaN_or_Inf'}

            # 计算RMSE
            min_len = min(len(measured_soc) - 1, len(soc_estimated))
            soc_diff = measured_soc[:min_len] - soc_estimated[:min_len]

            # 检查差值有效性
            if np.any(np.isnan(soc_diff)) or np.any(np.isinf(soc_diff)):
                return 1e6, {'J': 1e6, 'error': 'Invalid_diff'}

            rmse_normal = np.sqrt(np.mean(soc_diff ** 2))

            # RMSE异常检查
            if rmse_normal > 0.5 or np.isnan(rmse_normal):
                if verbose:
                    print(f"  [警告] RMSE异常: {rmse_normal:.6f}")
                return 1e6, {'J': 1e6, 'error': 'Large_RMSE'}

            # 计算NIS
            nis_mean = self.calculate_nis(results, measured_voltage, measured_current, aekf.R_x)

            # NIS异常检查
            if np.isnan(nis_mean) or np.isinf(nis_mean):
                nis_mean = 10.0  # 使用惩罚值

        except Exception as e:
            if verbose:
                print(f"  [错误] 评估失败: {e}")
            return 1e6, {'J': 1e6, 'error': str(e)}
        nis_penalty = abs(nis_mean - 1.0)

        # 计算卡尔曼增益统计
        K_stats = self.calculate_kalman_gain_stats(soc_estimated, results['Vt_Error'], threshold=0.01)
        kalman_penalty = 1.0 if K_stats['is_degenerate'] else 0.0

        # ====================
        # 2. 鲁棒性场景评估（选择2个关键场景）
        # ====================
        base_config = {
            'SOC_Init': aekf.SOC_Init,
            'Qn_rated': aekf.Qn_rated
        }
        scenarios = self.create_robustness_scenarios(base_config)

        # 只测试初值误差场景（最关键）
        rmse_robust_list = []
        for scenario in scenarios[:2]:  # 只测试init_high和init_low
            try:
                aekf_robust = aekf_class(parameter_identifier='FFRLS', enable_online_detection=False)

                # 设置噪声参数（添加下限保护）
                aekf_robust.R_x = max(sigma_v ** 2, 1e-8)
                aekf_robust.Q_x = np.diag([
                    max(sigma_soc**2, 1e-10),
                    max(sigma_r**2, 1e-8),
                    max(sigma_r**2, 1e-8)
                ])
                aekf_robust.P_x = aekf_robust.Q_x.copy()

                # 设置鲁棒性场景参数
                aekf_robust.SOC_Init = scenario['SOC_Init']
                aekf_robust.X[0] = scenario['SOC_Init']
                aekf_robust.Qn_rated = scenario['Qn_rated']

                # 添加电流偏置
                current_biased = measured_current + scenario['I_bias']

                # 运行估计
                results_robust = aekf_robust.estimate(current_biased, measured_voltage)
                soc_robust = results_robust['SOC_Estimated']

                # 检查有效性
                if np.any(np.isnan(soc_robust)) or np.any(np.isinf(soc_robust)):
                    rmse_robust_list.append(1.0)  # 惩罚值
                    continue

                # 计算RMSE
                min_len_robust = min(len(measured_soc) - 1, len(soc_robust))
                soc_diff_robust = measured_soc[:min_len_robust] - soc_robust[:min_len_robust]

                if np.any(np.isnan(soc_diff_robust)) or np.any(np.isinf(soc_diff_robust)):
                    rmse_robust_list.append(1.0)
                    continue

                rmse_robust = np.sqrt(np.mean(soc_diff_robust ** 2))

                # 异常检查
                if rmse_robust > 0.5 or np.isnan(rmse_robust):
                    rmse_robust = 0.5  # 使用惩罚值

                rmse_robust_list.append(rmse_robust)

            except Exception as e:
                if verbose:
                    print(f"  [警告] 鲁棒性场景{scenario['name']}失败: {e}")
                rmse_robust_list.append(1.0)  # 使用惩罚值

        rmse_robust_mean = np.mean(rmse_robust_list) if rmse_robust_list else 1.0

        # ====================
        # 3. 组合目标函数
        # ====================
        J = (weights['rmse'] * rmse_normal +
             weights['nis'] * nis_penalty +
             weights['kalman'] * kalman_penalty +
             weights['robust'] * rmse_robust_mean)

        # 详细指标
        metrics = {
            'J': J,
            'rmse_normal': rmse_normal,
            'nis_mean': nis_mean,
            'nis_penalty': nis_penalty,
            'K_mean': K_stats['mean'],
            'K_median': K_stats['median'],
            'is_degenerate': K_stats['is_degenerate'],
            'kalman_penalty': kalman_penalty,
            'rmse_robust_mean': rmse_robust_mean,
            'rmse_robust_list': rmse_robust_list,
            'sigma_v': sigma_v,
            'sigma_soc': sigma_soc,
            'sigma_r': sigma_r
        }

        if verbose:
            print(f"\n[评估] σ_V={sigma_v*1000:.2f}mV, σ_SOC={sigma_soc*100:.2f}%, σ_R={sigma_r*1000:.2f}mV")
            print(f"  RMSE_normal: {rmse_normal:.6f}")
            print(f"  NIS: {nis_mean:.3f} (惩罚: {nis_penalty:.3f})")
            print(f"  K_mean: {K_stats['mean']:.4f} (退化: {K_stats['is_degenerate']})")
            print(f"  RMSE_robust: {rmse_robust_mean:.6f}")
            print(f"  目标函数 J: {J:.6f}")

        return J, metrics

    def save_optimization_history(self, filepath: str):
        """保存优化历史到文件"""
        import json
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.history, f, indent=2, ensure_ascii=False)

    def load_optimization_history(self, filepath: str):
        """从文件加载优化历史"""
        import json
        with open(filepath, 'r', encoding='utf-8') as f:
            self.history = json.load(f)


if __name__ == '__main__':
    print("参数优化模块已创建")
    print("使用方法: 请运行 optimize_parameters.py")
