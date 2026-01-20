%% 
clear;
load('../DST_data/lidj1DST.mat');
load('../DST_data/ludj1DST.mat');
load('../FFRLS_Parameter_one_order/R0.mat');
load('../FFRLS_Parameter_one_order/R1.mat');
load('../FFRLS_Parameter_one_order/C1.mat');
load('../FFRLS_Parameter_one_order/lamda.mat');

Measured_Voltage=ludj1DST;
Measured_Current=lidj1DST*100/112;
Measured_Voltage=Measured_Voltage(1:27374);
Measured_Current=Measured_Current(1:27374);
nominalCap=230;
Measured_SOC=zeros(27374,1);
Measured_SOC(1)=0.96;
%% 

 for i=1:27374
     Measured_SOC(i+1)=Measured_SOC(i)-Measured_Current(i)/(nominalCap*3600/112);
     if Measured_SOC(i+1)<0
          Measured_SOC(i+1)=0;
     end
 end
Measured_SOC=Measured_SOC(1:27374);

%% 
SOC_Init    = 0.96;
X           = [SOC_Init; 0];
DeltaT      = 1;
Qn_rated    = 230 * 3600/112;
ik          = 27374;
n_x  = size(X,1);
Vt_Estimated    = [];
state           = [];
for k=1:1:ik
    U           = lidj1DST(k)*100/112;
    SOC         = X(1);
    SOC_100     = SOC*100;

    Tao_1       = C1(k) * R1(k);

    a1 = exp(-DeltaT/Tao_1);
    
    b1 = R1(k) * (1 - exp(-DeltaT/Tao_1)); 

    A   = [1 0;
           0 a1];
    B   = [-(DeltaT/Qn_rated); b1];
    X   = (A * X) + (B * U);
    SOC         = X(1);
    V1          = X(2);
    
    ocv_lut = [2.789261,3.20478,3.242465,3.275661,3.289715,3.290776,3.293613,3.329685,3.330853,3.33225,3.380374];
    soc_lut=0:0.1:1;%SOC-OCV曲线
    pfit = polyfit(soc_lut,ocv_lut,7);
    OCV = polyval(pfit,SOC);
    TerminalVoltage = (OCV - R0(k)*U - V1);
    if TerminalVoltage>=4
        TerminalVoltage=4;
    end
    Vt_Estimated    = [Vt_Estimated;TerminalVoltage];
    state           = [state,X];
end
%%
figure
plot(Vt_Estimated,'Linewidth',2);
hold on
plot(ludj1DST(1:27374),'Linewidth',2);
hold off;
legend('Vt_Estimated','Vt');
ylabel('Voltage[V]');xlabel('Time(/1s)');
title('Vt vs. Vt_Estimated ')
grid minor

figure
plot(Vt_Estimated-ludj1DST(1:27374),'Linewidth',2);
ylabel('Voltage[V]');xlabel('Time(/1s)');
grid minor

%% 
Error = Vt_Estimated-ludj1DST(1:27374);
pred = zeros(27374,1);
rmse = sqrt(sum((Error - pred).^2) / length(Error));
mse_value = mse(Error, pred);
disp(['遗忘因子为: ', num2str(lamda)]);
disp(['预测电压和全零值之间的 RMSE 为: ', num2str(rmse)]);
disp(['预测电压和全零值之间的 MSE 为: ', num2str(mse_value)]);
disp(['0.991~0.999最优遗忘因子为: ', num2str(0.998)]);
Vt_Estimated_new = Error + ludj1DST(1:27374);
SS_res = sum((Measured_Voltage - Vt_Estimated_new).^2);
SS_tot = sum((Measured_Voltage - mean(Measured_Voltage)).^2);
r2 = 1 - SS_res / SS_tot;
