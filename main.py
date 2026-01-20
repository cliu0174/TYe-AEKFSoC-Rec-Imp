"""
AEKF SOC估计主程序
==================
集成平台期补偿的自适应扩展卡尔曼滤波SOC估计

使用方法:
    python main.py                    # 使用离线预设平台期（默认）
    python main.py --online-detection # 使用在线平台期检测

输出:
    - data/socdj1DST.mat: SOC估计结果
    - soc_estimation_results.png: SOC对比图
    - voltage_estimation_results.png: 电压对比图
"""

import sys
import numpy as np
from scipy.io import savemat

# 导入核心算法
from algorithms.aekf_soc_estimation import AEKF_SOC
from algorithms.soc_compensation import SOCCompensationProcessor
from algorithms.utils import evaluate_performance

# 导入工具模块
from utils.data_loader import load_dst_data
from utils.visualization import plot_soc_comparison, plot_voltage_comparison


def main():
    """主函数"""
    # 解析命令行参数
    enable_online_detection = '--online-detection' in sys.argv

    print("=" * 60)
    print("AEKF SOC估计算法 - Python实现")
    print("=" * 60)

    if enable_online_detection:
        print("\n模式: 在线平台期检测")
        print("  使用 OCV 梯度 + 卡尔曼协方差实时检测平台期")
    else:
        print("\n模式: 离线预设平台期")
        print("  使用预先分析的平台期范围")

    # 1. 加载数据
    print("\n[1/6] 加载数据...")
    data = load_dst_data()
    Measured_Voltage = data['voltage']
    Measured_Current = data['current']
    Measured_SOC = data['soc']

    print(f"  数据长度: {len(Measured_Voltage)} 秒")
    print(f"  初始SOC: {Measured_SOC[0]:.2%}")

    # 2. 创建AEKF估计器
    print("\n[2/6] 初始化AEKF估计器...")
    aekf = AEKF_SOC(
        parameter_identifier='FFRLS',
        enable_online_detection=enable_online_detection
    )
    print("  参数辨识算法: FFRLS")
    if enable_online_detection:
        print("  平台期检测: 在线实时检测（OCV梯度 + 协方差）")
    else:
        print("  平台期检测: 离线预设范围")

    # 3. 执行SOC估计
    print("\n[3/6] 执行SOC估计...")
    results = aekf.estimate(Measured_Current, Measured_Voltage)

    SOC_Estimated = results['SOC_Estimated']
    Vt_Estimated = results['Vt_Estimated']
    Vt_Error = results['Vt_Error']

    print(f"  估计完成，共 {len(SOC_Estimated)} 个数据点")

    # 提取在线检测结果（如果启用）
    in_plateau_online = None
    if enable_online_detection and 'plateau_detection' in results:
        plateau_detection = results['plateau_detection']
        in_plateau_online = np.array([r['in_plateau'] for r in plateau_detection])
        print(f"\n  在线平台期检测:")
        if np.any(in_plateau_online):
            plateau_indices = np.where(in_plateau_online)[0]
            online_start = plateau_indices[0]
            online_end = plateau_indices[-1]
            online_duration = len(plateau_indices)
            print(f"    检测到平台期: {online_start} - {online_end} 秒 (持续 {online_duration} 秒)")
        else:
            print(f"    未检测到平台期")

    # 4. 应用平台期补偿（后处理）
    print("\n[4/6] 应用平台期补偿...")
    try:
        compensator = SOCCompensationProcessor('config/compensation_config.yaml')

        # 如果使用在线检测，传递检测结果
        if enable_online_detection and in_plateau_online is not None:
            compensation_results = compensator.apply_compensation(
                SOC_Estimated,
                time_array=np.arange(1, len(SOC_Estimated) + 1),
                in_plateau_override=in_plateau_online  # 使用在线检测结果
            )
        else:
            compensation_results = compensator.apply_compensation(
                SOC_Estimated,
                time_array=np.arange(1, len(SOC_Estimated) + 1)
            )

        SOC_Compensated = compensation_results['soc_compensated']
        compensation_applied = compensation_results['compensation_applied']
        in_plateau = compensation_results['in_plateau']

        compensator.print_statistics()

    except Exception as e:
        print(f"  警告: 补偿处理失败: {e}")
        print("  将使用原始AEKF结果")
        SOC_Compensated = SOC_Estimated.copy()
        compensation_applied = np.zeros_like(SOC_Estimated)
        in_plateau = np.zeros(len(SOC_Estimated), dtype=bool)

    # 5. 性能评估
    print("\n[5/6] 性能评估...")
    min_len = min(len(Measured_SOC) - 1, len(SOC_Estimated))

    print("\n  原始AEKF性能:")
    performance_original = evaluate_performance(
        Measured_SOC[:min_len],
        SOC_Estimated[:min_len]
    )

    print("\n  补偿后AEKF性能:")
    performance_compensated = evaluate_performance(
        Measured_SOC[:min_len],
        SOC_Compensated[:min_len]
    )

    # 性能改善对比
    print("\n  性能改善对比:")

    # 计算绝对改善值
    rmse_improve_abs = (performance_original['RMSE'] - performance_compensated['RMSE']) * 100
    mae_improve_abs = (performance_original['MAE'] - performance_compensated['MAE']) * 100
    mape_improve_abs = performance_original['MAPE'] - performance_compensated['MAPE']

    # 计算相对改善百分比
    rmse_improve_pct = (performance_original['RMSE'] - performance_compensated['RMSE']) / performance_original['RMSE'] * 100
    mae_improve_pct = (performance_original['MAE'] - performance_compensated['MAE']) / performance_original['MAE'] * 100
    mape_improve_pct = (performance_original['MAPE'] - performance_compensated['MAPE']) / performance_original['MAPE'] * 100

    print(f"    RMSE: {performance_original['RMSE']:.6f} → {performance_compensated['RMSE']:.6f} "
          f"(绝对改善 {rmse_improve_abs:.4f}%, 相对改善 {rmse_improve_pct:.2f}%)")
    print(f"    MAE:  {performance_original['MAE']:.6f} → {performance_compensated['MAE']:.6f} "
          f"(绝对改善 {mae_improve_abs:.4f}%, 相对改善 {mae_improve_pct:.2f}%)")
    print(f"    MAPE: {performance_original['MAPE']:.2f}% → {performance_compensated['MAPE']:.2f}% "
          f"(绝对改善 {mape_improve_abs:.2f}%, 相对改善 {mape_improve_pct:.2f}%)")

    # 6. 可视化结果
    print("\n[6/6] 生成结果图表...")

    # 使用在线检测的主平台期作为标注（11905-17104秒）
    # 这样在图表上能更清晰地显示实际的主平台期
    in_plateau_for_plot = np.zeros(len(SOC_Estimated), dtype=bool)
    ONLINE_PLATEAU_START = 11905
    ONLINE_PLATEAU_END = 17104
    in_plateau_for_plot[ONLINE_PLATEAU_START:ONLINE_PLATEAU_END+1] = True

    # SOC对比图
    plot_soc_comparison(
        measured_soc=Measured_SOC,
        soc_estimated=SOC_Estimated,
        soc_compensated=SOC_Compensated,
        compensation_applied=compensation_applied,
        in_plateau=in_plateau_for_plot,  # 使用在线检测的主周期标注
        save_path='output/figures/soc_estimation_results.png',
        show=False
    )

    # 电压对比图
    plot_voltage_comparison(
        measured_voltage=Measured_Voltage,
        voltage_estimated=Vt_Estimated,
        voltage_error=Vt_Error,
        save_path='output/figures/voltage_estimation_results.png',
        show=False
    )

    # 保存结果到MAT文件
    print("\n  保存结果数据...")
    savemat('output/data/socdj1DST.mat', {
        'SOC_Estimated': SOC_Estimated,
        'SOC_Compensated': SOC_Compensated,
        'Compensation_Applied': compensation_applied,
        'In_Plateau': in_plateau.astype(float)
    })
    print("  SOC数据已保存到: output/data/socdj1DST.mat")

    # 完成
    print("\n" + "=" * 60)
    print("SOC估计完成！")
    print("\n输出文件:")
    print("  图片:")
    print("    - output/figures/soc_estimation_results.png (SOC对比)")
    print("    - output/figures/voltage_estimation_results.png (电压对比)")
    print("  数据:")
    print("    - output/data/socdj1DST.mat (估计结果)")
    print("=" * 60)


if __name__ == '__main__':
    main()
