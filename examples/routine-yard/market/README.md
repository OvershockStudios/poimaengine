# Night Market routine

The vendor has a home marker and a stall marker. The market shift opens
at 23:58 and closes at 00:02. Home fills the rest of the day. The vendor
follows native navigation corners to the stall, raises its physical
shutter on arrival and lowers it when the shift ends. The fixture clock
advances one game second per fixed tick.

[Agent recipe and scheduling contracts](../../../packages/ai/DAILY_DESTINATIONS.md)

## Run the native verification

Use a runtime with simulation, navigation and CoreCLR gameplay. Build
the market module and pass the runtime, OS-matched hostfxr library and
managed bridge. The runner authors and bakes the small square in a new
output directory.

```sh
dotnet build examples/routine-yard/market/Poima.MarketRoutineGame.csproj -c Release
python3 examples/routine-yard/market/run.py \
  --binary "$POIMA" --hostfxr "$HOSTFXR" --bridge "$BRIDGE" \
  --assembly examples/routine-yard/market/bin/Release/net10.0/Poima.MarketRoutineGame.dll \
  --output "$RUN_DIRECTORY"
```

Use `--windows-interop` from WSL with Windows artifacts. The verifier saves
with the stall open before midnight, checks that the same activity and
marker remain active across midnight, and observes the closing transition
and homeward trip. It repeats these observations in a fresh owner.

[Native replay evidence](../../../docs/evidence/m2-night-market-routine.md)
