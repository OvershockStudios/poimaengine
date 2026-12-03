# Repair staged water-flow bindings through project authoring

[Project authoring](../WORLD_SERVICE.md) can now reopen a world whose particle
or audio emitter names a storage port that is still being authored. The
project opener still validates its manifest, entry, referenced asset files,
and other dependency rules. The specific port check stays strict at
`world.dependencies`, runtime start, project inspection, and export.

The new [native fixture](../../tests/project_water_flow_repair.py) reproduced
the original failure on a retained Linux Poima 0.0.565 development executable.
A real transaction persisted a structurally valid particle emitter with no
water bound. Direct `world world.json` reopened revision 3. The next
`world --project` process exited 4 before reading requests. It reported
`internal_failure` and named the unresolved `spill` port in stderr. The
project path resolver had called the same dependency check used for export.

A private Linux candidate exercised the fix over the retained native
baseline. The fixture ran 38 process invocations. Six expected strict
project inspections or builds rejected, and the remaining 32 invocations
exited zero. It checked:

- Fresh manifest-mode reopen for an emitter with no bound water, when
  replacing the water asset leaves an existing particle port unresolved,
  and when only a cooked audio emitter points to the old port.
- Port-specific rejection from dependency inspection, runtime start,
  project inspection and export at each of those incomplete revisions.
- Ordered repairs in both directions. The fixture created an audio binding
  before binding its water asset and later bound a replacement asset before
  updating both emitters in the same transaction.
- Refusal of a nonexistent water asset after a valid audio edit in the same
  request. The authored world, previous revision and other project file
  bytes stayed identical. An amended transaction could reuse that request ID.
- A real project checkpoint and worker draft. One MCP draft process staged
  an unresolved binding, and a separate MCP draft process repaired it.
  Strict project inspection then accepted the resulting draft.

The existing native water contract passed 134 requests covering authored
planning, the valve, mass accounting, rollback and save continuation.
The project contract passed 29 of 32 tests with three environment-specific
skips. All ten draft contract tests passed.

This check replaced three authoring C++ objects in a private copy of the
retained GCC archive and relinked headless Poima. The candidate also contained
the separate starter-suite authoring patch in the shared project translation
unit. The retained binary and archive were preserved. This record covers
the relinked Linux candidate, without Windows package, renderer, audio DSP,
or full source release qualification.

| Artifact | SHA-256 |
|---|---|
| Retained Linux executable | `471fc4d496b2787099cdc62349537664f7362d80e0c005d8909a86efa5e7e51c` |
| Private candidate | `2331db0af476c3580f114d0e52723ac48a335530aeee1b18c122e4b096b183ec` |
| New fixture | `780a518621821691827337fd065e04bd89c80cd0687c7dcf2c9ba3995458cf8b` |
