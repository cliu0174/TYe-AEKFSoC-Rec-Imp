"""
ARSR (Adaptive Recursive Square Root) Parameter Identification
自适应递推平方根参数辨识算法（二阶RC模型）
"""

import numpy as np


class ARSR:
    """ARSR参数辨识类（二阶RC模型）"""

    def __init__(self):
        """初始化ARSR参数辨识器"""
        # 初始参数
        self.cs0 = np.array([0.00006, 0.0053, -0.0065, -0.0415, -0.0416])
        self.T = 1  # 采样时间
        self.sigma = 0.001

        # 参数向量
        self.cs = self.cs0.copy()

        # 遗忘因子
        self.lamda = 0.998

        # 平方根矩阵
        self.Sk_1 = 10 * np.eye(5)

        # OCV-SOC查找表
        self.ocv_lut = np.array([2.789261, 3.20478, 3.242465, 3.275661, 3.289715,
                                 3.290776, 3.293613, 3.329685, 3.330853, 3.33225, 3.380374])
        self.soc_lut = np.arange(0, 1.1, 0.1)
        self.pfit = np.polyfit(self.soc_lut, self.ocv_lut, 7)

        # 历史状态变量
        self.Vocv = None
        self.Vocv_last_1 = None
        self.Vocv_last_2 = None
        self.Voltage = None
        self.Voltage_last_1 = None
        self.Voltage_last_2 = None
        self.Current = None
        self.Current_last_1 = None
        self.Current_last_2 = None

        # 步数计数器
        self.step = 0

    def identify(self, Vol, Cur, SOC, Step=None):
        """
        参数辨识主函数

        Parameters:
        -----------
        Vol : float
            测量电压
        Cur : float
            测量电流
        SOC : float
            当前SOC估计值
        Step : int, optional
            步数（如果提供则使用外部步数，否则使用内部计数器）

        Returns:
        --------
        np.array : [R0, R1, R2, C1, C2, error, lamda, k1, k2, k3, k4, k5, sigma]
        """
        if Step is None:
            self.step += 1
            Step = self.step
        else:
            self.step = Step

        # 根据SOC计算OCV
        Vocv_current = np.polyval(self.pfit, SOC)

        # 初始化历史变量（Step 1-3）
        if Step == 1:
            self.Vocv_last_2 = Vocv_current
            self.Voltage_last_2 = Vol
            self.Current_last_2 = Cur
        elif Step == 2:
            self.Vocv_last_1 = Vocv_current
            self.Voltage_last_1 = Vol
            self.Current_last_1 = Cur
        elif Step == 3:
            self.Vocv = Vocv_current
            self.Voltage = Vol
            self.Current = Cur

        # Step >= 4：更新历史变量
        if Step >= 4:
            self.Vocv_last_2 = self.Vocv_last_1
            self.Vocv_last_1 = self.Vocv
            self.Vocv = Vocv_current

            self.Voltage_last_2 = self.Voltage_last_1
            self.Voltage_last_1 = self.Voltage
            self.Voltage = Vol

            self.Current_last_2 = self.Current_last_1
            self.Current_last_1 = self.Current
            self.Current = Cur

        # 计算U（电压差）
        U = self.Voltage - self.Vocv if self.Voltage is not None and self.Vocv is not None else 0
        U_last_1 = self.Voltage_last_1 - self.Vocv_last_1 if self.Voltage_last_1 is not None else 0
        U_last_2 = self.Voltage_last_2 - self.Vocv_last_2 if self.Voltage_last_2 is not None else 0

        error = 0

        # Step >= 3：执行递推辨识
        if Step >= 3:
            # 构造回归向量
            fai = np.array([self.Current, self.Current_last_1, self.Current_last_2,
                           U_last_1, U_last_2])

            # ARSR算法特有的增益计算
            fk = self.Sk_1.T @ fai
            gk = 1 / (fk.T @ fk + self.lamda)
            alphak = 1 / (1 + np.sqrt(self.lamda * gk))
            K_k = self.Sk_1 @ fk * gk

            # 计算预测误差并更新参数
            if Step == 3:
                e_k = -U - fai.T @ self.cs0
                self.cs = self.cs0 + K_k * e_k
            else:
                e_k = -U - fai.T @ self.cs
                self.cs = self.cs + K_k * e_k

            # 更新遗忘因子
            self.lamda = 1 - (1 - fai.T @ K_k) * e_k**2 / self.sigma
            if self.lamda <= 0:
                self.lamda = 0.05

            # 更新平方根矩阵（ARSR特有）
            self.Sk_1 = self.Sk_1 @ (np.eye(5) - gk * alphak * np.outer(fk, fk)) / np.sqrt(self.lamda)

            # 计算电压误差
            Ut = self.Vocv - fai.T @ self.cs
            error = Vol - Ut

        # 计算等效电路参数
        k1, k2, k3, k4, k5 = self.cs

        a = (k1 - k2 + k3) / (1 + k5 - k4)
        b = 4 * (k1 - k3) / (self.T * (1 - k4 + k5))
        c = 4 * (k1 + k2 + k3) / (self.T**2 * (1 - k4 + k5))
        d = 4 * (1 - k5) / (self.T * (1 - k4 + k5))
        e = 4 * (1 + k5 + k4) / (self.T**2 * (1 - k4 + k5))

        R0 = a
        tau1 = (d + np.sqrt(d**2 - 4*e + 0j)) / (2*e)  # 大时间常数
        tau2 = (d - np.sqrt(d**2 - 4*e + 0j)) / (2*e)  # 小时间常数
        R1 = ((b - a*d) - (c - a*e)*tau1) / (e * (tau2 - tau1))
        R2 = c/e - a - R1
        C1 = tau1 / R1
        C2 = tau2 / R2

        # 返回实部（忽略可能的复数部分）
        result = np.array([
            np.real(R0),
            np.real(R1),
            np.real(R2),
            np.real(C1),
            np.real(C2),
            error,
            self.lamda,
            k1, k2, k3, k4, k5,
            self.sigma
        ])

        return result
