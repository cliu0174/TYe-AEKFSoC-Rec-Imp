function y = FFRLS_Function(Vol, Cur, SOC, Step)

cs0= [0.0302;
    0.0293;
    -0.0414;
    -0.0415;
    -0.0416];
T=1;%采样时间
sigma = 0.001;

persistent lamda;
if isempty(lamda)
    lamda = 0.998;
end

persistent cs;
if isempty(cs)
    cs = cs0;
end

persistent Pk_1;
if isempty(Pk_1)
    Pk_1 = 10*eye(5,5);
end

ocv_lut = [2.789261,3.20478,3.242465,3.275661,3.289715,3.290776,3.293613,3.329685,3.330853,3.33225,3.380374];
soc_lut=0:0.1:1;%SOC-OCV曲线
pfit = polyfit(soc_lut,ocv_lut,7);

persistent Vocv;
persistent Vocv_last_1;
persistent Vocv_last_2;
persistent Voltage;
persistent Voltage_last_1;
persistent Voltage_last_2;
persistent Current;
persistent Current_last_1;
persistent Current_last_2;

if Step == 1
    Vocv_last_2 = polyval(pfit,SOC);
    Voltage_last_2 = Vol;
    Current_last_2 = Cur;
else
    if Step == 2
        Vocv_last_1 = polyval(pfit,SOC);
        Voltage_last_1 = Vol;
        Current_last_1 = Cur;
    else
        if Step == 3
            Vocv = polyval(pfit,SOC);
            Voltage = Vol;
            Current = Cur;
        end
    end
end

if Step>=4
    Vocv_last_2 = Vocv_last_1;
    Vocv_last_1 = Vocv;
    Vocv = polyval(pfit,SOC);
    Voltage_last_2 = Voltage_last_1;
    Voltage_last_1 = Voltage;
    Voltage = Vol;
    Current_last_2 = Current_last_1;
    Current_last_1 = Current;
    Current = Cur;
end
    
U = Voltage-Vocv;
U_last_1 = Voltage_last_1-Vocv_last_1;
U_last_2 = Voltage_last_2-Vocv_last_2;

if Step>=3
%     fai=[U_last_1,U_last_2,u(2),u(8),u(9)]';
    fai=[Current,Current_last_1,Current_last_2,U_last_1,U_last_2]';
    K_k = Pk_1*fai/(lamda+fai'*Pk_1*fai); 
    
    if Step==3
        e_k = -U - fai'*cs0;
        cs = cs0 + K_k*e_k;

        k1=cs(1);
        k2=cs(2);
        k3=cs(3);
        k4=cs(4);
        k5=cs(5);

        a = (k1-k2+k3)/(1+k5-k4);
        b = 4*(k1-k3)/(T*(1-k4+k5));
        c = 4*(k1+k2+k3)/(T^2*(1-k4+k5));
        d = 4*(1-k5)/(T*(1-k4+k5));
        e = 4*(1+k5+k4)/(T^2*(1-k4+k5));

        R0 = a;
        tau1 = (d+sqrt(complex(d^2-4*e)))/(2*e) ; %大时间尺度
        tau2 = (d-sqrt(complex(d^2-4*e)))/(2*e) ; %小时间尺度
        R1 = ((b-a*d)-(c-a*e)*tau1)/(e*(tau2-tau1));
        R2 = c/e-a-R1;
        C1 = tau1/R1;
        C2 = tau2/R2;
    end

    if Step~=3
        e_k = -U - fai'*cs;
        cs = cs + K_k*e_k;
        k1=cs(1);
        k2=cs(2);
        k3=cs(3);
        k4=cs(4);
        k5=cs(5);

        a = (k1-k2+k3)/(1+k5-k4);
        b = 4*(k1-k3)/(T*(1-k4+k5));
        c = 4*(k1+k2+k3)/(T^2*(1-k4+k5));
        d = 4*(1-k5)/(T*(1-k4+k5));
        e = 4*(1+k5+k4)/(T^2*(1-k4+k5));

        R0 = a;
        tau1 = (d+sqrt(complex(d^2-4*e)))/(2*e) ; %大时间尺度
        tau2 = (d-sqrt(complex(d^2-4*e)))/(2*e) ; %小时间尺度
        R1 = ((b-a*d)-(c-a*e)*tau1)/(e*(tau2-tau1));
        R2 = c/e-a-R1;
        C1 = tau1/R1;
        C2 = tau2/R2;
    end

    P_k = (Pk_1-K_k*fai'*Pk_1)/lamda;
    Pk_1 = P_k;              %给下次循环用
    % lamda = 1-(1-fai'*K_k)*e_k^2/sigma;
    % if lamda <= 0
    %     lamda = 0.05;
    % end
    Ut=Vocv-fai'*cs;
    error = Vol-Ut;
else
    k1=cs0(1);
    k2=cs0(2);
    k3=cs0(3);
    k4=cs0(4);
    k5=cs0(5);

    a = (k1-k2+k3)/(1+k5-k4);
    b = 4*(k1-k3)/(T*(1-k4+k5));
    c = 4*(k1+k2+k3)/(T^2*(1-k4+k5));
    d = 4*(1-k5)/(T*(1-k4+k5));
    e = 4*(1+k5+k4)/(T^2*(1-k4+k5));

    R0 = a;
    tau1 = (d+sqrt(complex(d^2-4*e)))/(2*e) ; %大时间尺度
    tau2 = (d-sqrt(complex(d^2-4*e)))/(2*e) ; %小时间尺度
    R1 = ((b-a*d)-(c-a*e)*tau1)/(e*(tau2-tau1));
    R2 = c/e-a-R1;
    C1 = tau1/R1;
    C2 = tau2/R2;
    error=0;
end

re=[real(R0);real(R1);real(R2);real(C1);real(C2);lamda];
y = re;