#!/usr/bin/env bash
# qi-harness 全量测试入口（全部委托给原生 qi test，零 Python 假模型编排）
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE/.."

QI="${QI_BIN:-$(command -v qi 2>/dev/null || echo "../target/release/qi")}"
[ -x "$QI" ] || { echo "找不到 qi：$QI" >&2; exit 1; }

exec "$QI" test tests
