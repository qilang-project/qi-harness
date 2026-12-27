# qi-harness 示例目录

示例按学习路径与主题分为 7 个目录。需要调用在线模型的示例默认通过环境变量读取密钥（如 `QI_LLM_KEY`），默认模型为 `deepseek-flash`。

## 目录导航

| 目录 | 主题 | 代表示例 |
|---|---|---|
| `01_quickstart/` | 快速开始、单轮问答、工具调用、流式与带图问答 | `教程_快速开始.qi`、`deepseek测试.qi`、`deepseek工具.qi`、`deepseek流式工具.qi`、`带图问答.qi`、`文件助手.qi` |
| `02_structured_and_prompt/` | 结构化输出（`询问`）、工具模式、提示模板与流语法 | `询问测.qi`、`询问嵌套测.qi`、`并行询问测.qi`、`工具模式_端到端.qi`、`提示模板测.qi` |
| `03_memory_and_rag/` | 词法/向量/图三路记忆、混合检索与上下文压缩 | `记忆示例.qi`、`向量记忆_语义检索.qi`、`图记忆_关系召回.qi`、`检索_端到端.qi`、`上下文_摘要压缩.qi` |
| `04_workflow_and_agents/` | 多代理分诊、循环工程、有向图检查点/HITL 与常驻调度 | `多代理_分诊.qi`、`循环_迭代标语.qi`、`图_检查点HITL.qi`、`图工作流示例.qi`、`常驻工示例.qi` |
| `05_mcp_and_skills/` | MCP stdio/HTTP 客户端与服务端、`agentskills.io` 技能库 | `mcp导航.qi`、`mcp_采样.qi`、`MCP服务HTTP_往返测.qi`、`技能示例.qi` |
| `06_reliability_and_observability/` | 护栏、预算熔断、重试、追踪跨度、评估套件与实时观测台 | `护栏_测试.qi`、`重试_熔断测.qi`、`追踪_跨度测.qi`、`评估套件测.qi`、`观测台演示.qi`、`代理服务示例.qi` |
| `07_apps/` | 完整端到端业务应用 | `家电门店助手.qi`、`自然语言待办.qi`、`仓库问答.qi`、`seo审计/` |
| `技能/` | 技能加载与渐进式披露测试 fixture（供 `tests/skills/技能_测试.qi` 使用） | `技能库/海盗腔/SKILL.md` |

## 常用运行命令

```bash
# 基础问答与工具调用
QI_LLM_KEY=sk-... qi run examples/01_quickstart/deepseek测试.qi
QI_LLM_KEY=sk-... qi run examples/01_quickstart/deepseek工具.qi
QI_LLM_KEY=sk-... qi run examples/01_quickstart/deepseek流式工具.qi

# 离线可运行示例（无需 API Key）
qi run examples/04_workflow_and_agents/图_计数循环.qi
qi run examples/04_workflow_and_agents/图_检查点HITL.qi
qi run examples/06_reliability_and_observability/护栏_测试.qi
qi run examples/06_reliability_and_observability/重试_熔断测.qi
qi run examples/06_reliability_and_observability/评估_打分测.qi
```
