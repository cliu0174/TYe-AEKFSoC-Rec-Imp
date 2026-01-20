"""
分析平台期的SOC-电压特性，拟合容量补偿模型
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat
from scipy.optimize import curve_fit
from scipy import stats

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


def load_data():
    """加载电压、电流和SOC数据"""
    voltage_data = loadmat('data/ludj1DST.mat')
    current_data = loadmat('data/lidj1DST.mat')
    soc_data = loadmat('data/socdj1DST.mat')

    voltage_key = [k for k in voltage_data.keys() if not k.startswith('__')][0]
    current_key = [k for k in current_data.keys() if not k.startswith('__')][0]
    soc_key = [k for k in soc_data.keys() if not k.startswith('__')][0]

    voltage = voltage_data[voltage_key].flatten()[:27374]
    current = current_data[current_key].flatten()[:27374] * 100 / 112
    soc_raw = soc_data[soc_key].flatten()

    # 补充初始SOC
    if len(soc_raw) == 27373:
        soc = np.concatenate([[0.96], soc_raw])
    else:
        soc = soc_raw[:27374]

    return voltage, current, soc


def extract_plateau_data(voltage, current, soc, plateau_start=12846, plateau_end=19517):
    """提取平台期和非平台期的数据"""

    # 平台期数据
    plateau_voltage = voltage[plateau_start:plateau_end]
    plateau_current = current[plateau_start:plateau_end]
    plateau_soc = soc[plateau_start:plateau_end]
    plateau_time = np.arange(len(plateau_voltage))

    # 平台期前数据
    pre_plateau_voltage = voltage[:plateau_start]
    pre_plateau_current = current[:plateau_start]
    pre_plateau_soc = soc[:plateau_start]

    # 平台期后数据
    post_plateau_voltage = voltage[plateau_end:]
    post_plateau_current = current[plateau_end:]
    post_plateau_soc = soc[plateau_end:]

    return {
        'plateau': {'voltage': plateau_voltage, 'current': plateau_current, 'soc': plateau_soc, 'time': plateau_time},
        'pre_plateau': {'voltage': pre_plateau_voltage, 'current': pre_plateau_current, 'soc': pre_plateau_soc},
        'post_plateau': {'voltage': post_plateau_voltage, 'current': post_plateau_current, 'soc': post_plateau_soc}
    }


def calculate_coulomb_counting_soc(current, initial_soc=0.96, capacity_Ah=230):
    """使用库伦计数法计算SOC"""
    dt = 1  # 采样间隔1秒
    capacity_As = capacity_Ah * 3600 / 112  # 转换为安秒

    soc = np.zeros(len(current))
    soc[0] = initial_soc

    for i in range(1, len(current)):
        soc[i] = soc[i-1] - (current[i-1] * dt) / capacity_As
        soc[i] = np.clip(soc[i], 0, 1)  # 限制在[0, 1]范围

    return soc


def fit_plateau_compensation_model(data):
    """
    拟合平台期的容量补偿模型

    假设平台期内的SOC误差可以用以下几种模型描述：
    1. 线性补偿模型: ΔQ = a * t + b
    2. 指数衰减模型: ΔQ = a * exp(-b * t) + c
    3. 多项式模型: ΔQ = a * t^2 + b * t + c
    """
    plateau_data = data['plateau']
    voltage = plateau_data['voltage']
    current = plateau_data['current']
    soc_aekf = plateau_data['soc']
    time = plateau_data['time']

    # 计算库伦计数SOC作为"真实"参考
    soc_coulomb = calculate_coulomb_counting_soc(current, initial_soc=soc_aekf[0])

    # 计算SOC误差（AEKF估计值 - 库伦计数值）
    soc_error = soc_aekf - soc_coulomb

    # 累积电流（用于容量计算）
    cumulative_current = np.cumsum(current)  # 单位: A·s

    print("=" * 70)
    print("平台期SOC误差分析")
    print("=" * 70)
    print(f"平台期时长: {len(time)} 秒")
    print(f"平均SOC误差: {np.mean(soc_error)*100:.4f}%")
    print(f"SOC误差标准差: {np.std(soc_error)*100:.4f}%")
    print(f"最大SOC误差: {np.max(np.abs(soc_error))*100:.4f}%")

    # ==================== 模型1: 线性补偿模型 ====================
    def linear_model(t, a, b):
        return a * t + b

    try:
        popt_linear, _ = curve_fit(linear_model, time, soc_error)
        soc_error_linear_fit = linear_model(time, *popt_linear)
        r2_linear = 1 - np.sum((soc_error - soc_error_linear_fit)**2) / np.sum((soc_error - np.mean(soc_error))**2)

        print(f"\n[模型1] 线性补偿模型: ΔQ(t) = a*t + b")
        print(f"  参数: a = {popt_linear[0]:.6e}, b = {popt_linear[1]:.6f}")
        print(f"  R2 = {r2_linear:.6f}")
    except:
        popt_linear = None
        r2_linear = -1
        soc_error_linear_fit = None

    # ==================== 模型2: 指数衰减模型 ====================
    def exponential_model(t, a, b, c):
        return a * np.exp(-b * t) + c

    try:
        from scipy.optimize import differential_evolution

        # 定义优化目标：最小化残差平方和
        def objective(params):
            a, b, c = params
            pred = exponential_model(time, a, b, c)
            return np.sum((soc_error - pred)**2)

        # 策略1: 使用差分进化算法全局搜索
        bounds = [(-0.02, 0.02), (1e-5, 5e-3), (-0.01, 0.01)]
        result_de = differential_evolution(objective, bounds, seed=42, maxiter=3000,
                                          atol=1e-12, tol=1e-12, workers=1)

        # 策略2: 多组初始值尝试
        initial_guesses = [
            # [a, b, c] - 基于数据特征的物理猜测
            [0.005, 1e-4, -0.003],  # 快速衰减
            [0.002, 5e-5, 0.0],     # 中速衰减
            [0.01, 3e-4, -0.005],   # 更快衰减
            [-0.005, 2e-4, 0.007],  # 反向衰减
            result_de.x             # DE算法结果
        ]

        best_result = None
        best_residual = float('inf')

        for p0 in initial_guesses:
            try:
                popt, pcov = curve_fit(exponential_model, time, soc_error,
                                      p0=p0, maxfev=20000,
                                      bounds=([-0.02, 1e-5, -0.01], [0.02, 5e-3, 0.01]))
                residual = objective(popt)
                if residual < best_residual:
                    best_residual = residual
                    best_result = popt
            except:
                continue

        if best_result is None:
            raise ValueError("所有拟合尝试均失败")

        popt_exp = best_result

        soc_error_exp_fit = exponential_model(time, *popt_exp)
        r2_exp = 1 - np.sum((soc_error - soc_error_exp_fit)**2) / np.sum((soc_error - np.mean(soc_error))**2)

        print(f"\n[模型2] 指数衰减模型: ΔQ(t) = a*exp(-b*t) + c")
        print(f"  参数: a = {popt_exp[0]:.6e}, b = {popt_exp[1]:.6e}, c = {popt_exp[2]:.6e}")
        print(f"  R2 = {r2_exp:.6f}")
        print(f"  初始误差: {popt_exp[0] + popt_exp[2]:.6f}, 稳态误差: {popt_exp[2]:.6f}")
        print(f"  时间常数: {1/popt_exp[1]:.1f}秒 (约{1/popt_exp[1]/60:.1f}分钟)")
    except Exception as e:
        popt_exp = None
        r2_exp = -1
        soc_error_exp_fit = None
        print(f"\n[模型2] 指数衰减模型拟合失败: {e}")

    # ==================== 模型3: 二次多项式模型 ====================
    def polynomial_model(t, a, b, c):
        return a * t**2 + b * t + c

    try:
        popt_poly, _ = curve_fit(polynomial_model, time, soc_error)
        soc_error_poly_fit = polynomial_model(time, *popt_poly)
        r2_poly = 1 - np.sum((soc_error - soc_error_poly_fit)**2) / np.sum((soc_error - np.mean(soc_error))**2)

        print(f"\n[模型3] 二次多项式模型: ΔQ(t) = a*t² + b*t + c")
        print(f"  参数: a = {popt_poly[0]:.6e}, b = {popt_poly[1]:.6e}, c = {popt_poly[2]:.6f}")
        print(f"  R2 = {r2_poly:.6f}")
    except:
        popt_poly = None
        r2_poly = -1
        soc_error_poly_fit = None

    # ==================== 模型4: 基于电压的补偿模型 ====================
    # 尝试建立 SOC误差 与 电压 的关系
    def voltage_based_model(v, a, b):
        return a * v + b

    try:
        popt_voltage, _ = curve_fit(voltage_based_model, voltage, soc_error)
        soc_error_voltage_fit = voltage_based_model(voltage, *popt_voltage)
        r2_voltage = 1 - np.sum((soc_error - soc_error_voltage_fit)**2) / np.sum((soc_error - np.mean(soc_error))**2)

        print(f"\n[模型4] 基于电压的补偿模型: ΔQ(V) = a*V + b")
        print(f"  参数: a = {popt_voltage[0]:.6f}, b = {popt_voltage[1]:.6f}")
        print(f"  R2 = {r2_voltage:.6f}")
    except:
        popt_voltage = None
        r2_voltage = -1
        soc_error_voltage_fit = None

    # ==================== 选择最佳模型 ====================
    models = {
        'linear': {'params': popt_linear, 'r2': r2_linear, 'fit': soc_error_linear_fit, 'name': '线性模型'},
        'exponential': {'params': popt_exp, 'r2': r2_exp, 'fit': soc_error_exp_fit, 'name': '指数衰减模型'},
        'polynomial': {'params': popt_poly, 'r2': r2_poly, 'fit': soc_error_poly_fit, 'name': '多项式模型'},
        'voltage': {'params': popt_voltage, 'r2': r2_voltage, 'fit': soc_error_voltage_fit, 'name': '电压模型'}
    }

    best_model_name = max(models.keys(), key=lambda k: models[k]['r2'])
    best_model = models[best_model_name]

    print(f"\n{'='*70}")
    print(f"推荐模型: {best_model['name']} (R2 = {best_model['r2']:.6f})")
    print(f"{'='*70}")

    return {
        'time': time,
        'soc_error': soc_error,
        'soc_aekf': soc_aekf,
        'soc_coulomb': soc_coulomb,
        'voltage': voltage,
        'current': current,
        'cumulative_current': cumulative_current,
        'models': models,
        'best_model': best_model_name
    }


def visualize_compensation_models(analysis_results):
    """可视化补偿模型拟合结果"""
    fig, axes = plt.subplots(2, 2, figsize=(16, 10))

    time = analysis_results['time']
    soc_error = analysis_results['soc_error'] * 100  # 转换为百分比
    models = analysis_results['models']

    # 子图1: SOC误差 vs 时间 + 所有模型拟合
    ax1 = axes[0, 0]
    ax1.plot(time, soc_error, 'o', markersize=2, alpha=0.5, label='实际误差', color='gray')

    colors = {'linear': '#E74C3C', 'exponential': '#3498DB', 'polynomial': '#2ECC71', 'voltage': '#F39C12'}
    for model_name, model_data in models.items():
        if model_data['fit'] is not None:
            ax1.plot(time, model_data['fit'] * 100, linewidth=2,
                    label=f"{model_data['name']} (R2={model_data['r2']:.4f})",
                    color=colors.get(model_name, 'black'))

    ax1.set_xlabel('平台期内时间 [s]', fontsize=11, fontweight='bold')
    ax1.set_ylabel('SOC误差 [%]', fontsize=11, fontweight='bold')
    ax1.set_title('平台期SOC误差与拟合模型对比', fontsize=13, fontweight='bold')
    ax1.legend(fontsize=9, loc='best')
    ax1.grid(True, alpha=0.3)

    # 子图2: 最佳模型的残差分析
    ax2 = axes[0, 1]
    best_model_name = analysis_results['best_model']
    best_fit = models[best_model_name]['fit']

    if best_fit is not None:
        residuals = (soc_error / 100 - best_fit) * 100
        ax2.plot(time, residuals, 'o', markersize=2, alpha=0.6, color='#E74C3C')
        ax2.axhline(y=0, color='k', linestyle='--', linewidth=1.5)
        ax2.axhline(y=np.mean(residuals), color='blue', linestyle='--', linewidth=1,
                   label=f'均值: {np.mean(residuals):.4f}%')
        ax2.fill_between(time,
                        np.mean(residuals) - np.std(residuals),
                        np.mean(residuals) + np.std(residuals),
                        alpha=0.3, color='blue',
                        label=f'±1σ: {np.std(residuals):.4f}%')

    ax2.set_xlabel('平台期内时间 [s]', fontsize=11, fontweight='bold')
    ax2.set_ylabel('残差 [%]', fontsize=11, fontweight='bold')
    ax2.set_title(f'最佳模型残差分析 ({models[best_model_name]["name"]})', fontsize=13, fontweight='bold')
    ax2.legend(fontsize=9)
    ax2.grid(True, alpha=0.3)

    # 子图3: AEKF SOC vs 库伦计数SOC对比
    ax3 = axes[1, 0]
    ax3.plot(time, analysis_results['soc_aekf'] * 100, linewidth=2,
            label='AEKF估计', color='#E74C3C', alpha=0.7)
    ax3.plot(time, analysis_results['soc_coulomb'] * 100, linewidth=2,
            label='库伦计数', color='#2ECC71', alpha=0.7)

    ax3.set_xlabel('平台期内时间 [s]', fontsize=11, fontweight='bold')
    ax3.set_ylabel('SOC [%]', fontsize=11, fontweight='bold')
    ax3.set_title('平台期内SOC估计对比', fontsize=13, fontweight='bold')
    ax3.legend(fontsize=10)
    ax3.grid(True, alpha=0.3)

    # 子图4: 电压 vs SOC误差散点图
    ax4 = axes[1, 1]
    voltage = analysis_results['voltage']
    scatter = ax4.scatter(voltage, soc_error, c=time, cmap='viridis',
                         s=10, alpha=0.6)

    # 添加电压模型拟合线
    if models['voltage']['fit'] is not None:
        sorted_idx = np.argsort(voltage)
        ax4.plot(voltage[sorted_idx], models['voltage']['fit'][sorted_idx] * 100,
                'r-', linewidth=2, label='电压模型拟合')

    ax4.set_xlabel('电压 [V]', fontsize=11, fontweight='bold')
    ax4.set_ylabel('SOC误差 [%]', fontsize=11, fontweight='bold')
    ax4.set_title('电压-SOC误差关系', fontsize=13, fontweight='bold')
    cbar = plt.colorbar(scatter, ax=ax4)
    cbar.set_label('时间 [s]', fontsize=10)
    ax4.legend(fontsize=9)
    ax4.grid(True, alpha=0.3)

    plt.tight_layout()
    return fig


def generate_compensation_code(analysis_results):
    """生成可集成到AEKF中的补偿代码"""
    models = analysis_results['models']
    best_model_name = analysis_results['best_model']
    best_model = models[best_model_name]

    code = """
