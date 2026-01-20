clear;
%% load data
load('../DST_data/lidj1DST.mat');
load('../DST_data/ludj1DST.mat');
Measured_Voltage=ludj1DST;
Measured_Current=lidj1DST*100/112;
Measured_Voltage=Measured_Voltage(1:27374);
Measured_Current=Measured_Current(1:27374);
nominalCap=230;
Measured_SOC=zeros(27374,1);
Measured_SOC(1)=0.96;

 for i=1:27374
     Measured_SOC(i+1)=Measured_SOC(i)-Measured_Current(i)/(nominalCap*3600/112);
     if Measured_SOC(i+1)<0
          Measured_SOC(i+1)=0;
     end
 end
Measured_SOC=Measured_SOC(1:27374);

R0=[];k1=[];
R1=[];k2=[];
C1=[];k3=[];k4=[];
lamda=[];
sigma=[];

%% Algorithm Test
clear ARSR_Function_one_order;
for k=1:27374
    y = ARSR_Function_one_order(Measured_Voltage(k), Measured_Current(k), k);
    R0=[R0;y(1)];
    R1=[R1;y(2)];
    C1=[C1;y(3)];
    lamda=[lamda;y(4)];
    k1=[k1;y(5)];
    k2=[k2;y(6)];
    k3=[k3;y(7)];
    k4=[k4;y(8)];
    sigma=y(9);
end
clear ARSR_Function_one_order;
% pred = zeros(27374,1);
% rmse = sqrt(sum((Error - pred).^2) / length(Error));
% disp(['观测值和全零预测值之间的 RMSE 为: ', num2str(rmse)]);

%% 
filePath_R0 = '../ARSR_Parameter_one_order/R0.mat';
save(filePath_R0, 'R0');
filePath_R1 = '../ARSR_Parameter_one_order/R1.mat';
save(filePath_R1, 'R1');
filePath_C1 = '../ARSR_Parameter_one_order/C1.mat';
save(filePath_C1, 'C1');
filePath_sigma = '../ARSR_Parameter_one_order/sigma.mat';
save(filePath_sigma, 'sigma');



