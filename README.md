# qi-harness

奇语（Qi）原生的 **LLM Agent 工程框架**（`v2.2.0`），基于 Harness Engineering 思路构建。

围绕模型调用提供完整生产闭环：**多模型原生适配（OpenAI / Anthropic / Gemini / DeepSeek）、链式 Agent 循环与生产护栏、MCP 客户端/服务端、ACP（Agent Client Protocol）IDE 通用协议服务端/客户端、三路记忆与混合检索、有向图检查点/HITL 编排、预算与重试熔断、结构化追踪与评估套件**。

## 安装与版本要求

要求 Qi `2026.12.29-1` 及以上版本。在项目的 `qi.toml` 中添加依赖：

```toml
[依赖]
Harness = "https://github.com/qilang-project/qi-harness"
```

或使用包管理器：`qi 包 添加 Harness`。在仓库根目录运行纯奇语离线测试门禁：

```bash
qi test tests
```

## 快速开始（纯链式 Builder）

推荐使用领域门面 `Harness.核心`（原聚合入口 `导入 Harness::{...}` 保持完全兼容）：

```qi
包 示例

导入 标准库.输入输出 作为 IO
导入 标准库.操作系统 作为 系统
导入 Harness.核心::{大模型, 创建代理}

函数 我的天气函数(参数JSON: 字符串): 字符串 {
    返回 `{"summary":"晴，22°C","city":"东京","temp":22}`;
}

函数 入口() {
    变量 密钥: 字符串 = 系统.获取环境变量("QI_LLM_KEY");

    // 1. 配置模型并开启会话（支持 OpenAI 兼容 / Anthropic / Gemini 原生协议）
    变量 会话: 整数 = 大模型("https://api.deepseek.com", 密钥, "deepseek-flash")
        .系统提示("你是简洁高效的中文工程助手。")
        .时间感知("Asia/Shanghai")
        .超时(60)
        .开启会话();

    // 2. 创建代理：开启生产护栏、只读工具缓存并注册只读工具
    变量 代理值 = 创建代理("助手", 会话)
        .最大步数设(15)
        .启用生产护栏()
        .启用只读缓存()
        .添加只读工具(
            "查天气",
            "查询指定城市天气",
            `{"type":"object","properties":{"city":{"type":"string"}},"required":["city"]}`,
            我的天气函数
        );

    // 3. 运行（自动并行 tool_calls 派发 + 只读去重 + 崩溃隔离 + 追踪）
    变量 回复: 字符串 = 代理值.运行("东京天气怎样？");
    IO.打印行(回复);

    // 也可链式挂载会话存储、MCP、技能库或流式输出
    // 代理值.装备MCP(描述符).装备技能库("./skills").流式运行("总结项目", 块回调);

    代理值.关闭();
}
```

## 领域门面导出（按需导入）

除了全量兼容入口 `Harness` 外，`src/facades/` 提供 5 个纯标准库领域门面，扩展能力（`Web` / `Graph`）则保留在 `src/extensions/` 下显式按需导入：

```qi
导入 Harness.核心::{大模型, 创建代理, 启用生产护栏};     // 最小 Agent 闭环
导入 Harness.可观测::{安装跨度采集器, 跨度树JSON, 创建套件}; // 追踪、跨度与评估
导入 Harness.MCP::{连接MCP_stdio, 装备MCP全部, 创建MCP服务}; // MCP 客户端与服务端
导入 Harness.ACP::{创建ACP服务, 绑定代理配置, 运行ACP服务, 基于标准输入输出连接ACP}; // ACP 服务端与客户端
导入 Harness.编排::{创建图, 带检查点运行图, 创建团队};       // 图控制流与多代理

// 可选扩展（按需显式引入，不污染默认编译依赖）
导入 Harness.观测台::{开观测台};          // 依赖 qi-web
导入 Harness.图记忆::{打开图记忆, 关联};   // 依赖 qi-graph + qi-kv
```

## 仓库结构

