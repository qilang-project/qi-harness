# Changelog

All notable changes to qi-harness are recorded here. The project follows semantic versioning. Breaking changes must be called out and accompanied by migration instructions.

## [Unreleased]

## [2.2.1] - 2026-12-29

### Added
- **ACP 客户端实战便捷原语**（`Harness.ACP` / `src/acp/ACP客户端.qi`）：
  - `设置ACP会话配置(客户端, 会话ID, 配置ID, 配置值)` 及链式方法 `.设置配置(...)`：原生封装 `session/set_config_option`，支持在热会话上动态切换 `model` / `thought_level` / `mode` 等配置项。
  - `构造ACP图文块JSON(提示文本, 图片DataURI组JSON)`、`发送ACP图文提示(...)` 及链式方法 `.图文提示(...)`：将标准浏览器 Data URI 图片数组直接构造为 ACP `image` + `text` 多模态 `ContentBlock[]`。
  - `选择ACP权限选项(参数JSON, 是否允许)`：从 `session/request_permission` 的 `options[]` 自动挑选 `allow_once` / `reject_once` 对应 `optionId`，未匹配时安全回落 `cancelled`。

## [2.2.0] - 2026-12-29

### Added
- **ACP v1（Agent Client Protocol）完整支持**（新增领域门面 `Harness.ACP` 及 `src/acp/` 三个核心模块）：
  - **零 I/O 协议层**（`src/acp/ACP协议.qi`）：JSON-RPC 2.0 帧与错误码、整型/字符串请求 `id` 兼容、`session/update` 通知构造、多块 `prompt` 解析、`ToolKind` 推断与线程安全内存双工通道（`内存线路`）。
  - **全双工 Agent 服务端**（`src/acp/ACP服务.qi`）：支持 `initialize` / `authenticate` / `session/new` / `session/load`（内存 + 可选 SQLite `会话存储` 历史重放）/ `session/prompt` / `session/cancel`（联动 `标准库.取消`）/ `session/set_mode`（联动 `Harness.规划模式`），支持反向调用客户端 `session/request_permission`、`fs/*`、`terminal/*`，提供 `装备ACP客户端工具` 与 `绑定ACP审批回调`（支持 `allow_always` 缓存；stdio 模式自动屏蔽 stdout 追踪污染）。
  - **全双工客户端与工具桥接**（`src/acp/ACP客户端.qi`）：支持 stdio 子进程与自定义读写传输、处理服务端反向审批/文件/终端请求，并提供 `包装ACP为工具` 将外部 ACP Agent 接入 `Harness` 代理编排。
  - **CLI 子命令**：`cmd/qi-harness.qi` 新增 `acp` 子命令（`--echo` / `--name` / `--system` / `--db`），可直接接入 Zed / JetBrains 等支持 ACP 的 IDE。
  - 新增 3 套 ACP 测试套件（`tests/acp/ACP协议与服务端_测试.qi`、`tests/acp/ACP环回与取消_测试.qi`、`tests/acp/ACP代理桥接_测试.qi`，120 条断言）。

## [2.1.0] - 2026-12-29

### Added
- **MCP 按白名单/黑名单通配符安全装备**（`MCP工具名匹配模式`、`装备MCP带过滤`、`延迟装备MCP带过滤`）：支持逗号分隔通配模式（如 `get_*,list_*`）与拒绝黑名单优先拦截，物理隔离高危写工具。
- **远程 HTTP MCP 会话失效自动重握手**：`发送请求` 遇到 `Session not found` / `-32001` / 404 时自动重新 `initialize` 握手并透明重放请求，隔离上游服务端重启导致的会话过期。
- **带工具能力的结构化 JSON 代理运行**（`提取结构化JSON`、`结构化代理运行`）：支持先调用工具查询真实数据再输出符合 Schema 约束的 JSON，自动剥离 Markdown 代码块并在首轮输出非合法 JSON 时自动纠偏 1 轮。
- 新增回归测试 `tests/mcp_filter_structured_test.qi`。

