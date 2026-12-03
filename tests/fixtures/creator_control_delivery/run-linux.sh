#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Run from a committed source checkout with .NET 10, Python 3, Xvnc, xdpyinfo, and the system Vulkan loader.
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
fixture_bin="$scratch/source/$fixture/bin/Release/net10.0/linux-x64"
# The software-only Home fixture checks that its platform loader is present.
# Satisfy the Windows-named loader check on Linux without using the GPU.
vulkan_loader=$(ldconfig -p | awk '/libvulkan\.so\.1 .*x86-64/ && !path { path=$NF } END { print path }')
if [[ -z "$vulkan_loader" || ! -r "$vulkan_loader" ]]; then
    printf '%s\n' 'The Home control fixture requires the Linux x64 Vulkan loader.' >&2
    exit 1
fi
ln -s "$vulkan_loader" "$fixture_bin/vulkan-1.dll"
cp "$scratch/source/$fixture/fake-provider.py" "$scratch/run/fake-provider"
chmod 700 "$scratch/run/fake-provider"
# An explicit high display also works where the local X11 socket directory
# is mounted by WSLg and Xvnc's automatic selection cannot bind.
for _ in {1..20}; do
    display_number=$((200 + RANDOM % 500))
    if [[ ! -e "/tmp/.X${display_number}-lock" && ! -S "/tmp/.X11-unix/X$display_number" ]]; then
        break
    fi
    display_number=
done
[[ -n "$display_number" ]]
Xvnc ":$display_number" -geometry 1360x1040 -depth 24 -rfbport -1 \
    -rfbunixpath "$scratch/vnc.sock" -localhost -SecurityTypes None -nolisten tcp -ac \
    >"$scratch/display.log" 2>&1 &
display_pid=$!
trap 'kill "$display_pid" 2>/dev/null || true; wait "$display_pid" 2>/dev/null || true' EXIT
display_ready=false
for _ in {1..50}; do
    kill -0 "$display_pid" 2>/dev/null || break
    if DISPLAY=":$display_number" xdpyinfo >/dev/null 2>&1; then
        display_ready=true
        break
    fi
    sleep .1
done
if [[ "$display_ready" == false ]]; then
    cat "$scratch/display.log" >&2
    exit 1
fi
env -u WAYLAND_DISPLAY DISPLAY=":$display_number" POIMA_FAKE_ROOT="$scratch/run" \
    POIMA_FAKE_LOG="$scratch/run/provider.jsonl" "$dotnet_command" \
    "$fixture_bin/Poima.CreatorControls.Contract.dll" \
    2>&1 | tee "$scratch/run/ui.log"
