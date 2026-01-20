# 平台期补偿功能 - 快速参考

## 🚀 一分钟上手

### 运行对比实验（最简单）

```bash
python compare_compensation_strategies.py
```

✅ 自动运行三种策略
✅ 生成对比图表
✅ 输出性能对比表

---

## ⚙️ 切换补偿策略

### 编辑配置文件

打开: `config/compensation_config.yaml`

修改这一行:

```yaml
compensation_strategy: 'exponential'  # 修改这里
```

### 三个选项

| 配置值 | 说明 | 特点 |
|--------|------|------|
| `'none'` | 无补偿（原始AEKF） | 基准测试 |
| `'linear'` | 线性补偿 | 精度高 (R²=0.871) |
| `'exponential'` | 指数衰减补偿 | 物理合理 (推荐) |

---

## 📊 查看结果

### 运行主程序

```bash
python main.py
```

### 查看输出

```
============================================================
平台期补偿统计
============================================================
补偿策略: 指数衰减补偿模型
平台期进入次数: 1
总补偿次数: 6671
平均补偿量: -0.3542%
最大补偿量: 1.2403%
============================================================
```

---

## 📁 重要文件

| 文件 | 作用 |
|------|------|
| `config/compensation_config.yaml` | **配置文件**（切换策略） |
| `compare_compensation_strategies.py` | **对比实验脚本** |
| `main.py` | 主程序 |
| `README_compensation_usage.md` | 详细使用说明 |

---

## 💡 常用命令

```bash
# 对比三种策略
python compare_compensation_strategies.py

# 运行单个策略（由配置文件控制）
python main.py

# 分析平台期特征
python analyze_dst_cycles.py

# 重新拟合补偿参数
python analyze_plateau_characteristics.py
```

---

## 🎯 推荐工作流

1. **首次使用**: 运行对比实验
   ```bash
   python compare_compensation_strategies.py
   ```

2. **查看结果**: 打开 `output/compensation_strategies_comparison.png`

3. **选择策略**: 根据对比结果编辑配置文件

4. **应用策略**: 运行 `python main.py`

---

## ⚠️ 故障排查

### 问题: 配置文件找不到

```bash
# 确保在项目根目录运行
cd e:\毕设代码\MATLAB_to_Python
python main.py
```

### 问题: 缺少依赖

```bash
pip install pyyaml
```

---

## 📖 更多帮助

- 详细说明: [README_compensation_usage.md](README_compensation_usage.md)
- 集成总结: [INTEGRATION_SUMMARY.md](INTEGRATION_SUMMARY.md)
- 模型分析: [README_plateau_compensation.md](README_plateau_compensation.md)
