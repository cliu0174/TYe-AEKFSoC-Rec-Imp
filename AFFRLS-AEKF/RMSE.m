function rmse = RMSE(y_true,y_pred)
% 确保向量长度一致
if length(y_true) ~= length(y_pred)
    error('两个向量的长度必须相同');
end
% 计算误差
errors = y_true - y_pred;
% 计算平方误差
squaredErrors = errors .^ 2;
% 计算平均平方误差
meanSquaredError = mean(squaredErrors);
% 计算均方根误差
rmse = sqrt(meanSquaredError);
disp(['均方根误差 (RMSE): ', num2str(rmse)]);
