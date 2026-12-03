<!-- SPDX-License-Identifier: Apache-2.0 -->
# Creator asset catalog search qualification

Checkpoint 0.0.520 introduced [asset name search](../ASSETS.md#browse-cooked-assets).
The checks below used feature candidates based on 0.0.512. Windows Creator ran
on an inactive desktop in software UI mode with a portable support environment
and the candidate Creator assembly, CLI and desktop bridge.

All 14 cases in [the native asset contract](../../tests/asset_contract.py)
passed on Windows and Ubuntu. They cover real cooked assets, label filtering,
pagination and a read-only catalog query running alongside the world writer.
In an earlier Creator build, the catalog child tried to open a second writer
and exited with code 4.
The qualified build uses the read-only catalog command.

The [Creator fixture](../../tests/creator_asset_search.ps1) imported 67 images
into a new project and found 65 matching labels across two pages. The last
item added to the chat draft had the same cooked ID as the native search
result. The fixture also checked empty results, clearing the search and
replacing a query. Creator exited normally.

In the first stress attempt, the superseded reader exited normally before
the fixture observed cancellation. In the passing run, replacing a search
cancelled a live reader during a normal scan. With an independently held
native reader, replacement cancelled that reader and the latest query
returned the expected asset. Closing the dialog cancelled a separately held
reader. The held-reader window answered a Windows message probe in 1.8 ms.
UI Automation took about two seconds to change the text or close the dialog,
including in the idle control. These measurements describe the message pump
and the automation fixture. Human input latency and clean-machine installation
were outside this qualification.

## Label-store timing

The timing fixture used 4,096 synthetic package filenames and label
sidecars, with four matches. The native catalog returned the expected
results and cursors. Times are warm medians of ten measurements per query
after one initial measurement in the same process.

| Host | Unfiltered | Sparse first page | Sparse second page | Zero matches |
| --- | ---: | ---: | ---: | ---: |
| Ubuntu | 12.5 ms | 38.7 ms | 26.2 ms | 38.8 ms |
| Windows NTFS | 12.2 ms | 1,292 ms | 887 ms | 1,731 ms |

The first measured sparse page on Windows took 20.2 seconds. The fixture
measured catalog metadata reads and left cooked package bytes unread.