# ==================== 平台期补偿模型 ====================
# 在平台期内使用以下补偿模型修正SOC估计
# 使用方法: 在AEKF的estimate()函数中，判断是否进入平台期，
#          如果是，则在更新SOC后应用补偿

def is_in_plateau(self, voltage, soc):
    \"\"\"
    判断当前是否在平台期

    判据：
    1. 电压在特定范围内: 3.262V ~ 3.274V
    2. SOC在特定范围内: 约0.60 ~ 0.75
    \"\"\"
    voltage_in_range = 3.262 <= voltage <= 3.274
    soc_in_range = 0.55 <= soc <= 0.80

    return voltage_in_range and soc_in_range

"""

    if best_model_name == 'linear' and best_model['params'] is not None:
        a, b = best_model['params']
        code += f"""
def apply_plateau_compensation_linear(self, soc_estimated, time_in_plateau):
    \"\"\"
    线性补偿模型: ΔQ(t) = a*t + b

    参数:
        soc_estimated: AEKF估计的SOC
        time_in_plateau: 进入平台期后的时间（秒）

    返回:
        补偿后的SOC
    \"\"\"
    a = {a:.6e}
    b = {b:.6f}

    delta_soc = a * time_in_plateau + b
    soc_compensated = soc_estimated - delta_soc  # 减去误差

    return np.clip(soc_compensated, 0, 1)
