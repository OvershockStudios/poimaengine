# Windows x64 recipient trial at 0.0.602

The trial used the untouched internal 0.0.602 Launcher and engine ZIPs from
source revision `a2068caf176766751a5c5837d174a2468f50e838`. It ran on a
Windows x64 development laptop with an NVIDIA GeForce RTX 4070 Laptop GPU
and a working Vulkan driver. The automation ran Windows PowerShell 5.1
from WSL, read the archives from a WSL share, and installed to a new
portable NTFS directory. The first attempt stopped before installation
because the harness passed a PowerShell provider-qualified path to a
.NET file API. Passing the native filesystem path fixed the harness.
The release files were unchanged. [Package production and archive audit](m2-windows-preview-602-package.md)

The launcher opened with an empty portable profile. **Installation
options → Install from ZIP** verified all 565 engine entries, cleared
the install staging area, and enabled **Open Poima**. Creator Home made
a new starter with its generated suite. **Play** presented four hardware
frames by simulation tick 6 with zero NVRHI errors. **Stop** released
the preview. The Launcher and Creator exited normally. The regular
Launcher settings kept their original bytes.

**Export build** verified revision 1 with six passing assertions across
three groups. The report matched the project ID, bundle SHA-256
`12d210d6338b37aa26f05d33207b54f3ae1e61341170bb7aa613f22fd8afa8b9`
and suite SHA-256
`a453b3df0da4877888a1c5794a21d53ce3d61df27a7cfa972fc5a84016a806db`.

| Group | Passing assertions |
| --- | --- |
| Stand on the starter floor | 2. The player landed and stayed at depth 2 at tick 56. |
| Walk forward | 2. Depth started at 2 and reached 0.93422 after 16 forward ticks. |
| Jump from the floor | 2. Height rose from about −0.02001 to 0.54634 after eight jump ticks. |

The trial moved the same verified export to a recipient folder and hid the
original project and installed engine paths. From a separate working directory,
`launch.cmd` ran a 16-tick forward replay with an explicit external save
directory. Its environment used only the Windows system directories on
`PATH` and cleared the .NET SDK and Visual Studio environment overrides.
The bundled native player presented 16 hardware frames, reported
`replay_complete` with zero NVRHI errors, and exited zero within the
60-second process bound. The relocated game manifest retained the hash
tested in Creator.

This was an automated local ZIP install and starter trial on a machine
with developer tools already installed. It covered forward playback and
the use of an external save directory. Clean-machine setup, save
continuation, download from a public feed, provider sign-in and an
unaided first-time creator session remain separate tests.
