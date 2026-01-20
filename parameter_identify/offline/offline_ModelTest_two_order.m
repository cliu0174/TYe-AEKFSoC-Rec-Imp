%% 
clear;
load('../DST_data/lidj1DST.mat');
load('../DST_data/ludj1DST.mat');
Measured_Voltage=ludj1DST;
Measured_Current=lidj1DST*100/112;
Measured_Voltage=Measured_Voltage(1:27374);
Measured_Current=Measured_Current(1:27374);
nominalCap=230;
%% 
SOC_Init    = 0.96;
X           = [SOC_Init; 0; 0];
DeltaT      = 1;
Qn_rated    = 230 * 3600/112;
ik          = 27374;
n_x  = size(X,1);
Vt_Estimated    = [];
state           = [];
for k=1:1:ik
    U           = lidj1DST(k)*100/112;
    SOC         = X(1);
    R0=(-31.01*SOC^3+63.97*SOC^2-48.62*SOC+60)/1000;
    R1=(-144.9*SOC^3+289.7*SOC^2-184.7*SOC+46.2)/1000;
    R2=(755.9*SOC^4-1743*SOC^3+1407*SOC^2-465.1*SOC+62.43)/1000;
    C1=(4744*SOC^4-6885*SOC^3+1257*SOC^2+1149*SOC+50);
    C2=(14570*SOC^3-26650*SOC^2+12960*SOC+500);

    Tao_1       = C1 * R1;
    Tao_2       = C2 * R2;

    a1 = exp(-DeltaT/Tao_1);
    a2 = exp(-DeltaT/Tao_2);
    
    b1 = R1 * (1 - exp(-DeltaT/Tao_1));
    b2 = R2 * (1 - exp(-DeltaT/Tao_2)); 

    A   = [1 0  0;
           0 a1 0;
           0 0  a2];
    B   = [-(DeltaT/Qn_rated); b1; b2];
    X   = (A * X) + (B * U);
    SOC         = X(1);
    V1          = X(2);
    V2          = X(3);
    
    ocv_lut = [2.789261,3.20478,3.242465,3.275661,3.289715,3.290776,3.293613,3.329685,3.330853,3.33225,3.380374];
    soc_lut=0:0.1:1;%SOC-OCV曲线
    pfit = polyfit(soc_lut,ocv_lut,7);
    OCV = polyval(pfit,SOC);
    TerminalVoltage = (OCV - R0*U - V1 - V2);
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
disp(['预测电压和全零值之间的 RMSE 为: ', num2str(rmse)]);
disp(['预测电压和全零值之间的 MSE 为: ', num2str(mse_value)]);