```text
qi-harness/
├── qi.toml                  # 包配置（版本 2.2.0，源码目录映射）
├── Harness.qi               # 兼容聚合导出入口
├── SKILL.md                 # AI 编程辅助技能说明
├── CHANGELOG.md             # 版本变更日志
├── src/
│   ├── core/                # 模型、对话、工具、受控工具、代理、链式、重试、预算、上下文
│   ├── runtime/             # 并发安全生命周期总线、运行上下文、运行日志、可靠流、出站安全
│   ├── guardrails/          # 分级自治权限、声明式策略与钩子、规划模式、验收器、注入/PII 护栏、意图与多模型路由
│   ├── memory/              # 词法记忆、向量语义记忆、SQLite 树形持久会话
│   ├── workflow/            # 有向图检查点/HITL、循环工程、多代理、子代理、常驻调度
│   ├── tools/               # 沙箱文件工具、文件检查点、沙箱命令工具、联网搜索、多模态、技能库、文档与混合检索
│   ├── mcp/                 # MCP stdio/HTTP 客户端、OAuth、资源/提示装备与服务端
│   ├── acp/                 # ACP v1（Agent Client Protocol）JSON-RPC 2.0 协议、服务端与客户端
│   ├── observability/       # JSONL/OTLP 追踪、调用跨度树、运行报告与评估套件
│   ├── facades/             # 领域门面（核心 / 可观测 / MCP / ACP / 编排）
│   └── extensions/          # 可选外部包扩展（web/ 与 graph/）
├── cmd/                     # 最小开发者 CLI（环境诊断与 SQLite 会话查看/导入导出）
├── docs/                    # 架构设计、API 矩阵、模式目录、MCP 与嵌入指南
├── examples/                # 按 7 大主题分类的可运行示例与完整应用
└── tests/                   # 纯奇语离线单元测试与集成测试套件
```

## 核心能力与文档导航

| 主题 | 说明 | 文档 / 入口 |
|---|---|---|
| **模块与 API 矩阵** | 领域门面、分层模块清单与链式方法速查 | [`docs/api-matrix.md`](docs/api-matrix.md) |
| **设计模式目录** | 分诊、并行、路由、循环工程与评估等模式 | [`docs/patterns.md`](docs/patterns.md) |
| **MCP 协议指南** | stdio / Streamable HTTP 客户端、双向回调与服务端 | [`docs/guides/mcp.md`](docs/guides/mcp.md) |
| **嵌入外部程序** | 评测适配器集成、trace 隔离与预编译实践 | [`docs/guides/embedding.md`](docs/guides/embedding.md) |
| **架构与路线图** | 核心设计原则、安全边界与演进规划 | [`docs/architecture/DESIGN.md`](docs/architecture/DESIGN.md) · [`docs/architecture/roadmap.md`](docs/architecture/roadmap.md) |
| **迁移与变更** | 版本升级说明与完整发布记录 | [`docs/MIGRATING.md`](docs/MIGRATING.md) · [`CHANGELOG.md`](CHANGELOG.md) |
| **可运行示例** | 7 大分类示例与端到端应用索引 | [`examples/README.md`](examples/README.md) |
| **AI 助手技能** | 面向 Agent/IDE 的完整 API 速查与约定 | [`SKILL.md`](SKILL.md) |

## 常用开发与检查命令

```bash
# 运行离线测试套件
qi test tests

# 只运行文档与导出一致性检查
qi test tests/docs

# 开发者 CLI（环境检查、SQLite 会话查看、ACP stdio 代理模式）
qi run cmd/qi-harness.qi -- check
qi run cmd/qi-harness.qi -- --db /tmp/sessions.db session list
qi run cmd/qi-harness.qi -- acp --name my-agent

# 运行入门示例
QI_LLM_KEY=sk-... qi run examples/01_quickstart/deepseek测试.qi
QI_LLM_KEY=sk-... qi run examples/01_quickstart/deepseek工具.qi
```

## License

[MITNC-1.0 (MIT + NO CLAUDE License)](LICENSE)
