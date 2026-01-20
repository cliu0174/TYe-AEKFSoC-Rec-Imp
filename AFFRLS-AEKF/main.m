clear;
clc;
load('lidj1DST.mat');
load('ludj1DST.mat');

Measured_Voltage=ludj1DST;
Measured_Current=lidj1DST*100/112;
Measured_Voltage=Measured_Voltage(1:27374); % 长度裁剪到27374点
Measured_Current=Measured_Current(1:27374);
nominalCap=230;                             % 额定容量为230安时(Ah)
Measured_SOC=zeros(27374,1);
Measured_SOC(1)=0.96;                       % 初始SOC为0.96，从已知初值0.96递推 SOC

 for i=1:27373
     Measured_SOC(i+1)=Measured_SOC(i)-Measured_Current(i)/(nominalCap*3600/112);   % 单位从“小时”换算成“秒”
     if Measured_SOC(i+1)<0
          Measured_SOC(i+1)=0;
     end
 end
 
% 检查计算的SOC是否有问题
if any(isnan(Measured_SOC)) || any(isinf(Measured_SOC))
    error('计算的Measured_SOC包含NaN或Inf');
end

clear FFRLS_Function;
%% 用**自适应扩展卡尔曼滤波（AEKF）**估计 SOC（以及内部等效电路状态），同时估计端电压并给出残差等信息。

[SOC_Estimated, Vt_Estimated, Vt_Error,Q,R_x_s]=AEKF_SOC_Estimation(Measured_Current, Measured_Voltage);

%% 
figure
plot(Measured_SOC*100,'Linewidth',2);
hold on
plot(SOC_Estimated*100,'Linewidth',2);
hold on
%plot(soc_labeldjDST*100);
%hold off;
legend('Coulomb Counting','Estimated AEKF');
%legend('My Own Coulomb Counting','Estimated AEKF','Coulomb Counting');
ylabel('\fontname{Times New Roman}SOC[%]','FontSize',10,'FontWeight','bold');
xlabel('\fontname{Times New Roman}Time[/1s]','FontSize',10,'FontWeight','bold');
%title('Coulomb Counting vs. SOC Estimated at 25 Deg C')
grid minor
%% 
figure
plot((Measured_SOC(1:end-1)*100 - SOC_Estimated*100)*300,'Linewidth',2);    % 300存在问题？？
legend('SOC_AEKF Error');
ylabel('\fontname{Times New Roman}SOC Error[%]','FontSize',10,'FontWeight','bold');
xlabel('\fontname{Times New Roman}Time[/1s]','FontSize',10,'FontWeight','bold');
grid minor
%grid minor
%% 
RMSE(Measured_SOC(1:27373), SOC_Estimated(1:27373));
