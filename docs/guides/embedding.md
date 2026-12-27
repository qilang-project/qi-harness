# 将 qi-harness 嵌入外部程序

将基于 `qi-harness` 的 Agent 封装为被外部进程调用（通过 stdout 交付结构化结果）的可执行体时，建议优先处理以下四点实践细节（总结自 `eval-go/agentbench` 适配器实测）。

## 1. 关闭 legacy trace 直写，避免污染协议流

`运行` 等接口默认可能将追踪 JSON 输出到标准输出。若宿主按行解析 stdout（例如 JSON-RPC 或评测框架），这些日志行会破坏协议帧。建议做双保险：

```qi
导入 Harness.追踪::{禁用};
禁用();   // 关闭 legacy 直写
```

在最外层 wrapper 中，也可以将整个子进程的 stdout 重定向到 stderr，仅将最终结果写入文件再由 wrapper 输出。

## 2. 记录工具调用序列优先在 Handler 入口采集

`工具` 结构体的 `处理` 字段是普通 `函数(字符串): 字符串`（也支持闭包捕获上下文）。在 handler 入口追加一行日志到指定文件，即可获得包含并行 `tool_calls` 真实执行次序的准确记录，比订阅全局事件总线后再解析 JSONL 更直接且无跨请求串屏风险。

## 3. 批量评测先编译再执行

`qi run` 每次都会触发编译（约 2–3 秒）；批量跑几十次任务时应先用 `qi compile` 编译出独立二进制（staging 后原子 `mv`），后续直接执行该二进制。注意清理 `qi compile` 在源码旁生成的 `.o` 中间产物（`.gitignore` 已忽略 `*.o`）。

## 4. 本地路径依赖直接在 `qi.toml` 声明

外部适配器的 `qi.toml` 可以直接通过相对或绝对路径引用本地 `qi-harness`：

```toml
[依赖]
Harness = "../qi-harness"
```

别名必须与 `qi-harness/qi.toml` 中的 `[包] 名称`（`Harness`）一致，无需额外建符号链接。
