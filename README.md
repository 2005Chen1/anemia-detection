# 基于血液检查指标的贫血预测

《智能开发综合实践》课程设计项目。用公开血常规数据集（Anemia Dataset）训练二分类模型，
判断受检者是否贫血，并对模型学到的判别规则做解释。

数据集：1421 条原始记录，共 6 列（5 个特征 + 1 个标签）。去重后剩 534 条，按 8:2 分层划分为
427 条训练集与 107 条测试集。

---

## 一、运行环境

| 项 | 版本 |
| --- | --- |
| Python | 3.11.x（3.10 / 3.12 一般也可以） |
| pandas | 3.1.1 |
| numpy | 2.4.6 |
| scikit-learn | 1.9.1 |
| matplotlib | 3.11.2 |
| seaborn | 0.13.2 |
| joblib | 1.6.0 |

`requirements.txt` 里写的是 **精确版本**，装出来的环境与本项目产出的数字一致。
如果只想大致跑通，可以把 `==` 改成 `>=`。

---

## 二、在 PyCharm 里怎么跑（推荐）

1. **打开项目**
   PyCharm → `File` → `Open`，选中本项目根目录（就是含 `main.py` 的这一层），不要只打开 `src`。

2. **确认解释器**
   `File` → `Settings` → `Project: xxx` → `Python Interpreter`。
   选一个 Python 3.11 的解释器；没有的话点右上角 `Add Interpreter` → `Add Local Interpreter`
   → `Virtualenv Environment` → `New`，位置填项目里的 `.venv`，Base interpreter 选 Python 3.11。

3. **装依赖**
   打开 PyCharm 底部的 `Terminal`（终端），确认提示符前面有 `(.venv)`，然后执行：

   ```bat
   pip install -r requirements.txt
   ```

   如果下载慢，用国内镜像：

   ```bat
   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
   ```

4. **运行**
   在左侧文件树里右键 `main.py` → `Run 'main'`。
   或者打开 `main.py`，点编辑器右上角的绿色三角。

5. **看结果**
   控制台会依次打印六个阶段（数据质量检查、探索性分析、训练调参、测试集评估、规则发现、
   汇总）。跑完后 `outputs/` 目录里会有：

   | 文件 | 内容 |
   | --- | --- |
   | `figures/fig1~fig10.png` | 全部 10 张图表 |
   | `models/best_model.joblib` | 训练好的随机森林模型 |
   | `cv_results.csv` | 五类模型的交叉验证结果 |
   | `test_metrics.csv` | 测试集指标 |
   | `threshold_analysis.csv` | 阈值扫描结果 |
   | `ablation.csv` | 特征消融实验结果 |
   | `gender_threshold.csv` | 分性别血红蛋白阈值扫描 |
   | `summary.json` | 全部结果汇总 |

---

## 三、用命令行怎么跑

```bat
:: 在项目根目录
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

---

## 四、跑一次要多久

在 i5 / 16G 的笔记本上约 **2～3 分钟**，绝大部分时间花在随机森林与梯度提升的网格搜索上
（5 折交叉验证 × 12 组参数）。中途看到控制台停住不动是正常的。

---

## 五、单样本预测

`src/predict.py` 提供了一个可以直接调用的接口：

```bat
python src/predict.py --gender 1 --hemoglobin 10.5 --mch 22 --mchc 30 --mcv 82
```

输出贫血概率与判定结果。需要先跑过一次 `main.py`（要有训练好的模型）。

---

## 六、目录结构

```
.
├── main.py                 一键跑完整流程
├── requirements.txt
├── data/
│   └── anemia.csv          原始数据（1421 条）
├── src/
│   ├── config.py           全局配置：路径、特征列、随机种子、绘图样式
│   ├── data_prep.py        数据读取、质量检查、清洗、分层划分
│   ├── eda.py              探索性分析，输出图 1~4
│   ├── train.py            五类模型 5 折交叉验证 + 网格搜索
│   ├── evaluate.py         测试集评估，输出图 5~8
│   ├── rule_discovery.py   决策树规则发现 + 特征消融，输出图 9~10
│   └── predict.py          单样本预测
└── outputs/                运行后生成
```

---

## 七、常见问题

**Q：`ModuleNotFoundError: No module named 'config'`**

用 PyCharm 直接点运行时，`main.py` 会自动把 `src` 加进 `sys.path`；如果报这个错，说明你运行的
不是根目录下的 `main.py`，而是 `src` 里的某个文件。改从根目录的 `main.py` 启动即可。

**Q：图表里中文变成方块**

`src/config.py` 里已经指定了 `Microsoft YaHei` / `SimHei`。如果系统里一个都没有，
装一个中文字体，或把 `font.sans-serif` 改成你机器上有的中文字体名。

**Q：`SVC(probability=True)` 报 FutureWarning**

scikit-learn 1.9 起该参数被标记为弃用（1.11 移除），只是警告，不影响本项目的运行结果。

**Q：结果和报告里的数字对不上**

先确认 `requirements.txt` 里的版本是否装对了，尤其是 scikit-learn。数据划分用了固定随机种子
（`RANDOM_STATE = 42`），只要版本一致，结果就是可复现的。
