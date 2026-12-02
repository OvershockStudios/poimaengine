# Compiled oriented pickup

The test scene uses a skinned pad, an authored handle face, a dynamic
release body and a receiving attachment. The gameplay callback accepts
the named `drop`, `curl` and `pickup` actions. Pressing pickup from the
back side leaves the item released. Curling toward the intended face and
pressing pickup again attaches the item to the receiving hand and retires
the release body.

Build the fixture with the SDK used by your Poima runtime. The reload
variant keeps the typed state schema and changes the callback's observable
revision witness.

```sh
dotnet build tests/fixtures/item_pickup_orientation_gameplay -c Release -o build/pickup-warm
dotnet build tests/fixtures/item_pickup_orientation_gameplay -c Release \
  -p:PickupReload=true -o build/pickup-reload
python3 tests/item_pickup_orientation_gameplay.py --binary build/linux-game/poima \
  --output build/pickup-clr-check --hostfxr "$POIMA_HOSTFXR" --bridge "$POIMA_BRIDGE" \
  --assembly build/pickup-warm/Poima.ItemPickupOrientationGame.dll \
  --reload-assembly build/pickup-reload/Poima.ItemPickupOrientationGame.dll
```

Publish with the ordinary Native AOT publisher and matched host toolchain.

```sh
python3 scripts/publish_native_gameplay.py \
  --project tests/fixtures/item_pickup_orientation_gameplay/Poima.ItemPickupOrientationGame.csproj \
  --type Poima.Tests.PickupOrientationGame --output build/pickup-native
python3 tests/item_pickup_orientation_gameplay.py --binary build/linux-game/poima \
  --output build/pickup-native-check --descriptor build/pickup-native/native-gameplay.json
```

Each run saves the committed orientation refusal, restores it in a separate
process and compares complete continuation archives. The fixture drives
semantic actions in headless simulation. Physical input, camera
presentation and a standalone renderer package require separate checks.
