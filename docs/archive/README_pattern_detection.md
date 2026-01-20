# 平台期模式检测功能说明

## 问题背景

在DST工况下，电池会经历多个充放电循环，电压并非单调递减。如果使用简单的**阈值判断**（电压范围 + SOC范围），会在每个循环的特定阶段都触发"进入平台期"的判断，导致**误识别**和**补偿错乱**。

### 示例问题

```
阈值判断方法可能检测到:
平台期#1: 1000s - 1500s   (第1个循环)
平台期#2: 2000s - 2500s   (第2个循环) ← 误识别
平台期#3: 3000s - 3500s   (第3个循环) ← 误识别
平台期#4: 12846s - 19517s (真正的平台期)
...

结果: 补偿在错误的时间段被激活！
```

---

## 解决方案: 模式周期分析方法

基于 `analyze_dst_cycles.py` 的思路，实现**在线平台期检测器**，通过以下步骤准确识别平台期：

### 核心思路

1. **识别充放电模式周期**
   - 基于电流特征识别: charge / discharge / rest
   - 合并成完整周期（如 charge → discharge → rest）

2. **计算周期特征**
   - 提取每个周期的平均电压
   - 建立时间-电压特征序列

3. **分析电压变化率**
   - 计算电压梯度（相邻周期电压差）
   - 识别低变化率区域（梯度 < 阈值）

4. **定位中期平台**
   - 限定在中期（25%-75%时间范围）
   - 寻找最长的连续低变化率区域

### 优势

✅ **避免误识别**: 通过周期分析和梯度计算，只在真正的平台期触发
✅ **物理合理**: 符合电池放电特性（平台期出现在中期）
✅ **鲁棒性强**: 对噪声和短暂波动不敏感

---

## 使用方法

### 1. 配置文件设置

编辑 `config/compensation_config.yaml`:

```yaml
plateau_detection:
  enabled: true

  # 选择检测方法
  method: 'pattern'  # 使用模式周期分析（推荐）
  # method: 'threshold'  # 简单阈值判断（快速但可能误判）

  # 模式检测参数
  pattern_detection:
    window_size: 5000            # 滑动窗口大小（秒）
    cycle_min_duration: 300      # 最小周期长度（秒）
    gradient_percentile: 60      # 电压梯度阈值百分位
    mid_range_start: 0.25        # 中期起始比例（25%）
    mid_range_end: 0.75          # 中期结束比例（75%）
    min_plateau_cycles: 2        # 最小连续平台周期数
```

### 2. 运行测试对比

```bash
# 测试两种检测方法并生成对比图
python test_pattern_detection.py
```

**输出:**
- 控制台: 两种方法的检测统计
- 图表: `output/detection_method_comparison.png`

### 3. 集成到main.py

无需修改代码！配置文件已自动生效：

```bash
# 直接运行主程序
python main.py
```

补偿器会自动使用模式检测方法。

---

## 参数调优指南

### window_size (滑动窗口大小)

```yaml
window_size: 5000  # 秒
```

- **作用**: 检测器分析的数据范围
- **调整原则**:
  - 太小 (< 2000s): 数据不足，无法识别完整周期
  - 太大 (> 10000s): 响应慢，延迟高
  - **推荐**: 5000s（约1.4小时）

### cycle_min_duration (最小周期长度)

```yaml
cycle_min_duration: 300  # 秒
```

- **作用**: 过滤太短的周期（可能是噪声）
- **调整原则**:
  - 太小: 噪声周期被误认为有效周期
  - 太大: 有效短周期被过滤
  - **推荐**: 300s（5分钟）

### gradient_percentile (梯度阈值百分位)

```yaml
gradient_percentile: 60  # 百分位
```

- **作用**: 定义"低变化率"的阈值
- **调整原则**:
  - 太低 (< 50): 平台期判断过严，可能漏检
  - 太高 (> 80): 平台期判断过松，可能误检
  - **推荐**: 60（低于60%梯度的周期被认为是平台）

### mid_range (中期范围)

```yaml
mid_range_start: 0.25  # 25%
mid_range_end: 0.75    # 75%
```

- **作用**: 限定平台期搜索范围（避免首尾）
- **调整原则**:
  - 根据实际数据调整
  - 平台期通常出现在放电中期
  - **推荐**: 25%-75%

### min_plateau_cycles (最小平台周期数)

```yaml
min_plateau_cycles: 2  # 个
```

- **作用**: 要求连续多少个周期才算平台期
- **调整原则**:
  - 太小 (= 1): 单个低梯度周期就触发，可能误检
  - 太大 (> 3): 要求过严，可能漏检
  - **推荐**: 2

---

## 两种方法对比

| 特性 | 阈值判断 | 模式周期分析 |
|------|----------|--------------|
| **实现复杂度** | 简单 | 中等 |
| **计算开销** | 极低（O(1)） | 低（周期性分析） |
| **误识别率** | ⚠️ 高（DST工况） | ✅ 低 |
| **响应延迟** | 即时 | ~500s（分析间隔） |
| **鲁棒性** | 弱（对噪声敏感） | 强（梯度平滑） |
| **适用场景** | 单调放电工况 | 循环充放电工况（DST） |

### 推荐使用场景

