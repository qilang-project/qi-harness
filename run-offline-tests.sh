#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$ROOT"

cleanup_generated_artifacts() {
    rm -f tests/service_persistence/service_fixture.o \
        tests/m1_reliability/timeout_test.o \
        tests/m1_reliability/budget_atomic_test.o \
        tests/m1_reliability/budget_test.o
}

trap cleanup_generated_artifacts EXIT HUP INT TERM
cleanup_generated_artifacts

run() {
    printf '\n==> %s\n' "$*"
    "$@"
}

run_suite() {
    name=$1
    shift
    printf '\n==> suite: %s\n' "$name"
    started=$(date +%s)
    status=0
    "$@" || status=$?
    elapsed=$(($(date +%s) - started))
    if [ "$status" -ne 0 ]; then
        printf '==> failed: %s (exit %s, %ss)\n' "$name" "$status" "$elapsed" >&2
        return "$status"
    fi
    printf '==> passed: %s (%ss)\n' "$name" "$elapsed"
}

run_clean_path_suite() {
    name=$1
    paths=$2
    shift 2
    for path in $paths; do
        rm -rf "$path"
    done
    status=0
    run_suite "$name" "$@" || status=$?
    for path in $paths; do
        rm -rf "$path"
    done
    return "$status"
}

run_discovered_test() {
    name=$1
    shift
    for test_path in "$@"; do
        if [ ! -f "$test_path" ]; then
            continue
        fi
        case "$test_path" in
            *.sh) run_suite "$name" "$test_path" ;;
            *.py) run_suite "$name" python3 "$test_path" ;;
            *.qi) run_suite "$name" qi test "$test_path" ;;
            *) continue ;;
        esac
        return
    done
    printf 'error: required suite "%s" has no test runner or test file candidate\n' "$name" >&2
    return 1
}

if [ "${1:-}" = "--self-test-exit-propagation" ]; then
    run_clean_path_suite "intentional failure" \
        "/tmp/qi_harness_offline_gate_exit_test.$$" sh -c 'exit 23'
    exit 0
fi

if [ "${1:-}" = "--self-test-controlled-tools" ]; then
    run_discovered_test "controlled tool" \
        tests/controlled_tool/run.sh tests/controlled-tool/run.sh tests/controlled_tools/run.sh \
        tests/controlled_tool/run.py tests/controlled-tool/run.py tests/controlled_tools/run.py \
        tests/controlled_tool/controlled_tool_test.qi tests/controlled-tool/controlled_tool_test.qi \
        tests/controlled_tools/controlled_tools_test.qi
    exit 0
fi

if [ "${1:-}" = "--self-test-missing-candidate" ]; then
    run_discovered_test "missing candidate" \
        tests/offline_gate/does-not-exist.sh tests/offline_gate/does-not-exist.qi
    exit 0
fi

if ! command -v qi >/dev/null 2>&1; then
    printf 'error: qi is not on PATH\n' >&2
    exit 127
fi

run_suite "Qi compatibility" python3 scripts/check-qi-compat.py

if [ -n "${QI_DIFF_BASE:-}" ] && git cat-file -e "${QI_DIFF_BASE}^{commit}" 2>/dev/null; then
    run git diff --check "$QI_DIFF_BASE" HEAD
else
    run git diff --check
    run git diff --cached --check
fi

run_suite "Release policy" scripts/tests/run.sh
run_suite "offline gate exit propagation" tests/offline_gate/run.sh
run_suite "Public API baseline" ./check-public-api.py
# 同包内同名同元数的函数 = 歧义。本地几乎撞不到（要某个编译单元同时拉进两个模块
# 才暴露），一路绿到 CI 才红，而且红在看着无关的地方 —— 所以要有一条专门盯它的。
run_suite "Function name collisions" python3 scripts/查同名冲突.py
run_suite "All example syntax" ./check-examples.py

run_suite "Harness syntax" qi check Harness.qi
run_suite "MCP service syntax" qi check MCP服务.qi
run_suite "MCP equip syntax" qi check MCP装备.qi
run_suite "Agent service syntax" qi check 代理服务.qi
run_suite "MCP service example syntax" qi check examples/MCP服务示例.qi
run_suite "MCP HTTP round-trip example syntax" qi check examples/MCP服务HTTP_往返测.qi
run_suite "Agent service example syntax" qi check examples/代理服务示例.qi

run_suite "retry resource isolation" qi test examples/重试_熔断测.qi
run_suite "budget example" qi test examples/预算_测试.qi
run_suite "context window example" qi test examples/上下文_滑窗测.qi
run_suite "evaluation example" qi test examples/评估_打分测.qi

run_suite "cron schedule" qi test tests/scheduler/排期_测试.qi
run_suite "resident worker" qi test tests/scheduler/常驻工_测试.qi

run_suite "event bus" qi test tests/events/lifecycle_event_test.qi
run_suite "Agent lifecycle" qi test tests/events/agent_lifecycle_test.qi
run_clean_path_suite "event adapters" /tmp/qi_event_adapter_trace.jsonl \
    qi test tests/events/event_adapters_test.qi