## [2.0.0] - 2026-12-29

### Breaking Changes

- **全面迁移至 Qi v3 语法与标准库新命名**：适配点号模块访问、块级 `实现`、`遍历 ... 取` 与标准库命名规范，不再兼容 Qi `2026.12.29-1` 之前的编译器。
- **公开函数更名（按奇语中文命名规范统一前置修饰语与自然汉语状态词）**：
  - `是中断` → `已中断`（`Harness.图`）
  - `是完成` → `已完成`（`Harness.图`）
  - `运行图带检查点` → `带检查点运行图`（`Harness.图`）
  - `是节点已完成` → `节点已完成`（`Harness.图`）
  - `是运行完成` → `运行已完成`（`Harness.图`）
  - `运行图工作流带检查点` → `带检查点运行图工作流`（`Harness.图工作流`）
  - `是失败` → `已失败`（`Harness.重试`）
  - `是钩子拒绝` → `为钩子拒绝`（`Harness.策略`）
  - `是本地嵌入` → `为本地嵌入`（`Harness.向量记忆`）
  - `是推理在前` → `推理在前`（`Harness.文本转查询`）

### Changed

- 最低 Qi 版本升至 `2026.12.29-1`（`Qi源码基线` 更新为 `qi 2026.12.29-1`）。
- 依赖版本升级：`Web` `0.3.2` → `0.6.0`、`Graph` `0.3.0` → `0.4.0`、开发依赖 `CLI` `2026.424.1` → `2026.1229.1`。

## [1.2.0] - 2026-12-28

### Added

- `启用语义记忆`（链式 `.语义记忆`）：`带记忆运行` 除关键词外也按意思召回；可选，嵌入不可用时只用关键词。

### Changed

- 最低 Qi 版本升到 2026.12.28-2（修复 Linux 上 `列出目录` / `分割` 可能崩溃）。

## [1.1.0] - 2026-12-28

### Added

- 本地嵌入模型：嵌入端点可写 `local://multilingual` 或 `local://english`，`qi-harness model install <名>` 安装；需要 Qi 2026.12.28-1。
- `重算向量`、`搜索向量`、`嵌入查询`、`嵌入模型标识`、`语义记住带模型向量`。
- `取消订阅生命周期事件`（及 `按总线` 版本）：按订阅编号取消单个订阅。

### Changed

- 向量记忆记录每条向量的模型，检索不再混用不同模型的向量；旧库打开时自动加列。
- 报告适配器、文件 / 命令 / 技能 / MCP / 图记忆工具改用捕获变量的闭包，不再往工具参数里注入内部字段，也不再有 8 / 16 个的数量上限；`文件沙箱槽位上限()` 等返回整数最大值。
- 设置工具钩子原地更新，不再重复登记工具，也不再顶掉内置工具的沙箱绑定。

## [1.0.0] - 2026-12-27

需要含 `标准库.任务存储` 和 `大模型.流错误` 的 Qi 编译器（2026.12.24-3 之后的版本）。

### Added

- **领域门面**：`Harness.核心` / `Harness.可观测` / `Harness.MCP` / `Harness.编排`，源码与示例按主题分层，模块名不变。
- **工具检索**：核心工具常驻，其余按需激活，减少随请求发送的工具定义；MCP 工具可延迟装备。
- **声明式策略与钩子**：TOML 规则（拒绝 > 审批 > 允许）和代理级前置/后置钩子。
- **规划模式**：先规划、审批后执行；普通代理可绑定并自动注入进度。
- **文件检查点**：文件工具变更前自动快照，可回滚到任一检查点，二进制文件按字节恢复，外部修改会被识别为冲突。
- **沙箱命令工具**：macOS Seatbelt / Linux bubblewrap，默认只读、断网、凭据目录不可读、60 秒超时。

### Fixed

- 事件总线并发订阅与发布时的段错误。

### Changed

