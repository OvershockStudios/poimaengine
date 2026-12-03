# Windows Launcher release pair qualification

<!-- SPDX-License-Identifier: Apache-2.0 -->

The production installer linked into the Windows launcher test installed
the original 0.0.485 and 0.0.520 release pairs using a controlled GitHub
HTTP feed. Both installed Windows native processes reported their exact
package versions. The test read the original ZIPs in place and used a
fresh WSL ext4 directory for installation.

| Package | Archive SHA-256 | Verified files |
| --- | --- | ---: |
| 0.0.485 | `90cebcd4901b6ab16b09916f95d50e9795f24c9b8e5f21be6bbe044ecf168c0a` | 515 |
| 0.0.520 | `8447907a141bbd6e44ac6ffe7dff0ff0275028d9fb8652854152c6e0bb9d4e8e` | 519 |

Thirteen checks passed. An empty Preview feed left a fresh profile without
an active engine. Other checks covered update pagination, cancellation,
archive and member rejection, activation, rollback hold and exact-version
recovery. The final active engine was 0.0.520 and the previous engine was
0.0.485. Run [the release-pair check](../WINDOWS_LAUNCHER.md#qualification)
against the original pairs to repeat it.

The 0.0.520 desktop, authoring pack and bundled sample identify that
version. Its bundled native runtime exposes the 584-byte gameplay service
view. Source checkpoint 0.0.547 at `2431ac96` includes later Creator C#
preview builds, guarded agent source editing and headless preview
playtesting. It also includes the optional 600-byte reservoir exchange view.
The release producer rejected the retained 0.0.520 runtime descriptor for
0.0.547 source. Tests that overlay updated Creator assemblies on the older
runtime qualify their named workflows under that configuration.

The anonymous [public release list](https://github.com/OvershockStudios/poimaengine/releases)
was empty during the review. This run covered a controlled feed with
retained packages. Public delivery of the current Creator and agent
workflow needs a matching release set. The test uses Windows CLR on an
existing development host, with clean-machine startup and provider
sign-in outside its scope.
