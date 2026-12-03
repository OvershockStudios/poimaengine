# Windows Creator first-play recovery

A Windows desktop trial opened fresh projects from Creator Home with Vulkan
drivers masked for the owned processes. Both runs used the installed 0.0.548
native engine and desktop bridge with a managed Creator overlay. The baseline
used the managed standalone-agent configuration candidate. The recovery run
used the managed change based on 0.0.596. The older native package did not
generate the current starter check suite, so the trial supplied the current
native starter suite to each project before first play.

In both runs, the first preview stopped after a Vulkan surface error. The
baseline presented the driver diagnostic, **Play**, and the ordinary
**Export build** action. In the recovery run, **Check game without graphics**
opened the saved gameplay verification path. Removing the suite before the
click produced a missing-checks diagnostic and no game bundle. After restoring
the suite, the same action built the saved revision and verified the exported
native game headlessly. **View playtest results** opened in Creator.

The report recorded all three starter groups passing at revision 1. Its
project ID, bundle SHA-256 and suite SHA-256 matched the captured inputs.
The authored manifest, world and suite remained byte-identical in both runs,
and both Creator processes exited normally. This trial covered driver
failure and headless checks. Rendered playback requires a working Vulkan
driver.