- **工具权限**：未标注风险的工具不再当作只读；显式标注为写入的工具需要审批回调。见 [MIGRATING.md](docs/MIGRATING.md)。
- **联网搜索不再把凭记忆的回答当成搜索结果**：`内置联网搜索` 只有在响应里有搜索记录或来源网址时才返回 `ok:true`，否则返回 `ok:false` 和原因，不附那段文字。通义百炼改走 `/responses`，Gemini 改走原生接口，两者才会返回搜索依据。没配模型时直接报错，去掉了 `gpt-4o-mini` 兜底。
- **流式失败返回原因**：`流式问` / `流式运行` 连不上时返回 `[harness] 模型请求失败: 原因`，以前是空串。原先用「回复为空」判断失败的代码，改用 `错误类别(回复) != 0`。密钥错误这类不会自己好的问题不再重试。
- **追踪编号按任务保存**：每行日志带本次运行的编号（`trace`，另有 `run`），以前没调 `新追踪()` 时全是 `-`，调了则同时进行的对话会互相串号。`当前运行上下文` 和工具上下文同样按任务隔离。

### Added

- `联网搜索(搜索配置, 查询)`，以及环境变量 `QI_SEARCH_PROVIDER`（openai / gemini / tavily / searxng）、`QI_SEARCH_ENDPOINT`、`QI_SEARCH_KEY`、`QI_SEARCH_MODEL`：对话模型不带搜索时另配一家。换了服务商或端点时，不会把对话模型的密钥发过去。
- `流式运行带事件` 新增 `error` 和 `usage`（整次运行各轮相加）两种事件；每轮请求都写一条 `usage` 日志。
- `配置流事件带工具输出(代理值, 1)`：`tool_end` 附工具完整返回（字段 `output`）。默认关，因为事件通常直接推给浏览器。
- `取流式错误(代理值)`：回答中途断开时返回原因；`流式运行` 仍返回已收到的部分。
- `当前运行ID()`。

### Added

- **多协议模型配置与双断点提示缓存**：`模型.qi` 新增 `Anthropic模型` / `Gemini模型` / `配置提供商` / `配置提示缓存` / `配置动态系统提示` / `设置会话动态系统提示` / `设置会话取消令牌` / `关闭推理`；配合 `qi-runtime` 与 `标准库.大模型` Anthropic 双断点 `cache_control`（静态 `system` 块缓存 + `system_dynamic` 动态块不缓存 + 历史末尾断点）与自动缓存用量提取；`配置时间感知` 改为写入独立的 `动态系统提示` 字段，保护静态前缀缓存。
- **结构化取消令牌与工具崩溃隔离**：`运行配置.qi` 接入 `标准库.取消`（`运行取消是否支持()` 现返回 `1`），新增 `配置运行取消令牌` / `创建运行取消令牌` / `创建超时运行取消令牌` / `创建子运行取消令牌` / `触发运行取消` / `运行是否已取消` / `运行取消原因` / `释放运行取消令牌`；`代理.qi` 新增 `设置取消令牌` 并在 LLM 调用前、工具轮间隙及流式循环中响应取消；`工具.qi` `派发` 用 `尝试/捕获` 隔离前钩子、处理器与后钩子中的越界/抛出异常，统一转为 `tool_panic` 结构化错误回喂模型而不崩溃宿主代理。
- **Loop 工程护栏与微压缩**：修复 `默认代理状态` 接入 `默认运行配置()`；`上下文.qi` 新增缓存友好微压缩 `折叠旧工具输出` 并接入自动压缩第一阶段；`代理.qi` 新增 `配置工具输出上限` / `配置工具溢出目录`（超限落盘 + 头尾预览）、`配置卡死检测`（连续重复工具调用中止）、`配置超步数收尾`（关工具强制总结）与一键预设 `启用生产护栏`。
- **三态权限门与分级自治（`权限.qi`）**：`设置自治等级`（L1 只读 / L2 人工审批 / L3 全自动）、`标注工具风险`（0 只读 / 1 需审批 / 2 禁止）、`设置审批回调` 与 `审批审计JSON`。
- **工具化并发子代理（`子代理.qi`）**：`注册子代理工具` / `注册子代理工具带装备`，以标准并发本地工具向主代理暴露隔离会话子代理，同轮多子代理调用自动并发扇出。
- **流式主干对齐 + 取消 + 运行中引导**：`流式问` / `流式运行` 支持 `块回调` 返回 `0` 主动中止并保留部分文本；`流式运行` 接入上下文压缩、权限审批、输出溢出、并发工具批派发、卡死检测、生命周期事件与持久会话；新增 `注入引导`（Steer）支持工具轮间隙注入纠偏指令。
- **多模型故障转移路由（`路由.qi`）与确定性验收门（`验收.qi`）**：`创建模型池` / `添加候选模型` / `路由对话` / `模型池最近命中`；`设置验收器` + 内置 Sensor（`验收非空` / `验收合法JSON` / `验收文件存在` / `验收含关键字` / `验收命令成功`）。
- 新增离线端到端测试套件 `tests/harness_v06/run.py`（22 项断言）并接入 `run-offline-tests.sh`。

