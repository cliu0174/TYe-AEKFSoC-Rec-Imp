"""
AEKF参数优化主程序
==================
使用Optuna（贝叶斯优化）自动搜索最优噪声协方差参数

优化目标：
- 最小化 RMSE
- 保证统计一致性（NIS ≈ 1）
- 防止滤波器退化为CC
- 提升鲁棒性

使用方法：
    python optimize_parameters.py --trials 100

作者：Claude
日期：2026-01-20
"""

import os
import sys
import argparse
import numpy as np
import optuna
from optuna.visualization import plot_optimization_history, plot_param_importances
import matplotlib.pyplot as plt
from datetime import datetime

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from algorithms.aekf_soc_estimation import AEKF_SOC
from algorithms.parameter_optimizer import ParameterOptimizer
from utils.data_loader import load_dst_data


class OptunaOptimizer:
    """
    Optuna优化器包装类
    """

    def __init__(self,
                 n_trials: int = 100,
                 output_dir: str = 'output/optimization',
                 fast_mode: bool = False):
        """
        初始化优化器

        参数:
            n_trials: 优化试验次数
            output_dir: 输出目录
            fast_mode: 快速模式（减少鲁棒性测试）
        """
        self.n_trials = n_trials
        self.output_dir = output_dir
        self.fast_mode = fast_mode
        self.optimizer = ParameterOptimizer()

        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)

        # 加载数据
        print("\n[1/5] 加载数据...")
        data = load_dst_data()
        self.current = data['current']
        self.voltage = data['voltage']
        self.soc_true = data['soc']
        print(f"  数据长度: {len(self.current)} 秒")

        # 目标函数权重
        if fast_mode:
            # 快速模式：降低鲁棒性权重
            self.weights = {
                'rmse': 1.0,      # RMSE权重
                'nis': 0.2,       # NIS权重（统计一致性）
                'kalman': 5.0,    # 卡尔曼增益惩罚权重（防退化）
                'robust': 0.1     # 鲁棒性权重（降低）
            }
            print("  [快速模式] 已降低鲁棒性测试权重")
        else:
            self.weights = {
                'rmse': 1.0,      # RMSE权重
                'nis': 0.2,       # NIS权重（统计一致性）
                'kalman': 5.0,    # 卡尔曼增益惩罚权重（防退化）
                'robust': 0.5     # 鲁棒性权重
            }

        # 当前参数（用于比较）
        self.current_params = {
            'sigma_v': 0.02,      # 20 mV
            'sigma_soc': 0.0063,  # 0.63%
            'sigma_r': 0.014      # 14 mV
        }

    def objective(self, trial: optuna.Trial) -> float:
        """
        Optuna目标函数

        参数:
            trial: Optuna试验对象

        返回:
            float: 目标函数值（越小越好）
        """
        # 1. 采样参数（对数空间 - 缩小范围避免数值不稳定）
        sigma_v_mv = trial.suggest_float('sigma_v_mV', 5, 100, log=True)  # 5-100 mV
        sigma_soc_pct = trial.suggest_float('sigma_soc_percent', 0.1, 3.0, log=True)  # 0.1-3%
        sigma_r_mv = trial.suggest_float('sigma_r_mV', 5, 50, log=True)  # 5-50 mV

        # 2. 转换单位
        sigma_v = sigma_v_mv / 1000  # mV → V
        sigma_soc = sigma_soc_pct / 100  # % → 无量纲
        sigma_r = sigma_r_mv / 1000  # mV → V

        # 3. 评估目标函数
        try:
            J, metrics = self.optimizer.evaluate_objective(
                sigma_v=sigma_v,
                sigma_soc=sigma_soc,
                sigma_r=sigma_r,
                aekf_class=AEKF_SOC,
                measured_current=self.current,
                measured_voltage=self.voltage,
                measured_soc=self.soc_true,
                weights=self.weights,
                verbose=False
            )

            # 4. 记录额外信息（用于后续分析）
            trial.set_user_attr('rmse_normal', metrics['rmse_normal'])
            trial.set_user_attr('nis_mean', metrics['nis_mean'])
            trial.set_user_attr('K_mean', metrics['K_mean'])
            trial.set_user_attr('rmse_robust', metrics['rmse_robust_mean'])
            trial.set_user_attr('is_degenerate', metrics['is_degenerate'])

            return J

        except Exception as e:
            print(f"\n[错误] Trial {trial.number} 失败: {e}")
            return float('inf')  # 返回无穷大表示失败

    def run_optimization(self):
        """运行优化"""
        print(f"\n[2/5] 开始参数优化（共 {self.n_trials} 次试验）...")
        print(f"  当前参数: σ_V={self.current_params['sigma_v']*1000:.2f}mV, "
              f"σ_SOC={self.current_params['sigma_soc']*100:.2f}%, "
              f"σ_R={self.current_params['sigma_r']*1000:.2f}mV")

        # 评估当前参数
        print("\n  评估当前参数...")
        J_current, metrics_current = self.optimizer.evaluate_objective(
            sigma_v=self.current_params['sigma_v'],
            sigma_soc=self.current_params['sigma_soc'],
            sigma_r=self.current_params['sigma_r'],
            aekf_class=AEKF_SOC,
            measured_current=self.current,
            measured_voltage=self.voltage,
            measured_soc=self.soc_true,
            weights=self.weights,
            verbose=True
        )
        print(f"\n  当前参数目标函数值: J = {J_current:.6f}")

        # 创建Optuna study
        study = optuna.create_study(
            direction='minimize',
            sampler=optuna.samplers.TPESampler(seed=42),  # 贝叶斯优化
            study_name='AEKF_Parameter_Optimization'
        )

        # 运行优化（带进度条）
        study.optimize(
            self.objective,
            n_trials=self.n_trials,
            show_progress_bar=True
        )

        # 保存结果
        self.study = study
        self.J_current = J_current
        self.metrics_current = metrics_current

        return study

    def analyze_results(self):
        """分析优化结果"""
        print("\n[3/5] 分析优化结果...")

        study = self.study
        best_params = study.best_params
        best_value = study.best_value

        # 打印最优参数
        print("\n" + "="*60)
        print("优化完成！")
        print("="*60)

        print(f"\n最优参数:")
        print(f"  σ_V:   {best_params['sigma_v_mV']:.2f} mV")
        print(f"  σ_SOC: {best_params['sigma_soc_percent']:.3f} %")
        print(f"  σ_R:   {best_params['sigma_r_mV']:.2f} mV")

        print(f"\n对应的协方差矩阵值:")
        sigma_v = best_params['sigma_v_mV'] / 1000
        sigma_soc = best_params['sigma_soc_percent'] / 100
        sigma_r = best_params['sigma_r_mV'] / 1000
        print(f"  R_x = {sigma_v**2:.6e}")
        print(f"  Q[0,0] = {sigma_soc**2:.6e}")
        print(f"  Q[1,1] = Q[2,2] = {sigma_r**2:.6e}")

        print(f"\n目标函数值:")
        print(f"  当前: J = {self.J_current:.6f}")
        print(f"  最优: J = {best_value:.6f}")
        print(f"  改善: {(self.J_current - best_value) / self.J_current * 100:.2f}%")

        # 获取最优试验的详细指标
        best_trial = study.best_trial
        print(f"\n详细指标（最优参数）:")
        print(f"  RMSE_normal:  {best_trial.user_attrs['rmse_normal']:.6f}")
        print(f"  NIS:          {best_trial.user_attrs['nis_mean']:.3f}")
        print(f"  K_mean:       {best_trial.user_attrs['K_mean']:.4f}")
        print(f"  RMSE_robust:  {best_trial.user_attrs['rmse_robust']:.6f}")
        print(f"  是否退化:     {best_trial.user_attrs['is_degenerate']}")

        print(f"\n详细指标（当前参数）:")
        print(f"  RMSE_normal:  {self.metrics_current['rmse_normal']:.6f}")
        print(f"  NIS:          {self.metrics_current['nis_mean']:.3f}")
        print(f"  K_mean:       {self.metrics_current['K_mean']:.4f}")
        print(f"  RMSE_robust:  {self.metrics_current['rmse_robust_mean']:.6f}")
        print(f"  是否退化:     {self.metrics_current['is_degenerate']}")

        # RMSE改善
        rmse_improvement = (self.metrics_current['rmse_normal'] -
                           best_trial.user_attrs['rmse_normal']) / \
                          self.metrics_current['rmse_normal'] * 100
        print(f"\nRMSE改善: {rmse_improvement:.2f}%")

        # 保存结果到文件
        result_file = os.path.join(self.output_dir, 'optimization_results.txt')
        with open(result_file, 'w', encoding='utf-8') as f:
            f.write("AEKF参数优化结果\n")
            f.write("="*60 + "\n")
            f.write(f"优化时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"试验次数: {self.n_trials}\n\n")

            f.write("最优参数:\n")
            f.write(f"  σ_V:   {best_params['sigma_v_mV']:.2f} mV\n")
            f.write(f"  σ_SOC: {best_params['sigma_soc_percent']:.3f} %\n")
            f.write(f"  σ_R:   {best_params['sigma_r_mV']:.2f} mV\n\n")

            f.write("协方差矩阵值:\n")
            f.write(f"  R_x = {sigma_v**2:.6e}\n")
            f.write(f"  Q[0,0] = {sigma_soc**2:.6e}\n")
            f.write(f"  Q[1,1] = Q[2,2] = {sigma_r**2:.6e}\n\n")

            f.write(f"目标函数改善: {(self.J_current - best_value) / self.J_current * 100:.2f}%\n")
            f.write(f"RMSE改善: {rmse_improvement:.2f}%\n")

        print(f"\n结果已保存到: {result_file}")

        return best_params

    def visualize_results(self):
        """可视化优化结果"""
        print("\n[4/5] 生成可视化图表...")

        study = self.study

        # 创建图表
        fig = plt.figure(figsize=(16, 10))

        # 1. 优化历史
        ax1 = plt.subplot(2, 3, 1)
        values = [trial.value for trial in study.trials if trial.value != float('inf')]
        ax1.plot(values, alpha=0.6, linewidth=1)
        ax1.axhline(self.J_current, color='r', linestyle='--', label='当前参数')
        ax1.set_xlabel('Trial')
        ax1.set_ylabel('Objective Value')
        ax1.set_title('优化历史')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # 2. 参数分布 - sigma_v
        ax2 = plt.subplot(2, 3, 2)
        sigma_v_values = [trial.params['sigma_v_mV'] for trial in study.trials
                         if trial.value != float('inf')]
        obj_values = [trial.value for trial in study.trials if trial.value != float('inf')]
        scatter = ax2.scatter(sigma_v_values, obj_values, c=obj_values,
                            cmap='viridis', alpha=0.6, s=30)
        ax2.axvline(self.current_params['sigma_v'] * 1000, color='r',
                   linestyle='--', label='当前值')
        ax2.axvline(study.best_params['sigma_v_mV'], color='g',
                   linestyle='--', label='最优值')
        ax2.set_xlabel('σ_V (mV)')
        ax2.set_ylabel('Objective Value')
        ax2.set_title('σ_V 参数分布')
        ax2.set_xscale('log')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        # 3. 参数分布 - sigma_soc
        ax3 = plt.subplot(2, 3, 3)
        sigma_soc_values = [trial.params['sigma_soc_percent'] for trial in study.trials
                           if trial.value != float('inf')]
        ax3.scatter(sigma_soc_values, obj_values, c=obj_values,
                   cmap='viridis', alpha=0.6, s=30)
        ax3.axvline(self.current_params['sigma_soc'] * 100, color='r',
                   linestyle='--', label='当前值')
        ax3.axvline(study.best_params['sigma_soc_percent'], color='g',
                   linestyle='--', label='最优值')
        ax3.set_xlabel('σ_SOC (%)')
        ax3.set_ylabel('Objective Value')
        ax3.set_title('σ_SOC 参数分布')
        ax3.set_xscale('log')
        ax3.legend()
        ax3.grid(True, alpha=0.3)

        # 4. 参数分布 - sigma_r
        ax4 = plt.subplot(2, 3, 4)
        sigma_r_values = [trial.params['sigma_r_mV'] for trial in study.trials
                         if trial.value != float('inf')]
        ax4.scatter(sigma_r_values, obj_values, c=obj_values,
                   cmap='viridis', alpha=0.6, s=30)
        ax4.axvline(self.current_params['sigma_r'] * 1000, color='r',
                   linestyle='--', label='当前值')
        ax4.axvline(study.best_params['sigma_r_mV'], color='g',
                   linestyle='--', label='最优值')
        ax4.set_xlabel('σ_R (mV)')
        ax4.set_ylabel('Objective Value')
        ax4.set_title('σ_R 参数分布')
        ax4.set_xscale('log')
        ax4.legend()
        ax4.grid(True, alpha=0.3)

        # 5. RMSE对比
        ax5 = plt.subplot(2, 3, 5)
        rmse_current = self.metrics_current['rmse_normal']
        rmse_best = study.best_trial.user_attrs['rmse_normal']
        bars = ax5.bar(['当前参数', '最优参数'], [rmse_current, rmse_best],
                      color=['orange', 'green'], alpha=0.7)
        ax5.set_ylabel('RMSE')
        ax5.set_title('RMSE 对比')
        ax5.grid(True, alpha=0.3, axis='y')
        for bar in bars:
            height = bar.get_height()
            ax5.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.6f}', ha='center', va='bottom')

        # 6. 各指标对比雷达图
        ax6 = plt.subplot(2, 3, 6, projection='polar')
        categories = ['RMSE', 'NIS偏差', 'K增益', 'RMSE鲁棒']
        current_values = [
            self.metrics_current['rmse_normal'] / rmse_current,  # 归一化
            abs(self.metrics_current['nis_mean'] - 1) / 1.0,
            self.metrics_current['K_mean'] / 0.1,
            self.metrics_current['rmse_robust_mean'] / rmse_current
        ]
        best_values = [
            rmse_best / rmse_current,
            abs(study.best_trial.user_attrs['nis_mean'] - 1) / 1.0,
            study.best_trial.user_attrs['K_mean'] / 0.1,
            study.best_trial.user_attrs['rmse_robust'] / rmse_current
        ]

        angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
        current_values += current_values[:1]
        best_values += best_values[:1]
        angles += angles[:1]

        ax6.plot(angles, current_values, 'o-', linewidth=2, label='当前参数', color='orange')
        ax6.fill(angles, current_values, alpha=0.25, color='orange')
        ax6.plot(angles, best_values, 'o-', linewidth=2, label='最优参数', color='green')
        ax6.fill(angles, best_values, alpha=0.25, color='green')
        ax6.set_xticks(angles[:-1])
        ax6.set_xticklabels(categories)
        ax6.set_title('多指标对比（归一化）')
        ax6.legend(loc='upper right', bbox_to_anchor=(1.3, 1.0))
        ax6.grid(True)

        plt.tight_layout()

        # 保存图表
        plot_file = os.path.join(self.output_dir, 'optimization_analysis.png')
        plt.savefig(plot_file, dpi=300, bbox_inches='tight')
        print(f"  可视化图表已保存: {plot_file}")

        plt.close()

    def save_best_params_to_code(self, best_params: dict):
        """生成最优参数代码片段"""
        print("\n[5/5] 生成参数代码...")

        sigma_v = best_params['sigma_v_mV'] / 1000
        sigma_soc = best_params['sigma_soc_percent'] / 100
        sigma_r = best_params['sigma_r_mV'] / 1000

        code = f"""
# ============================================================
# AEKF 最优噪声参数（优化后）
# ============================================================
# 优化时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
# 优化方法: Optuna (Bayesian Optimization)
# 试验次数: {self.n_trials}
# ============================================================

# 测量噪声协方差（方差）
self.R_x = {sigma_v**2:.6e}  # σ_V = {best_params['sigma_v_mV']:.2f} mV

# 过程噪声协方差矩阵（方差）
self.Q_x = np.array([
    [{sigma_soc**2:.6e}, 0, 0],  # σ_SOC = {best_params['sigma_soc_percent']:.3f} %
    [0, {sigma_r**2:.6e}, 0],     # σ_R1 = {best_params['sigma_r_mV']:.2f} mV
    [0, 0, {sigma_r**2:.6e}]      # σ_R2 = {best_params['sigma_r_mV']:.2f} mV
])

# ============================================================
# 性能改善:
#   RMSE: {self.metrics_current['rmse_normal']:.6f} → {self.study.best_trial.user_attrs['rmse_normal']:.6f}
#   改善率: {(self.metrics_current['rmse_normal'] - self.study.best_trial.user_attrs['rmse_normal']) / self.metrics_current['rmse_normal'] * 100:.2f}%
# ============================================================
"""

        code_file = os.path.join(self.output_dir, 'optimized_parameters.py')
        with open(code_file, 'w', encoding='utf-8') as f:
            f.write(code)

        print(f"  最优参数代码已保存: {code_file}")
        print("\n你可以复制以下代码到 aekf_soc_estimation.py 的初始化部分:")
        print(code)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='AEKF参数优化')
    parser.add_argument('--trials', type=int, default=100,
                       help='优化试验次数（默认：100）')
    parser.add_argument('--output', type=str, default='output/optimization',
                       help='输出目录（默认：output/optimization）')
    parser.add_argument('--fast', action='store_true',
                       help='快速模式（降低鲁棒性测试，加快速度）')
    args = parser.parse_args()

    print("="*60)
    print("AEKF 参数优化程序")
    print("="*60)
    print(f"试验次数: {args.trials}")
    print(f"输出目录: {args.output}")
    if args.fast:
        print("模式: 快速模式")

    # 创建优化器
    optimizer = OptunaOptimizer(n_trials=args.trials, output_dir=args.output, fast_mode=args.fast)

    # 运行优化
    study = optimizer.run_optimization()

    # 分析结果
    best_params = optimizer.analyze_results()

    # 可视化
    optimizer.visualize_results()

    # 保存代码
    optimizer.save_best_params_to_code(best_params)

    print("\n" + "="*60)
    print("优化完成！")
    print("="*60)
    print(f"\n查看结果:")
    print(f"  1. 文本结果: {args.output}/optimization_results.txt")
    print(f"  2. 可视化图表: {args.output}/optimization_analysis.png")
    print(f"  3. 参数代码: {args.output}/optimized_parameters.py")
    print("\n下一步:")
    print("  将 optimized_parameters.py 中的代码复制到 aekf_soc_estimation.py")
    print("  替换第34-40行的参数定义")


if __name__ == '__main__':
    main()
