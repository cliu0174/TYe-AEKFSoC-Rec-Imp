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

R0=[];
R1=[];
R2=[];
C1=[];
C2=[];
lamda=[];

%% Algorithm Test
clear FFRLS_Function;
for k=1:27374
    y = FFRLS_Function(Measured_Voltage(k), Measured_Current(k), Measured_SOC(k), k);
    R0=[R0;y(1)];
    R1=[R1;y(2)];
    R2=[R2;y(3)];
    C1=[C1;y(4)];
    C2=[C2;y(5)];
    lamda=y(6);
end
clear FFRLS_Function;
% pred = zeros(27374,1);
% rmse = sqrt(sum((Error - pred).^2) / length(Error));
% disp(['观测值和全零预测值之间的 RMSE 为: ', num2str(rmse)]);

%% 保存数据
filePath_R0 = '../FFRLS_Parameter/R0.mat';
save(filePath_R0, 'R0');
filePath_R1 = '../FFRLS_Parameter/R1.mat';
save(filePath_R1, 'R1');
filePath_R2 = '../FFRLS_Parameter/R2.mat';
save(filePath_R2, 'R2');
filePath_C1 = '../FFRLS_Parameter/C1.mat';
save(filePath_C1, 'C1');
filePath_C2 = '../FFRLS_Parameter/C2.mat';
save(filePath_C2, 'C2');
filePath_lamda = '../FFRLS_Parameter/lamda.mat';
save(filePath_lamda, 'lamda');

