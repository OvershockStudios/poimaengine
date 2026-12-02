# Installed animation source in Poima 0.0.498

The CLI and connected Creator service list the same built-in
`poima.animation` source package. The engine installs
`gameplay-src/GripWeightMotion.cs` with SHA-256
`2d1b62e8c3fa083967a83abb900b64fad13c60fc6fbd002197cb851932fac7da`.
The catalog and receipt identify its Apache-2.0 source and engine version.

The native source-install suite passed all 18 recorded CLI cases on Windows
x64 and Ubuntu 26.04.1 x64. Two independent install attempts published one
file. An owning world process blocked a separate CLI mutation. An identical
retry after an authored revision change returned `changed: false`. Stale
guards, a case-equivalent filename, and a creator's different source bytes
were rejected. A new editable project from the source checkpoint recovered
the original helper while the working copy kept the creator's changes.

## Installed gameplay

Both runs used .NET SDK 10.0.404 and a freshly built format-v2 17-resource
authoring pack. The Windows pack manifest SHA-256 was
`e10ad6747b198df0faf78ccf62f32271ab140512ec7b060ab421d21fb26ab22f`.
The Ubuntu pack manifest SHA-256 was
`44e6ccb39a379c994083d204d8dd43d570773acf7d4d332199c137506365bfd2`.

- **Windows.** A new gameplay project installed the helper, compiled it
  with the authoring pack, and adopted the Native AOT artifact. The exported
  bundle was relocated and the original project was made unavailable at its
  prior location. The bundled native owner reported `project.gameplay` with
  `Uses = 100` as `int32` and exited normally. The compiled game library
  SHA-256 was `03deec6b77695b7a21d28d60ea74db1a26d2e6005b3cad1133c46b7ecb28e94c`.
  The selected observation report SHA-256 was
  `af744c8c7add4908ff6d483a53850dc4c00b37558f53570df67ee0c7a94c2353`.
- **Ubuntu.** The installed CLI and pack worked with the staged engine
  checkout unavailable at its build-time location. The main MCP tool exposed
  package install through `poima_source` and rejected the same mutation
  through `poima_call`. A package install and an idempotent retry preceded
  ordinary source edits, native publication and guarded adoption. The first
  Native AOT callback reached float32 `Weight = 1.0` at tick 12. A revised
  game reached `0.5` in a fresh owner, and the source-checkpoint copy reached
  `1.0` with the earlier artifact in another fresh owner. A package retry
  left the edited helper in the working project.

The initial Windows native compile failed on a string-to-JSON guard
comparison. The corrected build compares validated values by native type.
The first Windows observer read the values from the wrong result field. Its
raw reply already contained the expected value, and the corrected observation
used the same relocated bundle. A first Ubuntu build used a directory outside
the build cache's admitted root and stopped before compiling the engine.
An Ubuntu workflow then tried to replace a Native AOT image in the same
process and the runtime refused it. A later observer looked for the backend
on the reduced inspection result. The successful follow-up used the original
load receipt for the backend and schema, the inspection receipt for the
values, and fresh owners for the revised and recovered images.

These runs covered installed source authoring and native headless execution.
They provide evidence for source-checkpoint recovery on Ubuntu and relocated
game execution on Windows.
