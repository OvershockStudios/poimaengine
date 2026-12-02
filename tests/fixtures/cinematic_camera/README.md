# Tidebreak camera-path verification

The fixture drives a dedicated camera in a copy of the Tidebreak coast scene.
The existing actor, environment, water, and camera lens stay in the scene.
Use the revision with the unparented **Morning rock wash** camera at
`(-4, 0.85, -10.6)` and entity ID `00000000000000000000000000004273`.
The private showreel project supplies this scene. No scene assets are included
in the fixture.

Copy the project's manifest, authored world, settings and cooked asset
directory into a new scratch project. Keep the original showreel project
and its footage available. Build the fixture using a matched SDK and
CoreCLR bridge. The project accepts `-p:PoimaGameplayAssembly=<SDK DLL>` to
use the exact SDK that accompanies an existing compiled bridge.

```sh
dotnet build tests/fixtures/cinematic_camera/Poima.CinematicCameraFixture.csproj -c Release
python3 tests/cinematic_camera_path.py --binary "$POIMA_CLI" \
  --project "$SCRATCH_PROJECT/project.poimaproject" \
  --hostfxr "$HOSTFXR" --bridge "$BRIDGE" --assembly "$FIXTURE_DLL" \
  --output "$NEW_EVIDENCE"
```

Use native Windows Python with Windows paths, or use `--windows-interop` from
WSL. The output directory must be new. The verifier retains the RPC wire trace
and reports all sampled world matrices, forward vectors at the interior key
and exact reads after out-of-order seeks. The component profile chooses one
stop at the middle composition. This is a CPU pose and gameplay ownership
check. Rendered review uses the ordinary camera capture service separately.
[Qualification record](../../../docs/evidence/m2-cinematic-camera.json)
