#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Run from a committed source checkout with .NET 10, Python 3, and Xvnc.
set -euo pipefail
if (( $# > 1 )); then
    printf 'Usage: %s [dotnet-executable]\n' "$0" >&2
    exit 2
fi
dotnet_command=${1:-dotnet}
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
scratch=$(mktemp -d "${TMPDIR:-/tmp}/poima-creator-controls.XXXXXXXX")
printf 'Creator control receipts in %s\n' "$scratch"
fixture=tests/fixtures/creator_control_delivery
mkdir "$scratch/source" "$scratch/run"
git -C "$repo" archive HEAD -- "$fixture" desktop/Poima.Editor desktop/Poima.AgentHost \
    desktop/Branding desktop/Poima.Launcher/Poima.png third_party/inter | tar -x -C "$scratch/source"
git -C "$repo" rev-parse HEAD > "$scratch/source-commit.txt"
project="$scratch/source/$fixture/Poima.CreatorControls.Contract.csproj"
"$dotnet_command" build "$project" --configuration Release \
    -p:RuntimeIdentifier=linux-x64 -p:SelfContained=false -p:NuGetAudit=false > "$scratch/build.log" 2>&1 || {
    cat "$scratch/build.log" >&2
    exit 1
}
cp "$scratch/source/$fixture/fake-provider.py" "$scratch/run/fake-provider"
chmod 700 "$scratch/run/fake-provider"
Xvnc -displayfd 7 -geometry 1360x1040 -depth 24 -rfbport -1 \
    -rfbunixpath "$scratch/vnc.sock" -localhost -SecurityTypes None -nolisten tcp -ac \
    7>"$scratch/display" >"$scratch/display.log" 2>&1 &
display_pid=$!
trap 'kill "$display_pid" 2>/dev/null || true; wait "$display_pid" 2>/dev/null || true' EXIT
for _ in {1..50}; do
    [[ ! -s "$scratch/display" ]] || break
    kill -0 "$display_pid" 2>/dev/null || break
    sleep .1
done
if [[ ! -s "$scratch/display" ]]; then
    cat "$scratch/display.log" >&2
    exit 1
fi
display_number=$(<"$scratch/display")
env -u WAYLAND_DISPLAY DISPLAY=":$display_number" POIMA_FAKE_ROOT="$scratch/run" \
    POIMA_FAKE_LOG="$scratch/run/provider.jsonl" "$dotnet_command" \
    "$scratch/source/$fixture/bin/Release/net10.0/linux-x64/Poima.CreatorControls.Contract.dll" \
    2>&1 | tee "$scratch/run/ui.log"
