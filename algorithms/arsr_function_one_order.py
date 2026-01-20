"""
ARSR (Adaptive Recursive Square Root) Parameter Identification
自适应递推平方根参数辨识算法（一阶RC模型）
"""

import numpy as np


class ARSR_OneOrder:
    """ARSR参数辨识类（一阶RC模型）"""

    def __init__(self):
        """初始化ARSR参数辨识器（一阶模型）"""
        # 初始参数
        self.cs0 = np.array([0.2755, 0.9173, -0.0018, -0.0035])
        self.T = 1  # 采样时间
        self.sigma = 0.001

        # 参数向量
        self.cs = self.cs0.copy()

        # k2的历史值
        self.k2_last_1 = self.cs0[2]

        # 遗忘因子
        self.lamda = 0.998

        # 平方根矩阵
        self.Sk_1 = 10 * np.eye(4)

        # 历史状态变量
        self.Voltage = None
        self.Voltage_last_1 = None
        self.Current = None
        self.Current_last_1 = None

        # 步数计数器
        self.step = 0

    def identify(self, Vol, Cur):
        """
        参数辨识主函数（一阶模型）

        Parameters:
        -----------
        Vol : float
            测量电压
        Cur : float
            测量电流

        Returns:
        --------
        np.array : [R0, R1, C1, lamda, k0, k1, k2, k3, sigma]
        """
        self.step += 1
        Step = self.step

        # 初始化历史变量（Step 1-2）
        if Step == 1:
            self.Voltage_last_1 = Vol
            self.Current_last_1 = Cur
        elif Step == 2:
            self.Voltage = Vol
            self.Current = Cur

        # Step >= 3：更新历史变量
        if Step >= 3:
            self.Voltage_last_1 = self.Voltage
            self.Voltage = Vol
            self.Current_last_1 = self.Current
            self.Current = Cur

        # Step >= 2：执行递推辨识
        if Step >= 2:
            # 构造回归向量
            fai = np.array([1, self.Voltage_last_1, self.Current, self.Current_last_1])

            # ARSR算法特有的增益计算
            fk = self.Sk_1.T @ fai
            gk = 1 / (fk.T @ fk + self.lamda)
            alphak = 1 / (1 + np.sqrt(self.lamda * gk))
            K_k = self.Sk_1 @ fk * gk

            # 计算预测误差并更新参数
            if Step == 2:
                e_k = self.Voltage - fai.T @ self.cs0
                self.cs = self.cs0 + K_k * e_k
            else:
                e_k = self.Voltage - fai.T @ self.cs
                self.cs = self.cs + K_k * e_k

            # 更新遗忘因子
            self.lamda = 1 - (1 - fai.T @ K_k) * e_k**2 / self.sigma
            if self.lamda <= 0:
                self.lamda = 0.05

            # 更新平方根矩阵（ARSR特有）
            self.Sk_1 = self.Sk_1 @ (np.eye(4) - gk * alphak * np.outer(fk, fk)) / np.sqrt(self.lamda)

            # 更新k2历史值
            self.k2_last_1 = self.cs[2]

        # 计算等效电路参数
        k0, k1, k2, k3 = self.cs

        R0 = -k2
        R1 = (k3 + k1 * self.k2_last_1) / (k1 - 1)
        C1 = 2 * self.T / (R1 * (k1 - 1) * (k1 - 3))

        # 返回实部（忽略可能的复数部分）
        result = np.array([
            np.real(R0),
            np.real(R1),
            np.real(C1),
            self.lamda,
            k0, k1, k2, k3,
            self.sigma
        ])

        return result
