# Windows 0.0.505 Creator preview qualification

<!-- SPDX-License-Identifier: Apache-2.0 -->

The local release automation built the Windows x64 launcher, a 517-member
engine archive, its inventory, the CoreCLR authoring pack and the Native AOT
Collection Room sample. The native CLI and desktop bridge came from a
stripped CMake installation of `61b9602278c31bae6a43e7b6cbd7c93cc71f2c24`.
Packaging used `fe65b195055d6a277edc196e808510b288813b22`, with identical
native inputs and the final managed recovery status copy. All 517 installed
members matched the engine inventory. The four packaged reference files
matched the source guides and the complete text returned by native
`world.reference`. Both built-in source package digests matched their
sources. The new starter contained its two agent guide files and the
installed 17-file authoring pack passed admission.

The production launcher installed the local archive in a blank portable
profile, opened Creator Home and created a project. The launcher, Creator
and automation owners exited with code zero. This ran on a separate
inactive Windows desktop without switching the user's desktop. The usual
launcher settings remained unchanged.

First Play initially attached the game preview at tick zero and returned
no presented frame before a status request hit its two-second IPC
deadline. The first automation run recorded the failure and cleaned up
its owned processes. A fresh run installed the same archive on a separate
inactive desktop. Its bounded retry allowed the same startup read
timeout and accepted a frame only after the preview presented. The
hardware report identified an NVIDIA GeForce RTX 4070 Laptop GPU, tick 5,
four presented frames and zero NVRHI errors. Stop detached the view and
deactivated the runtime. Both application owners and the automation
process then exited with code zero.

The production installer also passed all 12 offline local-package cases
using the retained 0.0.485 ZIP and the new 0.0.505 ZIP. These cover
installation, reuse, missing inventory, wrong length, corrupt ZIP,
corrupt member inventory, cancellation, update, rollback, cached
reactivation, wrong pinned project version rejection and restoration of
the exact pinned ZIP without activation. The test issued zero HTTP requests.

The installed Collection Room ran headlessly after relocation with its
original source directory hidden. Native AOT reached completion at
tick 245 and loaded the verified checkpoint from tick 3. Both the warm
continuation and a fresh process completed the room. The two owners
exited with code zero after 68 and 32 request/reply pairs respectively.

An auxiliary inventory reader initially hit the Windows path-length limit
in a deeply staged license path. Its retry used extended-length paths.
An independent install also confirmed authoring pack admission after a
separate test overlay introduced hardlinks into the first install.
The production installer had verified the inventory on both installs.

| Artifact or receipt | SHA-256 |
| --- | --- |
| Engine ZIP | `0fbdae5ff82b7180958bedc8495d025c9ed6dc605cbb45f74ecba1ad116f1a88` |
| Engine inventory | `f2c63fba575facecdbdd5b9a577159984e77cd885505d5477156d85db3165d5b` |
| Launcher ZIP | `1c8db1d382014dd1e0320cae78b9adebc7f31a3d68ea6add7008ae0a7667855e` |
| Native CLI | `2619ff3cf63e31aa6bc965eeba464dfd272a5ced34bbc6da265b509cb394ce23` |
| Native desktop bridge | `86d3952826adf835432ef0e91f9ef58e8cb10d676398d8ab173f4d57f2845317` |
| Installed authoring manifest | `349fbdf56afced99047a41a0a798768d64d3167183b51805f028e1e20429fc4b` |
| Installed reference and starter check | `d384f450203a9210413c8d72067411e1649c93ae29c87eb95bbb54c83af027b6` |
| Production launcher and Create | `7ab37417d9094a636cb07f4e1b759b917883201b13c4a976c3d486d28509c72f` |
| First Play initial timeout | `7960272997d246dd6757b9f076257c55f3f6a8b321837f7e99c77119f13adbda` |
| First Play and Stop retry | `095a9f023551dd869538783d1ec8735840eafc02cf5aceda9090957feb6cf5ca` |
| Offline update and rollback | `db57e145f32ef03302a9267dd3af3360c7aee90ceedadd44683cceaccbbcd6f1` |
| Relocated Collection Room | `914d7e404f1b0d487adf0662630307791af63da420fa5564212d579298ab6a73` |

This qualification went through a local ZIP on the development Windows
host. Online delivery, a clean Windows host, sign-in and live model
turns remain outside its scope. The release assets were kept private.

[Windows launcher qualification](../WINDOWS_LAUNCHER.md#qualification)