### Changed

- 可选依赖 `Graph` 抬到 `0.2.1`：`examples/仓库问答.qi` 用它新加的按标签排行
  （`排行JSON(图, 表, 取前几, 标签)`）。只影响用 `图记忆` / 那个示例的人。

### Added

- **意图识别**（新模块 `意图.qi`，书 14.5）：`创建分类器` / `加类别` / `加子类别` /
  `加示例` / `加边界示例` / `加背景` / `设兜底` / `分类提示` / `识别意图` / `多级识别`，
  外加两个现成的 —— `展示型分类器`（关系图/表格/图表/地图）与 `问题种类分类器`
  （数据相关 / 系统相关{文档|模式} / 反馈与抱怨）。按书里列的六条要求组装提示词
  （任务说明、类别定义、例子、**边界例子**、兜底、理由字段）。
- **文本转查询**（新模块 `文本转查询.qi`，书 14.7）：`创建查询提示` / `用模式` /
  `用意图` / `加查询示例` / `加图注记` / `记上次失败` / `组装提示`（八段结构）/
  `生成查询`，以及推理顺序那一组 `推理在前` / `答案在前` / `按顺序排字段` /
  `是推理在前` / `查询字段`。核心是**字段顺序即思考顺序**：生成任务排
  关系 → 推理 → 查询，分类任务反过来排 类别 → 理由（书里明说分类是例外）。
  模式当字符串传入，本模块不依赖 qi-graph。
- `examples/仓库问答.qi`：拿 cpa 的 gemini + t2m 的 embeddinggemma 跑通整条链
  （LLM 抽事实建图 → 实体归并 → 中心性 → 意图分岔 → 生成查询 → 真答案 / 语义兜底）。
- 图记忆召回**按相关度挑**：`图回忆按相关度(库, 关键词, 跳数, 条数上限)`。注入提示词的
  条数是死的，而两跳邻域动辄几十条边，邻域 BFS 一撞上限就停 —— 留下的是先走到的，
  不是最相关的。判据用 qi-graph 的个性化 PageRank（以查询词为种子，边的分数取两端之和）。
  只在候选超过坑位时才跑排序，放得下时输出与 `图回忆` 逐字节相同。代理的自动召回钩子
  （`图关系召回`）已改走这一版。
- **长时程（分段执行 + 断点续跑）**，新模块 `长时程.qi`，从 `Harness` 主入口 re-export。
  `开长任务` / `续长任务` / `设分段` / `加里程碑` / `加里程碑带检查` / `用文件沙箱` /
  `挂预算` / `跑一段` / `一直跑` / `任务进度`。每段开一个**全新**会话，从持久状态
  （目标、里程碑完成情况、上段有界笔记、背景知识）重建上下文，段数再多提示也不变长；
  状态落 SQLite，进程没了下次接着跑。里程碑可挂确定性检查式（`文件存在:` / `文件含:` /
  `图有:`），模型说完成、检查不过就驳回并写进笔记；报完成但里程碑没全达成不许收场。
  预算跨进程接得回来：累计已用令牌落库，`挂预算` 时经新加的 `预算.补记令牌` 补进新账本。
