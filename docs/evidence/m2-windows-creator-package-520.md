# Windows Creator 0.0.520 package qualification

<!-- SPDX-License-Identifier: Apache-2.0 -->

The Windows x64 release set was built from frozen commit
`a45dbe17be143dee581ff8b331fd65bae8468761`. The launcher and Editor
reported file version 0.0.520.0. The native CLI reported 0.0.520 for Windows
x86-64. The launcher, Editor, managed bridge and gameplay SDK recorded the
same source revision. The bridge and SDK kept their 1.0.0.0 file versions.

| Release artifact | SHA-256 |
| --- | --- |
| Poima-0.0.520-Windows-x64.zip | `8447907a141bbd6e44ac6ffe7dff0ff0275028d9fb8652854152c6e0bb9d4e8e` |
| Poima-0.0.520-Windows-x64.manifest.json | `f56e1d69c8c998cb93e5c5287c308bd4b9562b93771fdd167432814755e4b46c` |
| Poima-Launcher-0.0.520-Windows-x64.zip | `5be374c51696fef07ed683039d62e7f1a81145b93bf887fbd7594e976c87b1b7` |

## Installed checks

- The precompiled launcher installed the local ZIP in a blank portable
  profile and verified all 519 inventory members. Creator Home opened and
  created a starter. First Play presented three frames by tick 2 on an
  NVIDIA RTX 4070 Laptop GPU, with zero reported NVRHI errors. Stop detached
  the preview. The launcher and Creator exited normally. A separate render
  smoke check presented two hardware frames with zero reported NVRHI errors.
- The installed catalog queried 65 matching imported assets. Creator chose
  the last match and added the expected asset to the draft. Four installed
  guides matched the complete native `world.reference` responses. Two
  bundled package digests matched their source content, and the installed
  CoreCLR authoring pack passed validation.
- The compiler-free profile refused C# compile and publish requests. It
  exported and verified the starter, retained the last passing candidate
  after a failed check, and refused a tampered bundle before starting a
  child process. The valid candidate remained recoverable.
- The packaged reducer used its embedded Python and the matching native
  verifier. It reproduced the failed movement expectation at tick 16,
  removed one input, and reproduced the same observation on repeated runs.
  The bundled Native AOT Collection Room ran after relocation with its
  source hidden. It completed, restored a save, and completed again from
  the same checkpoint in a fresh process.

The first inventory verifier still looked for a 0.0.505 installation and
stopped before checking the files. It passed after deriving the version
from the package receipt. The archive and installation were unchanged.

This was an offline trial on an existing Windows development host. It used a
declared compiler-free profile. The earlier [0.0.505 trials](m2-windows-precompiled-creator.md)
cover masking build tools and reopening with them available. Clean-machine
setup, live release delivery, provider sign-in and a two-version
update and rollback were outside the .520 trial.
