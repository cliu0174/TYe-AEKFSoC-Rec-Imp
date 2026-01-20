function y = FFRLS_Function_one_order(Vol, Cur, Step)

cs0= [0.2755;
    0.9173;
    -0.0018;
    -0.0035];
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

persistent k2_last_1;
if isempty(k2_last_1)
    k2_last_1 = cs0(3);
end

persistent Pk_1;
if isempty(Pk_1)
    Pk_1 = 10*eye(4,4);
end

persistent Voltage;
persistent Voltage_last_1;
persistent Current;
persistent Current_last_1;

if Step == 1
    Voltage_last_1 = Vol;
    Current_last_1 = Cur;
else
    if Step == 2
        Voltage = Vol;
        Current = Cur;
    end
end

if Step>=3
    Voltage_last_1 = Voltage;
    Voltage = Vol;
    Current_last_1 = Current;
    Current = Cur;
end

if Step>=2
    fai=[1,Voltage_last_1,Current,Current_last_1]';
    K_k = Pk_1*fai/(lamda+fai'*Pk_1*fai); 
    
    if Step==2
        e_k = Voltage - fai'*cs0;
        cs = cs0 + K_k*e_k;

        k0=cs(1);
        k1=cs(2);
        k2=cs(3);
        k3=cs(4);

        R0 = -k2;
        R1 = (k3+k1*k2_last_1)/(k1-1);
        C1 = 2*T/(R1*(k1-1)*(k1-3));
    end

    if Step~=2
        e_k = Voltage - fai'*cs;
        cs = cs + K_k*e_k;
        
        k0=cs(1);
        k1=cs(2);
        k2=cs(3);
        k3=cs(4);

        R0 = -k2;
        R1 = (k3+k1*k2_last_1)/(k1-1);
        C1 = 2*T/(R1*(k1-1)*(k1-3));
    end

    P_k = (Pk_1-K_k*fai'*Pk_1)/lamda;
    Pk_1 = P_k;              %给下次循环用
    lamda = 1-(1-fai'*K_k)*e_k^2/sigma;
    if lamda <= 0
        lamda = 0.05;
    end
    k2_last_1 = k2;
else
    k0=cs0(1);
    k1=cs0(2);
    k2=cs0(3);
    k3=cs0(4);
    
    R0 = -k2;
    R1 = (k3+k1*k2_last_1)/(k1-1);
    C1 = 2*T/(R1*(k1-1)*(k1-3));
end

re=[real(R0);real(R1);real(C1);lamda];
y = re;