- **知识图当长任务的跨段知识源**：`图记忆.用图记忆(任务, 库路径, 给工具)` 之后每段自动把
  相关事实拼进段提示（读），模型用新工具 `记事实` / `查关系` / `怎么连的` 自己往图里写
  （`装备图记忆工具(代理[, 锚点])`）。锚点让模型记的事实挂在任务节点下，下一段召回
  得回来。依赖方向是 图记忆 → 长时程（`设置图接线`），长时程本身不 import qi-graph。
  `挂图记忆库(代理, 已开句柄)` 给一个进程里很多代理共用同一图库用。
- `图回忆` 省略跳数的便利版默认 **2 跳**（原来 1 跳，等于查找表）；
  `设置图记忆默认跳数` / `图记忆默认跳数`。图的写路径加锁：工具是并发派发的，
  `关联` 里「找已有边 → 加边」不串起来会长出重复边。
- 上下文自动压缩：`运行配置` 默认 `上下文压缩策略 = 1`（滑窗）、阈值 96000，
  `配置摘要压缩` 可切摘要压缩；`滑窗裁剪` 会跳过开头的孤儿 tool 消息。

### Changed

- `最低Qi版本` 抬到 `2026.09.12-2`：`文件工具` 跟着 `列出目录` 的新形状（返回字符串
  列表句柄），`MCP装备` 用 `JSON.取显示值`；再往前的编译器编不过。
- CI / release 钉的 qi / qi-runtime / qi-gui / qi-web 源码 SHA 全部抬到 2026.09.12 发布的那一组。

- **图记忆（第三路记忆：关系型召回）**，新模块 `图记忆.qi`，建在 qi-graph（包名
  `Graph`）的属性图上。词法（`记忆.qi` SQLite + LIKE）和语义（`向量记忆.qi` 余弦）
  都答不了「谁用过这个工具」「这个模块依赖什么」「A 和 B 之间怎么连上的」——
  答案不在任何一条记忆的字面里，而在条目之间的边上。
  存储层：`打开图记忆` / `记实体`（幂等）/ `关联`（两端实体自动建，同一对端点 +
  同一关系幂等）/ `关联带属性` / `图回忆`（逗号分隔关键词，按元数重载出 1 跳与
  N 跳两版，多关键词邻域合并去重、`条数上限` 封顶）/ `怎么连的`（最短路径渲染成
  一行）/ `按关系回忆` / `图记忆条数` / `图记忆统计` / `图记忆可用` / `关闭图记忆`。
  代理层：`启用图记忆(代理值, 路径)` / `代理图记忆库` / `记关联`；`带记忆运行`
  变成**两路合并召回** —— 词法块和关系块拼进同一个 `## 相关记忆与过往经验` 标题块
  （关系那一路发 `graph_recall` 事件，词法仍是 `memory_recall`），两路都可选、
  都没命中时一个字都不注入，与 `运行` 完全等价。
  输出格式与 `记忆.回忆` 对齐（每行 `-【标签】正文`，这里标签是关系名），
  所以三路召回的块可以直接拼在一起丢进提示词。
  qi-graph 的键靠 `:` 分段，而 agent 世界的名字常带冒号（`mcp:fetch`、`用户:1`）：
  内部走安全名（能当键段的原样，不能的整串转十六进制），原名存进节点/边属性，
  查找过安全名、展示回原名，调用方全程只见原名。
- `Harness.代理::设置关系召回器` / `设置代理图记忆库`（+ 代理状态新字段
  `图记忆库`，会话 JSON 键 `graph_memory`）。**依赖方向是 图记忆 → 代理，不是
  反过来**：只要 `代理.qi` 引一下 `图记忆` 的符号，每个用 Harness 的程序（哪怕
  只调 `创建代理`）都得能解析到 qi-graph + qi-kv 才编得过（实测报
  `注册中心依赖 KV 尚未安装`）。所以 `代理.qi` 只留一个不透明句柄槽 + 一个召回
  钩子，接线在 `图记忆.qi` 里做。同理 **`图记忆` 不从 `Harness.qi` re-export**，
  跟 `观测台`（依赖 qi-web）一样要显式 `导入 Harness.图记忆::{...}` ——
  不用这个模块的人完全不受影响。