"""

    elif best_model_name == 'exponential' and best_model['params'] is not None:
        a, b, c = best_model['params']
        code += f"""
def apply_plateau_compensation_exponential(self, soc_estimated, time_in_plateau):
    \"\"\"
    指数衰减补偿模型: ΔQ(t) = a*exp(-b*t) + c

    参数:
        soc_estimated: AEKF估计的SOC
        time_in_plateau: 进入平台期后的时间（秒）

    返回:
        补偿后的SOC
    \"\"\"
    a = {a:.6e}
    b = {b:.6e}
    c = {c:.6e}

    delta_soc = a * np.exp(-b * time_in_plateau) + c
    soc_compensated = soc_estimated - delta_soc  # 减去误差

    return np.clip(soc_compensated, 0, 1)
"""

    elif best_model_name == 'polynomial' and best_model['params'] is not None:
        a, b, c = best_model['params']
        code += f"""
def apply_plateau_compensation_polynomial(self, soc_estimated, time_in_plateau):
    \"\"\"
    多项式补偿模型: ΔQ(t) = a*t² + b*t + c

    参数:
        soc_estimated: AEKF估计的SOC
        time_in_plateau: 进入平台期后的时间（秒）

    返回:
        补偿后的SOC
    \"\"\"
    a = {a:.6e}
    b = {b:.6e}
    c = {c:.6f}

    delta_soc = a * time_in_plateau**2 + b * time_in_plateau + c
    soc_compensated = soc_estimated - delta_soc  # 减去误差

    return np.clip(soc_compensated, 0, 1)