# 可观测性。三层分开跑是有意的，因为它们的失败方式完全不同：
#   跨度树   纯内存，喂合成事件 —— 树的形状对不对
#   OTLP     进程内假 collector 收字节 —— parentSpanId 这类只有对面才看得见的东西
#   端到端   真跑 agent —— 事件载荷（token / 工具名）有没有真填上
run_suite "span tree" qi test tests/observability/跨度树_测试.qi
# 并发采集：五路 goroutine 同时灌事件。摘掉采集锁时实测 5/5 都能抓到串台，
# 装着锁 6/6 全绿 —— 是真回归测试，不是摆设。
run_suite "span concurrency" qi test tests/observability/并发采集_测试.qi
run_suite "OTLP export" qi test tests/observability/OTLP导出_测试.qi
run_suite "observability end-to-end" qi test tests/observability/端到端_测试.qi
# 看板要 qi-web（观测台/观测指标 依赖它，缺 Web 时 qi test 自动跳过）
run_suite "observability dashboard" qi test tests/observability/观测台_测试.qi
run_suite "tool pipeline" qi test tests/tool_pipeline/工具管线_测试.qi
# 技能：frontmatter 解析修正 + 技能库渐进式披露（load_skill / read_skill_file）
run_suite "skills" qi test tests/skills/技能_测试.qi
# MCP 资源/提示进代理：对着 tests/mcp_equip/fake_mcp_server.py（python3 stdio）跑
run_suite "MCP resources/prompts equip" qi test tests/mcp_equip/MCP装备_测试.qi
# 意图识别 / 推理顺序 / 问答管线（缺 Graph 时 qi test 自动跳过 问答管线_测试）
run_suite "intent and reasoning order" qi test tests/intent
# 图记忆（关系型召回；缺 Graph/KV 时 qi test 自动跳过）
run_suite "graph memory" qi test tests/graph_memory
run_suite "graph workflow" qi test tests/graph_workflow/图工作流_测试.qi
# MCP服务 Streamable HTTP：同进程 goroutine 起 server，MCP客户端 + 裸 TCP 核对协议
run_suite "MCP HTTP transport" qi test tests/mcp_transport/MCP服务HTTP_测试.qi
run_suite "tool scheduling" qi test tests/tool_scheduling/scheduling_test.qi
run_suite "run configuration syntax" qi check 运行配置.qi
run_suite "run configuration" qi test tests/run_config/run_config_test.qi
run_suite "run context syntax" qi check 运行上下文.qi
run_suite "tool context syntax" qi check 工具上下文.qi
run_suite "run context" qi test tests/run_context/run_context_test.qi
run_discovered_test "run journal" \
    tests/run_journal/run.sh tests/run_journal/run.py tests/run_journal/run_journal_test.qi
run_discovered_test "reliable stream" \
    tests/reliable_stream/run.sh tests/reliable-stream/run.sh \
    tests/reliable_stream/run.py tests/reliable-stream/run.py \
    tests/reliable_stream/reliable_stream_test.qi tests/reliable-stream/reliable_stream_test.qi
run_discovered_test "controlled tool" \
    tests/controlled_tool/run.sh tests/controlled-tool/run.sh tests/controlled_tools/run.sh \
    tests/controlled_tool/run.py tests/controlled-tool/run.py tests/controlled_tools/run.py \
    tests/controlled_tool/controlled_tool_test.qi tests/controlled-tool/controlled_tool_test.qi \
    tests/controlled_tools/controlled_tools_test.qi
run_clean_path_suite "session persistence" /tmp/qi_harness_session_persistence_test.db \
    qi test tests/session/session_persistence_test.qi
run_suite "session export/import" qi test tests/session/session_export_import_test.qi
run_clean_path_suite "Agent session integration" \
    "/tmp/qi_harness_agent_restore_test.db /tmp/qi_harness_agent_recording_test.db /tmp/qi_harness_failed_turn_persistence_test.db" \
    qi test tests/session_integration
run_clean_path_suite "CLI unit" /tmp/qi_harness_cli_test.db \
    qi test tests/cli/cli_测试.qi
run_suite "CLI native" python3 tests/cli/run.py
run_suite "service persistence" python3 tests/service_persistence/run.py
run_clean_path_suite "filesystem sandbox isolation" \
    "/tmp/qi_harness_sandbox_isolation_a /tmp/qi_harness_sandbox_isolation_b" \
    qi test tests/isolation/filesystem_sandbox_isolation_test.qi
run_suite "tool metadata concurrency" \
    qi test tests/isolation/tool_metadata_concurrency_test.qi
run_suite "report isolation" qi test tests/isolation/report_isolation_test.qi
run_suite "retrieval config isolation" \
    qi test tests/isolation/retrieval_config_isolation_test.qi
run_suite "M1 reliability" qi test tests/m1_reliability
run_suite "Harness v0.6 runtime upgrades" qi test tests/harness_v06/v06_test.qi
run_suite "Package reproducibility and path consumer" scripts/test-package.sh

printf '\nQuality gate passed.\n'