- `tests/graph_memory/`（存储层 + 代理层两支，后者在 stdout 的 `llm_call` 事件上
  核对 `带记忆运行` 到底注入了什么），已接进 `run-offline-tests.sh`；
  qi-graph / qi-kv 解析不到时套件自己跳过而不是把质量门卡红。
  示例 `examples/图记忆_关系召回.qi`。

- **技能库渐进式披露**：`装备技能库(代理值, 目录)`。系统提示只放 name + description 清单
  （保留原系统提示，多次调用叠加多个根目录、重名后者覆盖并在 stderr 警告），给代理注册
  两个本地工具 `load_skill {"name"}`（返回正文 + 技能目录内 `scripts/` `references/`
  `assets/` 等资源文件清单 + allowed-tools 建议；同一技能第二次只回「已加载过」）与
  `read_skill_file {"name","path"}`（只读技能目录内相对路径，拒绝绝对路径 / `~` / `..`，
  超 256KB 截断并注明）。每个代理一个槽位（上限 8），与 `文件工具` 同一套 before-hook
  注入办法。附 `技能库清单` / `技能库已加载` / `应用技能工具白名单`（按技能 allowed-tools
  收窄 `设置工具白名单`，宿主显式调）。老的 `装备技能` / `装备技能目录` / `注入技能清单`
  原样保留。
- `技能.允许工具` 字段 + `技能允许的工具(技能值)`：解析 frontmatter `allowed-tools`
  （空格 / 逗号分隔，规整成逗号分隔）。
- **MCP 资源 / 提示进代理**（新模块 `MCP装备.qi`，已从 `Harness.qi` 再导出）：
  `装备MCP资源` 注册 `mcp_list_resources` / `mcp_read_resource {uri}`；`装备MCP提示` 把
  prompts/list 的每个 prompt 注册成 `prompt_<name>`（ASCII 安全化，参数 = 声明的
  arguments，只透传声明过的参数），调用时 prompts/get 的 messages 拼成文本；
  `装备MCP全部` = 三件一起。多台 server 工具名撞了加 `_2` / `_3` 后缀。
- **MCP服务 Streamable HTTP 传输**：`运行MCP服务_HTTP(服务, 主机, 端口)`。`POST /mcp`
  收 JSON-RPC 回 `application/json`；`initialize` 签发 `Mcp-Session-Id` 之后逐请求校验
  （缺头 400、未知/已结束 404）；通知 202；`DELETE /mcp` 结束会话；`GET /mcp` 405；
  `OPTIONS` 204。用 `标准库.网络` 裸 TCP 实现（每连接一个 goroutine，keep-alive），
  不依赖 qi-web，也没走 Rust 的 `qi_mcp_serve_http`（那条把所有响应包成 SSE、不校验会话、
  DELETE 回 405）。
- `tests/skills/`、`tests/mcp_equip/`（含 `fake_mcp_server.py` 假 stdio server）、
  `tests/mcp_transport/` 三组离线断言，`examples/MCP服务HTTP_往返测.qi` 往返示例，
  `examples/技能/技能库/` 技能库 fixture；都已接进 `run-offline-tests.sh`。

- `常驻工.qi`：让 agent 主动开口。定时/cron 巡检 + 去重节流出口 + 事件桥。
  三层各管各的：常驻工管什么时候醒、出口管说不说/说给谁、接收者管怎么送出去
  （qi-web 广播 / Redis / webhook 由调用方写）。重心在出口那层的**指纹去重 +
  静默期** —— 每天照发一条的推送最后没人看，只在有东西可说时说才有人读。
  排期写错**拒绝启动**而不是退化成每分钟一次（那是半夜刷屏）。
