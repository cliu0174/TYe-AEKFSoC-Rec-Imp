"""
AEKF (Adaptive Extended Kalman Filter) SOC Estimation Algorithm
自适应扩展卡尔曼滤波SOC估计算法
"""

import numpy as np
from .ffrls_function import FFRLS
from typing import Optional
from .online_plateau_detector import OnlinePlateauDetector


class AEKF_SOC:
    """自适应扩展卡尔曼滤波SOC估计类"""

    def __init__(self, parameter_identifier='FFRLS', enable_online_detection=False):
        """
        初始化AEKF SOC估计器

        Parameters:
        -----------
        parameter_identifier : str
            参数辨识算法选择，可选'FFRLS'或'ARSR'
        enable_online_detection : bool
            是否启用在线平台期检测，默认False
        """
        # 初始化状态向量 X = [SOC; V1; V2]
        self.SOC_Init = 0.96
        self.X = np.array([self.SOC_Init, 0, 0])
        self.DeltaT = 1  # 系统采样时间，1秒
        self.Qn_rated = 230 * 3600 / 112  # 单体电芯额定容量（安秒 A·s）

        # 卡尔曼滤波器参数
        self.n_x = len(self.X)  # 状态向量维度
        self.R_x = 2e-4  # 测量噪声协方差   测量误差
        self.P_x = np.array([[4e-5, 0, 0],
                             [0, 2e-4, 0],
                             [0, 0, 2e-4]])  # 状态估计误差协方差矩阵
        self.Q_x = np.array([[4e-2, 0, 0],
                             [0, 2e-4, 0],
                             [0, 0, 2e-4]])  # 过程噪声协方差矩阵 传感器误差

        # OCV-SOC查找表
        self.ocv_lut = np.array([2.789261, 3.20478, 3.242465, 3.275661, 3.289715,
                                 3.290776, 3.293613, 3.329685, 3.330853, 3.33225, 3.380374])
        self.soc_lut = np.arange(0, 1.1, 0.1)
        # 多项式拟合（7阶）
        self.pfit = np.polyfit(self.soc_lut, self.ocv_lut, 7)
        # 多项式导数系数
        self.pfit_derivative = np.polyder(self.pfit)

        # 参数辨识器
        self.parameter_identifier_type = parameter_identifier
        if parameter_identifier == 'FFRLS':
            self.param_identifier = FFRLS()
        elif parameter_identifier == 'ARSR':
            from .arsr_function import ARSR
            self.param_identifier = ARSR()
        else:
            raise ValueError("parameter_identifier must be 'FFRLS' or 'ARSR'")

        # 在线平台期检测器（可选）
        self.enable_online_detection = enable_online_detection
        self.online_detector = None
        if enable_online_detection:
            self.online_detector = OnlinePlateauDetector(
                gradient_threshold=0.05,     # OCV梯度阈值（V/SOC）
                covariance_factor=1.5,       # 协方差增长因子
                smooth_window=10,            # 平滑窗口（秒）
                min_duration=100             # 最小持续时间（秒）
            )

    def estimate(self, Current, Vt_Actual):
        """
        SOC估计主函数

        Parameters:
        -----------
        Current : np.array
            测量电流数组（单位：A）
        Vt_Actual : np.array
            测量端电压数组（单位：V）

        Returns:
        --------
        dict : 包含以下键的字典
            - SOC_Estimated: 估计的SOC数组
            - Vt_Estimated: 估计的端电压数组
            - Vt_Error: 端电压误差数组
            - Q: 过程噪声协方差历史矩阵
            - R_x_s: 测量噪声协方差历史数组
            - plateau_detection: 在线平台期检测结果（如果启用）
        """
        ik = len(Current)

        # 创建输出空间
        SOC_Estimated = []
        Vt_Estimated = []
        Vt_Error = []
        Q_history = np.zeros((3 * (ik + 1), 3))
        Q_history[0:3, :] = self.Q_x
        R_x_s = []

        # 在线检测结果存储
        plateau_detection_results = []
        if self.enable_online_detection and self.online_detector is not None:
            self.online_detector.reset()  # 重置检测器状态

        # 主循环
        for k in range(ik - 1):
            U = Current[k]  # 当前电流
            SOC = self.X[0]
            V1 = self.X[1]
            V2 = self.X[2]

            # 调用参数辨识算法
            params = self.param_identifier.identify(Vt_Actual[k], U, SOC, k + 1)
            R0 = params[0]
            R1 = params[1]
            R2 = params[2]
            C1 = params[3]
            C2 = params[4]

            # 计算多项式导数（dOCV/dSOC）
            H = np.polyval(self.pfit_derivative, SOC)
            C_x = np.array([H, -1, -1])

            # 电池建模
            Tao_1 = C1 * R1
            Tao_2 = C2 * R2

            a1 = np.exp(-self.DeltaT / Tao_1)
            a2 = np.exp(-self.DeltaT / Tao_2)
            b1 = R1 * (1 - np.exp(-self.DeltaT / Tao_1))
            b2 = R2 * (1 - np.exp(-self.DeltaT / Tao_2))

            # AEKF算法流程
            SOC_Estimated.append(self.X[0])

            # 状态转移矩阵和控制矩阵
            A = np.array([[1, 0, 0],
                         [0, a1, 0],
                         [0, 0, a2]])
            B = np.array([-(self.DeltaT / self.Qn_rated), b1, b2])

            # 预测步骤
            self.P_x = A @ self.P_x @ A.T + self.Q_x
            self.X = A @ self.X + B * U

            SOC = self.X[0]
            V1 = self.X[1]
            V2 = self.X[2]

            # 计算端电压估计值
            U_next = Current[k + 1]
            OCV = np.polyval(self.pfit, SOC)
            TerminalVoltage = OCV - R0 * U_next - V1 - V2

            # 计算误差
            Error_x = Vt_Actual[k + 1] - TerminalVoltage

            Vt_Estimated.append(TerminalVoltage)
            Vt_Error.append(Error_x)

            # 计算卡尔曼增益
            KalmanGain_x = self.P_x @ C_x.T / (C_x @ self.P_x @ C_x.T + self.R_x)

            # 更新步骤
            self.X = self.X + KalmanGain_x * Error_x

            # SOC边界约束
            if self.X[0] > 1:
                self.X[0] = 1
            if self.X[0] < 0:
                self.X[0] = 0

            # 更新协方差矩阵
            self.P_x = (np.eye(self.n_x) - np.outer(KalmanGain_x, C_x)) @ self.P_x

            # 自适应调整过程噪声协方差（与MATLAB一致：使用Error_x^2）
            self.Q_x = np.outer(KalmanGain_x, KalmanGain_x) * (Error_x ** 2)

            # 记录Q矩阵历史
            Q_history[3 * (k + 1):3 * (k + 2), :] = self.Q_x

            # 在线平台期检测（如果启用）
            if self.enable_online_detection and self.online_detector is not None:
                detection_result = self.online_detector.update(
                    soc_estimate=self.X[0],
                    covariance=self.P_x[0, 0],  # SOC估计不确定性
                    time_step=k + 1
                )
                plateau_detection_results.append(detection_result)

        # 返回结果
        result_dict = {
            'SOC_Estimated': np.array(SOC_Estimated),
            'Vt_Estimated': np.array(Vt_Estimated),
            'Vt_Error': np.array(Vt_Error),
            'Q': Q_history,
            'R_x_s': np.array(R_x_s)
        }

        # 添加在线检测结果（如果启用）
        if self.enable_online_detection and plateau_detection_results:
            result_dict['plateau_detection'] = plateau_detection_results
            # 打印检测统计
            if self.online_detector is not None:
                self.online_detector.print_statistics()

        return result_dict
