# 材知 BoardWise-Agent

企业产品知识库与智能问答 Agent（公开演示版）｜[English](README.md)

![项目概览](docs/assets/overview.png)

## 项目背景

企业售前咨询、产品培训和运营审核存在资料分散、相似商品规格混淆、重复计算及答复缺少依据等问题。项目将产品知识、检索、工具调用、输出校验与评测放到一个本地可运行的工作台。

**公开版使用自主编写的虚构样例：3 类产品、42 条知识。** 所有规格、颜色、样品、交付等内容均为演示设定，不代表真实产品，不用于实际采购或施工。原始公司资料未包含在本仓库。

## 技术亮点

- 混合检索：中文单字/双字、TF-IDF、BM25、LSA 稠密向量或可选本地 Embedding，SQLite 存储向量。
- Agent 工具调度：工具清单、结构化请求、参数校验、白名单调用、异常回退。
- 可靠性：产品与主题筛选、原文引用、资料不足/风险复核状态、模型草稿数字和引用校验。
- 工程化：运行日志、人工反馈、离线回归评测、接口测试、GitHub Actions 配置。

![技术架构](docs/assets/architecture.svg)

默认不调用真实大模型，由规则选择工具并输出整理后的证据。可选本机模型协议已编写，真实模型尚未联调；专用向量数据库、多模型自主规划、长期记忆、生产级权限体系尚未实现。

## 快速上手

Mac 解压目录后执行 `bash 启动Mac.command`（首次安装依赖需要网络）。
也可以：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py --no-browser
```

打开 http://127.0.0.1:8765 。Windows 可在 PowerShell 用 `python -m venv .venv`，再执行 `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` 和 `.\.venv\Scripts\python.exe app.py --no-browser`。停止服务按 Ctrl+C。

建议先下载 [交互回放](docs/demo.html)，浏览器打开后可切换预先实际运行过的案例，不需要服务。该回放不会执行新的问题。实时提问使用上面的 Python 程序。也可下载 [60秒演示视频](docs/assets/demo.mp4)；图和视频为真实离线接口记录的可视化讲解，非浏览器录屏。

| 演示问题 | 观察点 |
| --- | --- |
| A板和B板宽度都能定制吗？ | 区分产品，引用证据 |
| A板墙宽4.2米要几张？ | 4200 ÷ 1000 向上取整为5张 |
| A板墙宽4.2米有门窗要几张？ | 转复核，不硬算 |
| A板导热系数是多少？ | 缺少依据时拒绝补造 |

## 测试结果

![评测运行记录](docs/assets/evaluation.png)

- 固定题库业务回归：46/46（状态、引用集合和指定计算结果）。
- 向量召回：37/41（至少一个预期依据进入前三）。
- 资料答复要点：10/10（关键词规则核验）。
- 专项及 HTTP 接口测试：11/11。真实模型回答准确率尚不可用。

```bash
python agent.py "A板墙宽4.2米要几张？"
python -m pip install -r requirements-dev.txt
python -m unittest -v
python evaluate.py
```

详细测试边界见 [验证说明](docs/validation.md)。GitHub Actions 已配置，尚未推送到 GitHub 运行。

## 文件分工与学习路线

先读 `data/sample_C.md` 和 `data/catalog.json`，再读 `app.py`、`agent.py`、`engine.py`、`vectors.py`、`journal.py`、`evaluate.py`。
[工程实现与术语](docs/engineering.md) 中给出了完整调用链、模型连接方法以及学习练习。

更新公开样例数据：修改 `scripts/build_sample_catalog.py` 并运行 `python scripts/build_sample_catalog.py`，然后重启应用、执行全部测试。也可以将人工核对过的新资料按 [导入示例](tests/import-example.md) 格式追加，先使用预览再加 `--apply`。更新资料应同步测试题库。生成的 runtime 数据库、客户问题、环境配置不要提交。

项目当前为本地单用户原型，未对企业生产环境部署。MIT 许可覆盖本项目公开代码和原创文档，第三方依赖使用各自的许可。