- `排期.qi`：cron 表达式解析/匹配/算下次触发，纯计算。五段标准 cron + 三字母
  月份周几缩写 + `@每天`/`@daily` 一类别名。两处按标准而非直觉实现，都写在注释里：
  匹配走**本地墙钟**（qi 的时间字段取值器是 UTC，而 `0 9 * * *` 指的是本地九点）；
  日和周同时限定时按 POSIX 取**「或」**（`0 0 13 * 5` = 每月 13 号外加每个周五）。
- `tests/scheduler/`：排期 55 条 + 常驻工 47 条断言，已接进 `run-offline-tests.sh`。

- `跨度.qi`：从生命周期事件流还原带父子关系的调用树。事件流本来就配对且正确嵌套，
  用一个栈即可还原，代理主循环无需改动。每次运行一个独立跨度仓（父指针是 run 内
  局部下标），淘汰老运行时无需重映射。有界：默认保留 20 次运行、单次运行 2048 个
  跨度，丢弃有计数。
- `观测台.qi`：内建实时看板（qi-web LiveView）。运行列表 + 瀑布图 + `/metrics`，
  `开观测台(端口)` 一行起，后台运行不阻塞 agent。
- `观测指标.qi`：Harness 内建 Prometheus 指标，复用 qi-web 的注册表。LLM/运行时延
  用慢桶，工具耗时用快桶；标签只用 agent/tool/status，不含高基数的 run id。
- `追踪.导出树到OTLP`：整棵跨度树一次 POST，默认异步发送。
- `设置OTLP超时` / `设置OTLP同步` / `设置服务名` / `当前OTLP端点`。
- `tests/observability/`：跨度树单测、并发采集测（五路 goroutine）、真 collector 收
  字节的 OTLP 测、真跑 agent 的端到端测、抓 HTML 与 `/metrics` 的看板测。

### Fixed

- **`解析技能` 的 frontmatter 是全文子串查找**：`name:` 会撞到 description 里出现的
  「name:」字样，也不限定在首个 `---` 块内（正文里再出现 `---` + `name:` 也会被吃）。
  改成只认首个 `---` … `---` 块、按行 `^键:` 精确匹配（`username:` 不算 `name:`），
  值去成对引号，支持 `description: >` / `|` 折叠多行，CRLF 也认；没有 frontmatter 的
  文件名称为空、全文作正文。用例见 `tests/skills/技能_测.qi`。

- **给公开结构体加字段不再被门禁判成破坏性变更**。`api-diff.py` 逐行比对声明文本，
  结构体多一个字段 = 老声明消失 + 新声明出现 = 「有删除」= breaking，于是
  `模型配置` 加 `额外参数`（2026-08-20，为 `开启联网搜索` 铺路）之后 CI 一直红。
  现在差分器认得「同名结构体、老字段一个没动、只多了字段」这一种形状，归为兼容。
  依据是本仓的公开结构体只由自己的 builder 构造（`大模型()` / `默认配置()` +
  `配置端点()` 链式改），全仓与所有示例里没有一处用户侧 `新建 模型配置 { … }`，
  多个字段调用方一行都不用改。**删字段 / 改名 / 改类型 / 换结构体名仍然算破坏**，
  加字段的同时删掉别的东西也照样拦 —— 三条新测试钉住这四种形状。
- **`事件.清空生命周期订阅者` 泄漏订阅者列表**：只 `设置` 新列表不 `删除` 旧的，
  旧列表连同里面的闭包一直挂着（`QI_RC_REPORT` 里活跃闭包不归零）。
- **`检索.按来源删块` 返回的不是行数是指针值**：`数据库.执行参数` 返回 JSON 字符串
  `{"成功":1,"影响行数":N}`，之前直接当整数返回 —— 调用方拿到的「删掉的行数」永远是
  个大得离谱的非零数。qi 编译器把注册表 ptr 返回映射为字符串后（2026-08-12）由类型
  检查抓出。现解析 `影响行数`。