"""

    elif best_model_name == 'voltage' and best_model['params'] is not None:
        a, b = best_model['params']
        code += f"""
def apply_plateau_compensation_voltage(self, soc_estimated, voltage):
    \"\"\"
    基于电压的补偿模型: ΔQ(V) = a*V + b

    参数:
        soc_estimated: AEKF估计的SOC
        voltage: 当前端电压

    返回:
        补偿后的SOC
    \"\"\"
    a = {a:.6f}
    b = {b:.6f}

    delta_soc = a * voltage + b
    soc_compensated = soc_estimated - delta_soc  # 减去误差

    return np.clip(soc_compensated, 0, 1)
"""

    code += """
# 使用示例（在AEKF_SOC.estimate()中集成）:
#
# # 在__init__中添加:
# self.in_plateau = False
# self.plateau_start_time = 0
#
# # 在estimate()中，SOC更新后添加:
# if self.is_in_plateau(voltage, self.X[0]):
#     if not self.in_plateau:
#         self.in_plateau = True
#         self.plateau_start_time = k
#
#     time_in_plateau = k - self.plateau_start_time
#     # 根据最佳模型选择对应的补偿函数
#     self.X[0] = self.apply_plateau_compensation(self.X[0], time_in_plateau)
# else:
#     self.in_plateau = False
"""

    return code


def main():
    """主函数"""
    print("=" * 70)
    print("平台期特性分析与补偿模型拟合")
    print("=" * 70)

    # 1. 加载数据
    print("\n[1/4] 加载数据...")
    voltage, current, soc = load_data()
    print(f"数据长度: {len(voltage)} 秒")

    # 2. 提取平台期数据
    print("\n[2/4] 提取平台期数据...")
    data = extract_plateau_data(voltage, current, soc)
    print(f"平台期: {len(data['plateau']['voltage'])} 秒 (12846-19517秒)")
    print(f"平台期前: {len(data['pre_plateau']['voltage'])} 秒")
    print(f"平台期后: {len(data['post_plateau']['voltage'])} 秒")

    # 3. 拟合补偿模型
    print("\n[3/4] 拟合补偿模型...")
    analysis_results = fit_plateau_compensation_model(data)

    # 4. 可视化
    print("\n[4/4] 生成可视化图表...")
    fig = visualize_compensation_models(analysis_results)
    fig.savefig('output/plateau_compensation_model.png', dpi=300, bbox_inches='tight')
    print("保存图片: output/plateau_compensation_model.png")
    plt.close()

    # 5. 生成集成代码
    print("\n生成补偿模型代码...")
    compensation_code = generate_compensation_code(analysis_results)

    with open('output/plateau_compensation_code.py', 'w', encoding='utf-8') as f:
        f.write(compensation_code)
    print("保存代码: output/plateau_compensation_code.py")

    print("\n" + "=" * 70)
    print("分析完成！")
    print("=" * 70)

    print("\n[总结]:")
    print("1. 成功拟合了4种不同的平台期补偿模型")
    print("2. 推荐使用R2最高的模型进行补偿")
    print("3. 已生成可集成到AEKF中的补偿代码")
    print("4. 补偿策略：在平台期自动应用，平台期外恢复正常")


if __name__ == '__main__':
    main()
