# Engineering notes / 技术详解

## 一次完整的请求

用 A 板墙宽 4.2 米需要几张作为例子：

1. 浏览器 POST /api/ask，JSON 内容为 question、context。
2. agent.py 根据原问题选 estimate_panels。本地默认由规则选；若设置 BOARD_CHAT，向本机模型发 tools schema，要求返回工具名和原问题，检查与业务预期是否相符。模型无法通过工具名直接执行任意代码。
3. vectors.py 把问题映射到与资料相同坐标空间，结合余弦相似度与关键词分数。SQLite 以 BLOB 保存向量，NumPy 做逐条余弦检索；没有 HNSW / FAISS 等近似索引。
4. engine.py 对产品、主题候选进行筛选，读取 A 板规格 1000 mm。measure 使用单位换算、math.ceil(4200 / 1000) 得到 5 张。发现门窗、多面墙、非法或缺失单位时转人工。
5. agent.py 输出 state、refs、calc、search、route、tool、errors、attempts。非计算且状态 ok 时，已配置本机模型可接收 tool role 的结果进行第二次草稿生成。
6. journal.py 仅保存工具名、状态、引用编号、耗时、错误、请求次数和反馈，而非客户问题或答复原文；界面的待核实记录则由用户主动保存在浏览器 localStorage。runtime 数据库不进入仓库。

## 技术词汇

| 名词 | 含义与在项目中的体现 |
| --- | --- |
| API | 程序沟通的接口。app.py 提供问答和反馈接口。 |
| JSON | 结构化文本，工具参数与接口结果都用这种格式。 |
| Embedding | 将文本表示为向量。默认是 LSA 统计嵌入；也可接入本地神经网络模型。 |
| LSA | 从语料词权重矩阵提取较少的共同变化方向。本项目最多 32 维。 |
| BM25 | 依据词频、逆文档频率和长度归一化的关键词匹配。 |
| RAG | 先检索资料再生成；本地默认只检索并返回整理好的答案，接入生成模型才执行完整 RAG。 |
| Function Calling | 模型按 schema 返回工具请求，程序检查后调用函数；模型本身不执行函数。 |
| CI | 提交后自动检查代码，配置在 .github/workflows/ci.yml。 |
| Evaluation | 预先确定题目和参考结果，再统计实际命中。 |

## 模型连接与测试

可选设置 BOARD_CHAT、BOARD_EMBED、BOARD_PORT（默认 11434）。环境变量不自动从 .env.example 读取。模型服务必须支持对应 OpenAI 兼容接口、批量 embedding 或 tools。仅调用 127.0.0.1，拒绝 HTTP 跳转。确认本机推理服务不会自行代理到外部。首次向量请求构建整批索引，随后单次查询通常生成一个查询向量；对话请求每题最多 2 次。代码不含密钥。

模型更换、资料更新时按实际模型名重新索引；同名模型内容改变应停服务并删除 runtime/vectors.db。运行 `python evaluate.py --model` 需要主动配置 BOARD_CHAT，将发起 46 道题的模型测试（最多 92 次聊天请求尝试）。报告区分工具选择成功、异常回退、10 道抽查草稿覆盖数及关键词初筛。引用和数字校验不是答案语义正确性的充分条件，仍需人工审核。

默认 `python evaluate.py` 强制关闭模型；`python -m unittest -v` 使用模拟接口及临时 SQLite。测试没有连接真实模型或企业系统。

## HTTP endpoints

| 方法 | 路径 | 内容 |
| --- | --- | --- |
| GET | / | Live chat UI |
| GET | /report | Live evaluation UI |
| GET | /api/status | 配置与知识数量 |
| POST | /api/ask | {"question":"A板多宽","context":""} |
| POST | /api/feedback | {"id":1,"correct":true} |
| GET | /api/report | Recent metadata and evaluation |
| POST | /api/evaluate | {} (offline only) |

## 可复现演示

运行 `python scripts/demo_record.py`（需 requirements-dev.txt）可以重新执行 4 道示例，通过临时数据库生成 docs/demo-data.json 与 docs/demo.html。运行 `python scripts/render_demo.py` 需要额外安装 Pillow、FFmpeg 和 CJK 字体；设置 DEMO_FONT 与 DEMO_FONT_BOLD 为字体文件绝对路径，可重做 6 张图和 60 秒视频。图表反映运行时实际 API 返回，非浏览器截图。

在已安装 Chromium 的电脑可运行 `python -m pip install playwright`、`python -m playwright install chromium`，先启动本机 app.py，再执行 `python scripts/capture_ui.py` 尝试捕捉真实 UI 截图，输出到忽略的 demo-build/。发布环境未运行此脚本（浏览器组件不可用）。

## 学习练习

- 先预测：墙宽 4 米和 4.01 米分别需要多少张？用 agent.py 验证。
- 在 tests/cases.json 增加一条独立预期值，运行 evaluate.py。
- 将 A 板更改为 800 mm，需要一起更新脚本生成的知识文本和 width_mm，并人工重设受影响的测试。仅替换一处文本会造成知识与计算冲突。
- 看工具选择测试，理解为什么不允许模型将用户输入的墙宽随意改写。

## Pending

真实模型联调、浏览器 UI 录屏、多用户权限、数据库并发和性能测试、基于独立真实业务题的语义评估。项目为本地原型，不对外网开放。

