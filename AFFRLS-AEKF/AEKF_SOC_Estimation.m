function [SOC_Estimated, Vt_Estimated, Vt_Error,Q,R_x_s] = AEKF_SOC_Estimation(Current, Vt_Actual)
% 初始化
SOC_Init    = 0.96;                 % 初始化状态向量X = [SOC; V1; V2]
X           = [SOC_Init; 0; 0];     % V1和V2是二阶RC模型中两个RC环节的电压
DeltaT      = 1;                    % 系统采样时间，1秒
Qn_rated    = 230 * 3600/112;       % 计算单体电芯的额定容量（单位：安秒 A·s）
                                    % 230Ah是总容量, 112是并联电芯数

n_x  = size(X,1);                   % 状态向量的维度 (3)
R_x = 4e-4;%0.01;10                   % 测量噪声的协方差R_x，初始值设为1（偏大！！导致过于信任模型忽视测量值）
P_x  = [4e-5 0 0;                   % 状态估计误差的协方差矩阵P_x的初始值
         0 2e-4 0;
         0 0 2e-4];%5-5,1-4,1-4;5-5,1-4,1-4
Q_x   = [4e-5 0 0;                  % 过程噪声的协方差矩阵Q_x的初始值。
         0 2e-4 0;
         0 0 2e-4];%5-5,1-4,1-4;5-5,1-4,1-4

% 创建输出空间
SOC_Estimated   = [];
Vt_Estimated    = [];
Vt_Error        = [];
Kalman          = [];
ik              = length(Current);
R_x_s             = [];

% lamda = 0;
% K_p   = 0.002;
% K_i   = 0.0002;
% K_d   = 0.001;

Q=zeros(3*(ik+1),3);
Q(1,:)=Q_x(1,:);
Q(2,:)=Q_x(2,:);
Q(3,:)=Q_x(3,:);

for k=1:1:ik-1
    U           = Current(k); % A
    SOC         = X(1);
    V1          = X(2);
    V2          = X(3);
    flag        = 0;
    
    % 调用 ARSR_Function
    y = FFRLS_Function(Vt_Actual(k), U, SOC, k);
    R0 = y(1);
    R1 = y(2);
    R2 = y(3);
    C1 = y(4);
    C2 = y(5);
    

    % OCV-SOC曲线
    ocv_lut = [2.789261, 3.20478, 3.242465, 3.275661, 3.289715, 3.290776, 3.293613, 3.329685, 3.330853, 3.33225, 3.380374];
    soc_lut = 0:0.1:1; % SOC范围从0到1，步长为0.1
    % 多项式拟合
    pfit = polyfit(soc_lut, ocv_lut, 7);
    
    % 检查多项式拟合系数
    if any(isnan(pfit)) || any(isinf(pfit))
         error(['多项式拟合系数 pfit 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    % 计算多项式的一阶导数系数
    pfit_derivative = polyder(pfit);
    H = polyval(pfit_derivative, SOC);
    C_x = [H,-1,-1];
    
    % 检查多项式导数拟合系数
    if any(isnan(pfit_derivative)) || any(isinf(pfit_derivative))
        error(['多项式导数系数 pfit_derivative 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    % 电池建模
    Tao_1       = C1 * R1;
    Tao_2       = C2 * R2;
    % 检查电池建模参数
    if any(isnan(Tao_1)) || any(isinf(Tao_1)) || any(isnan(Tao_2)) || any(isinf(Tao_2))
        %error(['电池建模参数 Tao_1 或 Tao_2 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    a1 = exp(-DeltaT/Tao_1);
    a2 = exp(-DeltaT/Tao_2);
    b1 = R1 * (1 - exp(-DeltaT/Tao_1));
    b2 = R2 * (1 - exp(-DeltaT/Tao_2));
    % 确保计算参数没有问题
    if any(isnan(a1)) || any(isinf(a1)) || any(isnan(a2)) || any(isinf(a2)) || any(isnan(b1)) || any(isinf(b1)) || any(isnan(b2)) || any(isinf(b2))
        %error(['计算参数 a1, a2, b1, b2 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    % AEKF算法流程
    SOC_Estimated   = [SOC_Estimated;X(1)];
    
    A   = [1 0  0;
           0 a1 0;
           0 0  a2];
    B   = [-(DeltaT/Qn_rated); b1; b2];
    
    % 检查状态转移矩阵和控制矩阵
    if any(isnan(A(:))) || any(isinf(A(:))) || any(isnan(B(:))) || any(isinf(B(:)))
        %error(['状态转移矩阵 A 或控制矩阵 B 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    P_x = (A * P_x * A') + Q_x;
    
    % 检查协方差矩阵 P_x
    if any(isnan(P_x(:))) || any(isinf(P_x(:)))
        %error(['协方差矩阵 P_x 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    X   = (A * X) + (B * U);
    SOC         = X(1);
    V1          = X(2);
    V2          = X(3);
    
    % 检查状态向量 X
    if any(isnan(X)) || any(isinf(X))
        %error(['状态向量 X 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    U = Current(k+1);
    OCV = polyval(pfit,SOC);
    TerminalVoltage = OCV - R0*U - V1 - V2;
    
    % 检查开路电压 OCV 和 终端电压 TerminalVoltage
    if isnan(OCV) || isinf(OCV) || isnan(TerminalVoltage) || isinf(TerminalVoltage)
        %error(['开路电压 OCV 或 终端电压 TerminalVoltage 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    Error_x   = (Vt_Actual(k+1) - TerminalVoltage);
%     lamda = lamda + DeltaT * Error_x;
%     H = polyval(pfit_derivative, SOC);
%     C_x = [H,-1,-1];
    
    % 检查误差 Error_x 和 观测矩阵 C_x
    if isnan(Error_x) || isinf(Error_x) || any(isnan(C_x)) || any(isinf(C_x))
        %error(['误差 Error_x 或 观测矩阵 C_x 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    Vt_Estimated    = [Vt_Estimated;TerminalVoltage];
    Vt_Error        = [Vt_Error;Error_x];
    
    KalmanGain_x = (P_x) * (C_x') * (1/((C_x * P_x * C_x') + (R_x)));

%     if k==1
%         X            = X + K_p*Error_x +K_i*lamda+K_d*(Vt_Error(end))/DeltaT;
%     end
%     
%     if k>=2
%         X            = X + K_p*Error_x +K_i*lamda+K_d*(Vt_Error(end)-Vt_Error(end-1))/DeltaT;
%     end
    
    Kalman       = [Kalman, KalmanGain_x];
    X            = X + (KalmanGain_x * Error_x);
    
    % 检查更新后的状态向量 X
    if any(isnan(X)) || any(isinf(X))
        %error(['更新后的状态向量 X 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    if X(1)>1
        X(1)=1;
    end
    if X(1)<0
        X(1)=0;
    end
    
%     R_x          = (0.5)*R_x+(0.5)*(Error_x^2-C_x * P_x * C_x');
    P_x          = (eye(n_x,n_x) - (KalmanGain_x * C_x)) * P_x;
    Q_x          = (KalmanGain_x*(Error_x^2)*KalmanGain_x');
%     R_x_s        = [R_x_s;R_x];
   
    
    % 检查过程噪声矩阵 Q_x
    if any(isnan(Q_x(:))) || any(isinf(Q_x(:)))
        %error(['过程噪声矩阵 Q_x 在第 ', num2str(k), ' 步包含NaN或Inf']);
    end
    
    Q(3*k+1,:) = Q_x(1,:);
    Q(3*k+2,:) = Q_x(2,:);
    Q(3*k+3,:) = Q_x(3,:);
end
clear FFRLS_Function;