| 工况类型 | 推荐方法 | 原因 |
|---------|---------|------|
| **DST（动态应力测试）** | 模式周期分析 | 避免充放电循环导致的误识别 |
| **NEDC（欧洲循环）** | 模式周期分析 | 同样存在循环模式 |
| **恒流放电** | 阈值判断 | 电压单调下降，阈值判断足够 |
| **HPPC（混合脉冲）** | 模式周期分析 | 脉冲会导致电压波动 |

---

## 实现细节

### 在线检测器架构

```python
OnlinePlateauDetector
├── 滑动窗口 (deque)
│   ├── voltage_window
│   ├── current_window
│   └── time_window
│
├── 模式识别
│   ├── _identify_pattern()        # charge/discharge/rest
│   ├── _update_pattern_history()  # 记录模式切换
│   └── _extract_cycles()          # 提取完整周期
│
├── 特征计算
│   └── _calculate_cycle_features()  # 周期平均电压
│
├── 平台期检测
│   └── _detect_plateau_from_features()  # 梯度分析
│
└── 状态更新
    └── update()  # 每秒调用一次
```

### 调用流程

```python
# 在AEKF的estimate()循环中
for k in range(len(current)):
    # ... AEKF估计 ...

    # 更新补偿器（内部调用在线检测器）
    compensator.update_state(k, voltage[k], soc, current[k])

    # 应用补偿（如果在平台期）
    if compensator.in_plateau:
        soc = compensator.compensate(soc, k)
```

---

## 输出示例

### 控制台输出（verbose=true）

```
============================================================
平台期补偿器已初始化
============================================================
补偿策略: 指数衰减补偿模型
平台期检测: 启用
  检测方法: 模式周期分析
  窗口大小: 5000秒
  梯度阈值: 60百分位
============================================================

[pattern] [12846s] 进入平台期 #1: V=3.2635V, SOC=0.7521
[pattern] [19517s] 退出平台期 #1: 持续6671秒, V=3.2745V, SOC=0.6012

============================================================
平台期补偿统计
============================================================
补偿策略: 指数衰减补偿模型
平台期进入次数: 1                    ← 正确识别1个平台期
总补偿次数: 6671
平均平台期时长: 6671.0秒
============================================================
```

### 对比图表

运行 `python test_pattern_detection.py` 生成3面板对比图：

1. **阈值方法**: 显示红色区域（可能有多个误识别）
2. **模式方法**: 显示绿色区域（准确识别真正平台期）
3. **电流曲线**: 显示充放电模式，帮助理解周期结构

---

## 故障排查

### 问题1: 平台期未检测到

**症状**: `平台期进入次数: 0`

**可能原因**:
1. 窗口数据不足（< window_size）
2. 周期识别失败（电流阈值不合适）
3. 梯度阈值过严（gradient_percentile太低）

**解决方法**:
```yaml
# 放宽参数
pattern_detection:
  window_size: 3000           # 减小窗口要求
  cycle_min_duration: 200     # 放宽最小周期
  gradient_percentile: 70     # 提高百分位
```

### 问题2: 检测到多个平台期

**症状**: `平台期进入次数: 3+`

**可能原因**:
1. 梯度阈值过松（gradient_percentile太高）
2. 中期范围过宽
3. 最小周期数过小

**解决方法**:
```yaml
# 收紧参数
pattern_detection:
  gradient_percentile: 50     # 降低百分位
  mid_range_start: 0.30       # 收紧中期范围
  mid_range_end: 0.70
  min_plateau_cycles: 3       # 提高最小周期数
```

### 问题3: 检测延迟过大

**症状**: 实际进入平台期后很久才触发

**可能原因**:
- `analysis_interval` 过大（默认500s）

**解决方法**:
修改 `algorithms/online_plateau_detector.py`:
```python
self.analysis_interval = 300  # 从500s改为300s
```

---

## 文件清单

| 文件 | 说明 |
|------|------|
| `algorithms/online_plateau_detector.py` | 在线检测器核心实现 |
| `algorithms/plateau_compensator.py` | 补偿器（集成检测器） |
| `config/compensation_config.yaml` | 配置文件 |
| `test_pattern_detection.py` | 检测方法对比测试脚本 |
| `README_pattern_detection.md` | 本文档 |

---

## 版本历史

### v1.0 (2026-01-13)
- ✨ 实现在线平台期检测器
- ✨ 集成到补偿器，支持method切换
- ✨ 配置文件支持pattern_detection参数
- ✨ 添加对比测试脚本
- 📖 完整文档

---

## 参考

- 离线分析脚本: `analyze_dst_cycles.py`
- 补偿功能说明: `README_compensation_usage.md`
- 集成总结: `INTEGRATION_SUMMARY.md`

---

**推荐配置（DST工况）**:

```yaml
plateau_detection:
  enabled: true
  method: 'pattern'  # 模式周期分析
  pattern_detection:
    window_size: 5000
    cycle_min_duration: 300
    gradient_percentile: 60
    mid_range_start: 0.25
    mid_range_end: 0.75
    min_plateau_cycles: 2
  verbose: true
```

**直接运行**:
```bash
python main.py
```

✅ 准确识别平台期，避免误补偿！
