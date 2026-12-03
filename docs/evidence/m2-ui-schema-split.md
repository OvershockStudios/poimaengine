# UI discovery compilation split

The split moves authored and logical runtime UI discovery into
`world_schema_ui.cpp`. Base discovery calls it at the original position
in the transaction schema's ordered alternatives. Public discovery
methods, selectors, limits and schema revision are unchanged.

The matched Linux comparison used Clang 21.1.8, C++20, `-O1 -DNDEBUG`,
SSE2 and the same simulation, audio, CoreCLR and Native AOT host
definitions. Renderer and game UI presentation were disabled. The
baseline includes the finish-message schema, per-kind selection and
the final stable-ID inspection guard. The split executable replaced
only the schema object and added the new UI object, keeping the other
native link inputs. Only source/include search paths and output and
dependency paths differed in the compared schema compile commands.
The results describe this development relink and its CPU workload.

| Operation | Wall time | Peak RSS |
|---|---:|---:|
| Baseline monolithic schema compile | 160.277 s | 1,063,788 KiB |
| First split compile, base schema | 154.476 s | 1,039,212 KiB |
| First split compile, UI schema | 5.391 s | 295,940 KiB |
| First split relink | 0.887 s | 135,904 KiB |
| Edited UI schema only | 5.355 s | 295,892 KiB |
| Relink with the edited UI object | 0.888 s | 135,968 KiB |

The isolated edit took 6.24 seconds including relink. The measured
first two schema compiles together took 159.87 seconds, close to the
baseline measurement. The edit changed a description in a scratch
source copy. Native discovery showed that description change in the
two intended locations. The dependency output identifies
`ui_authoring_schema.hpp` only for the UI object after the split.
The measured split and edited compilation processes recorded zero swaps.

The full 774,203-byte reply and five selected discovery requests returned
byte-identical JSON before and after the split. The comparison includes
per-kind UI variants and the original unqualified selection. Actual
native UI inspections also matched for stable-ID lookup, paging, missing
ID, zero ID and a mixed selector. Both binary owners closed normally.

| Artifact | SHA-256 |
|---|---|
| Combined native baseline | `798002abe834aba936c98a865e3b36302fd5930ca1de42e5984e0ad3838b1eab` |
| Split native executable | `19cbb049c62e4678b1dbf88c922395e5441b9907c393b329c8d63daf072a8be3` |
| Matched six-response discovery output | `1a743e44134e51d07c1e3ef3fe597cc5335784b4dad6b549da411620258574f7` |