- **OTLP 导出丢失整棵树的父子关系**：`导出OTLP跨度` 从未写过 `parentSpanId`
  （父跨度只在 `开始跨度` 那行 JSON 里出现过，结束时无处可取），推送到 Jaeger 是
  一堆孤儿 span。span 登记表现在记录父跨度。
- **`llm_end` 载荷恒为空**：所有下游拿到的 token 与成本都是 0，链路图能显示「哪一步
  慢」却无法显示「哪一步贵」。现改为带上 provider 返回的真实用量。
- **`tool_start` 载荷不含工具名**：链路图只能显示 `step-0-tool-0` 这类步骤编号，
  而「哪个工具慢/爱失败」正是最常问的问题。`tool_end` 一直带 `tool` 字段，`tool_start`
  没有。
- **span 登记表只增不减且按 ID 线性扫描**：长时间运行的 agent 会持续增长（O(n²)）。
  现改为结束即回收，表内只保留仍打开的跨度。
- OTLP 导出由逐条同步 POST 改为异步，不再把 collector 的 RTT 串进 agent 关键路径。

### Changed

- `Harness.qi` 新增 re-export `跨度`。`观测台` / `观测指标` 依赖 qi-web，**故意不**
  re-export，避免不需要看板的程序被迫解析 Web 包。
- CI 与 release 工作流的 `QI_SOURCE_REF` / `QI_RUNTIME_SOURCE_REF` 上调至
  2026.08.12-1（`d527402` / `cba00fb`）：钉住的 2026.07.24-1 编译器不认 qi-web 的
  模块限定类型标注（`变量 x: 查.参数集`），而 qi-web 的指标模块（观测台依赖）比该
  语法更晚出现 —— 不存在两全的旧组合。观测台测试新增工具链预检，旧工具链下明说
  原因并跳过（其余可观测性套件照跑）。
- CI 与 release 工作流的 `QI_WEB_REF` 上调至 `cf0593e`：原先钉的 `120576d` 早于
  qi-web 指标模块，`观测指标.qi` 在 CI 上会报「导入的符号不存在」。

## [0.2.0] - 2026-07-24

### Added

- A published Qi `2026.07.24-1` baseline for the stream-v2 timed-poll, tool-control, and Web transport body-limit ABIs.
- Pinned-source Qi installation for CI and release preflight, with policy tests prohibiting fabricated Qi versions, tags, and release-download references.
- Compatibility preflight that compiles and links probes for every required standard-library ABI family; no version-only compatibility claim is made before a real Qi release contains them.
- A checked public API manifest covering the `Harness` entry point and every direct-import `Harness.<module>` surface.
- CI drift detection for public function signatures and public type shapes.
- Deterministic first-release API bootstrapping from historical tag `2026.05.30-1`, pinned by exact commit and generated-manifest SHA-256; subsequent releases continue from prior signed `v*` tags.
- Recursive syntax checking for examples, with explicit reporting of examples skipped because an optional package is unavailable.
- Lifecycle events and adapters, run context, persistent session storage and import/export, CLI support, and service session persistence.
- `配置服务会话租约` for explicitly tuning the persistent service session lease duration.
- Isolated resource handles for retry state, reports, file sandboxes, retrieval configuration, and lifecycle event buses.
- Model request timeout configuration and reliability tests for timeout and budget enforcement.

### Changed

- The package and CLI version are now `0.2.0` for the first governed `0.2.x` release line.
- The offline quality gate is the canonical local and CI validation command.
- Release policy rejects breaking public API drift; additive drift is accepted only for a minor or major version increment.
- New agents own an isolated retry resource by default; sharing retry state is now explicit.
- Stateful subsystems increasingly prefer explicit handles while retaining selected default-handle convenience APIs during the `0.x` transition.

### Migration

- See [MIGRATING.md](docs/MIGRATING.md) before updating from `0.1.x` or when intentionally changing `public-api.txt`.

## [0.1.0]

### Added

- Initial qi-harness package with model configuration, conversations, tools, agent loops, tracing, retries, skills, and MCP client support.
