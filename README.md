# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/fayers-ai/hooks/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                                    |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|-------------------------------------------------------- | -------: | -------: | -------: | -------: | ------: | --------: |
| src/cline\_hooks/\_\_init\_\_.py                        |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/\_\_main\_\_.py                        |       45 |       19 |       16 |        3 |     54% |24, 37-47, 57-65, 77 |
| src/cline\_hooks/\_main.py                              |      265 |       25 |       60 |        8 |     88% |196, 237, 289-290, 340-\>345, 379-385, 388-391, 399-410, 414-418 |
| src/cline\_hooks/config.py                              |       10 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/\_\_init\_\_.py                   |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/event/\_\_init\_\_.py             |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/event/core.py                     |       42 |        1 |       10 |        1 |     96% |        45 |
| src/cline\_hooks/core/extension\_points.py              |       27 |        0 |        8 |        0 |    100% |           |
| src/cline\_hooks/core/frontend.py                       |       56 |        1 |       12 |        2 |     96% |154-\>156, 163 |
| src/cline\_hooks/core/hook/\_\_init\_\_.py              |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/hook/hook\_kwargs.py              |       50 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/hook/models.py                    |      145 |        5 |       10 |        1 |     96% |118-120, 224-225 |
| src/cline\_hooks/core/hook/outcome.py                   |       40 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/core/hook/registry.py                  |       15 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/core/hook/response.py                  |       38 |        0 |       12 |        0 |    100% |           |
| src/cline\_hooks/core/host/\_\_init\_\_.py              |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/host/adapt/\_\_init\_\_.py        |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/host/adapt/generic.py             |       30 |        3 |        2 |        1 |     88% |46, 67-\>69, 73, 77 |
| src/cline\_hooks/core/host/cli.py                       |       52 |        1 |        8 |        1 |     97% |        46 |
| src/cline\_hooks/core/host/frontends.py                 |       29 |        2 |        8 |        1 |     92% |     63-64 |
| src/cline\_hooks/core/host/git.py                       |       35 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/core/host/install.py                   |      173 |        3 |       50 |        2 |     98% |319, 355-356 |
| src/cline\_hooks/core/host/timing.py                    |        5 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/host/transcript.py                |       39 |        2 |        0 |        0 |     95% |    70, 82 |
| src/cline\_hooks/core/names.py                          |       16 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/core/parameters.py                     |       97 |        0 |        6 |        0 |    100% |           |
| src/cline\_hooks/core/payload.py                        |      169 |        4 |       46 |        4 |     96% |173, 347, 368, 404 |
| src/cline\_hooks/core/plugin.py                         |      256 |        4 |       58 |        0 |     99% |   544-547 |
| src/cline\_hooks/core/protocol.py                       |       96 |        3 |        8 |        1 |     96% |198, 277-278 |
| src/cline\_hooks/core/shared/\_\_init\_\_.py            |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/shared/checkout\_locks.py         |       35 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/core/shared/handoff\_acks.py           |       13 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/core/shared/research.py                |       38 |        4 |        4 |        0 |     90% |94, 123-125 |
| src/cline\_hooks/core/shared/specs.py                   |       21 |        1 |        0 |        0 |     95% |        64 |
| src/cline\_hooks/core/state.py                          |      199 |        4 |       54 |        2 |     98% |195, 277, 281-282 |
| src/cline\_hooks/core/user\_install.py                  |       25 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/core/vocabulary.py                     |       58 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/\_\_init\_\_.py              |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/antigravity/\_\_init\_\_.py  |        3 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/antigravity/install.py       |       21 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/frontends/antigravity/models.py        |       30 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/antigravity/protocol.py      |       67 |        0 |       16 |        0 |    100% |           |
| src/cline\_hooks/frontends/antigravity/transcript.py    |       18 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/frontends/claude\_code/\_\_init\_\_.py |        3 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/claude\_code/install.py      |       10 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/claude\_code/models.py       |       29 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/claude\_code/protocol.py     |       70 |        2 |       16 |        2 |     95% |144, 156-\>158, 192 |
| src/cline\_hooks/frontends/claude\_code/transcript.py   |      189 |       11 |       76 |        7 |     93% |117-118, 189, 192, 222, 258-259, 287, 339, 382, 385 |
| src/cline\_hooks/frontends/codex/\_\_init\_\_.py        |        3 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/codex/install.py             |       10 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/codex/models.py              |       20 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/frontends/codex/protocol.py            |       24 |        2 |        2 |        0 |     92% |    71, 75 |
| src/cline\_hooks/frontends/kiro/\_\_init\_\_.py         |        3 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/kiro/install.py              |       19 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/frontends/kiro/models.py               |       17 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/kiro/protocol.py             |       26 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/opencode/\_\_init\_\_.py     |        3 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/opencode/install.py          |       19 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/frontends/opencode/models.py           |       75 |        0 |       24 |        2 |     98% |94-\>106, 106-\>108 |
| src/cline\_hooks/frontends/opencode/protocol.py         |       39 |        1 |        0 |        0 |     97% |       117 |
| src/cline\_hooks/frontends/pi/\_\_init\_\_.py           |        3 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/frontends/pi/install.py                |       39 |        1 |        2 |        1 |     95% |        43 |
| src/cline\_hooks/frontends/pi/models.py                 |       66 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/frontends/pi/protocol.py               |       42 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/frontends/pi/transcript.py             |       50 |        2 |       18 |        3 |     93% |87-\>82, 95, 104 |
| src/cline\_hooks/handlers/\_\_init\_\_.py               |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/handlers/commands.py                   |      459 |       23 |      226 |       18 |     93% |122, 127-\>125, 143-144, 146-147, 152, 159-161, 184-187, 192-195, 498, 513, 567, 602, 604, 705, 709, 765-\>761, 767-\>761, 768-\>767 |
| src/cline\_hooks/handlers/context/\_\_init\_\_.py       |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/handlers/context/changed\_paths.py     |       29 |        2 |        6 |        0 |     94% |     35-36 |
| src/cline\_hooks/handlers/context/context\_nudge.py     |       13 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/handlers/context/git\_context.py       |       49 |        1 |       14 |        1 |     97% |        59 |
| src/cline\_hooks/handlers/guards/\_\_init\_\_.py        |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/handlers/guards/ai\_tells.py           |        8 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/handlers/guards/herdr\_guard.py        |       79 |        1 |       24 |        1 |     98% |        84 |
| src/cline\_hooks/handlers/guards/other\_agents.py       |       26 |        0 |        6 |        0 |    100% |           |
| src/cline\_hooks/handlers/guards/push\_guard.py         |       19 |        0 |       12 |        0 |    100% |           |
| src/cline\_hooks/handlers/guards/search\_paths.py       |       19 |        0 |        6 |        0 |    100% |           |
| src/cline\_hooks/handlers/hooks/\_\_init\_\_.py         |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/handlers/hooks/post\_tool\_use.py      |       51 |        3 |       14 |        3 |     91% |57, 69, 138 |
| src/cline\_hooks/handlers/hooks/pre\_compact.py         |       14 |        1 |        2 |        1 |     88% |        22 |
| src/cline\_hooks/handlers/hooks/pre\_tool\_use.py       |       83 |        8 |       28 |        5 |     88% |119-121, 207, 222, 227-228, 275, 279-\>282 |
| src/cline\_hooks/handlers/hooks/stop.py                 |       56 |        1 |       20 |        1 |     97% |        84 |
| src/cline\_hooks/handlers/hooks/task\_lifecycle.py      |       88 |        1 |       20 |        2 |     97% |127-\>131, 177 |
| src/cline\_hooks/handlers/hooks/user\_prompt.py         |       41 |        0 |       12 |        0 |    100% |           |
| src/cline\_hooks/handlers/search\_scope.py              |      263 |        4 |      102 |        2 |     98% |394, 410-411, 556 |
| src/cline\_hooks/hook\_server/\_\_init\_\_.py           |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/hook\_server/client.py                 |       77 |       50 |        8 |        0 |     32% |48-54, 63-65, 78, 82-83, 87-90, 102-118, 131-146 |
| src/cline\_hooks/hook\_server/files.py                  |       25 |        9 |        0 |        0 |     64% |29-30, 45-51 |
| src/cline\_hooks/hook\_server/fp.py                     |       16 |        7 |        2 |        0 |     61% |14-27, 42-43 |
| src/cline\_hooks/hook\_server/loop.py                   |      130 |      103 |       46 |        0 |     15% |39-49, 53-61, 65-76, 79, 83-107, 110-136, 139-140, 143-160 |
| src/cline\_hooks/hook\_server/timings.py                |       29 |        2 |        6 |        1 |     91% |42-\>40, 59-60 |
| src/cline\_hooks/hook\_server/wire.py                   |       44 |       30 |       12 |        0 |     25% |26-32, 41-61, 65-66, 71-72, 81-86 |
| src/cline\_hooks/model/\_\_init\_\_.py                  |        3 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/model/backends.py                      |       41 |        0 |        6 |        0 |    100% |           |
| src/cline\_hooks/model/client.py                        |       38 |        0 |        6 |        0 |    100% |           |
| src/cline\_hooks/plugin\_api/\_\_init\_\_.py            |        8 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/plugins/\_\_init\_\_.py                |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/plugins/agent\_worktree.py             |       33 |        1 |       10 |        1 |     95% |        22 |
| src/cline\_hooks/plugins/bash\_timeout.py               |       16 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/plugins/build\_redirect.py             |       73 |        5 |       14 |        0 |     94% |43-44, 123-125 |
| src/cline\_hooks/plugins/build\_tools.py                |       51 |        4 |       16 |        0 |     94% | 30, 60-62 |
| src/cline\_hooks/plugins/checkout\_lock.py              |      119 |        6 |       44 |        3 |     94% |55-56, 118, 119-\>114, 121, 139-140 |
| src/cline\_hooks/plugins/command\_rules.py              |      228 |        6 |       94 |        5 |     97% |36-\>30, 165, 238, 301, 336-337, 360 |
| src/cline\_hooks/plugins/context\_usage.py              |      144 |        1 |       48 |        1 |     99% |       300 |
| src/cline\_hooks/plugins/delegate\_peer\_guard.py       |       26 |        2 |        6 |        0 |     94% |     30-31 |
| src/cline\_hooks/plugins/delegation.py                  |       84 |        2 |       38 |        2 |     97% |  164, 192 |
| src/cline\_hooks/plugins/ecosystem.py                   |       49 |        1 |       14 |        1 |     97% |30, 123-\>125 |
| src/cline\_hooks/plugins/file\_structure.py             |       40 |        5 |       12 |        2 |     87% |59, 64, 68-70 |
| src/cline\_hooks/plugins/fixup\_guard.py                |       58 |        3 |       16 |        1 |     95% | 38, 60-61 |
| src/cline\_hooks/plugins/fork\_guard.py                 |       41 |        2 |       14 |        2 |     93% |    42, 67 |
| src/cline\_hooks/plugins/fork\_watch.py                 |       54 |        3 |       18 |        1 |     94% | 39-40, 46 |
| src/cline\_hooks/plugins/handback\_rescue.py            |       22 |        0 |        8 |        0 |    100% |           |
| src/cline\_hooks/plugins/handoff\_ack.py                |      132 |        3 |       56 |        2 |     97% |50, 55-56, 257-\>259 |
| src/cline\_hooks/plugins/managed\_files.py              |       53 |        4 |       14 |        0 |     94% |20, 32, 47-48 |
| src/cline\_hooks/plugins/nudges.py                      |      189 |       10 |       66 |        4 |     93% |249-255, 270, 383, 390-\>396, 455 |
| src/cline\_hooks/plugins/persistence.py                 |       39 |        1 |       14 |        1 |     96% |        73 |
| src/cline\_hooks/plugins/plan\_handoff.py               |       53 |        1 |       16 |        1 |     97% |       149 |
| src/cline\_hooks/plugins/research.py                    |       65 |        2 |       22 |        2 |     95% |  118, 168 |
| src/cline\_hooks/plugins/session\_context.py            |       21 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/plugins/shell/\_\_init\_\_.py          |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/plugins/shell/bare\_print.py           |        5 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/plugins/shell\_guards.py               |      101 |        4 |       36 |        2 |     96% |73, 84, 123-124 |
| src/cline\_hooks/plugins/skill\_guard.py                |       91 |        3 |       22 |        1 |     96% |95, 100-101 |
| src/cline\_hooks/plugins/startup\_blocks.py             |       72 |        1 |       20 |        0 |     99% |       121 |
| src/cline\_hooks/plugins/tool\_guards.py                |      101 |        3 |       40 |        1 |     97% |127-128, 170 |
| src/cline\_hooks/plugins/tool\_usage.py                 |       67 |        1 |       14 |        0 |     99% |        42 |
| src/cline\_hooks/plugins/tracking.py                    |       48 |        0 |       28 |        1 |     99% | 41-\>exit |
| src/cline\_hooks/proc/\_\_init\_\_.py                   |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/proc/limits.py                         |        5 |        5 |        0 |        0 |      0% |      3-14 |
| src/cline\_hooks/proc/model\_env.py                     |        2 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/proc/scope.py                          |       14 |        2 |        2 |        0 |     88% |     35-36 |
| src/cline\_hooks/quality/\_\_init\_\_.py                |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/quality/file\_length.py                |      121 |       19 |       42 |        7 |     80% |40-41, 59-\>61, 63, 123-\>125, 162-163, 178-188, 214-215, 218-219, 229 |
| src/cline\_hooks/server.py                              |      215 |      155 |       40 |        2 |     24% |121-143, 151-189, 194-207, 216-219, 228-238, 249, 253-259, 269-303, 316-343, 352-363 |
| src/cline\_hooks/settings.py                            |       88 |        2 |       12 |        0 |     98% |    65, 84 |
| src/cline\_hooks/state/\_\_init\_\_.py                  |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/state/files/\_\_init\_\_.py            |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/state/files/config\_file.py            |       11 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/state/files/disabled\_plugins.py       |       27 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/state/files/jsonfile.py                |       47 |        0 |        8 |        0 |    100% |           |
| src/cline\_hooks/state/files/tool\_usage.py             |       20 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/state/names.py                         |       15 |       15 |        0 |        0 |      0% |      7-28 |
| src/cline\_hooks/state/paths.py                         |       12 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/state/stop/\_\_init\_\_.py             |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/state/stop/blocked.py                  |       13 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/state/store.py                         |       68 |        0 |       18 |        0 |    100% |           |
| src/cline\_hooks/state/tool\_paths.py                   |       26 |        0 |        8 |        0 |    100% |           |
| src/cline\_hooks/state/track/\_\_init\_\_.py            |        0 |        0 |        0 |        0 |    100% |           |
| src/cline\_hooks/state/track/agents.py                  |       24 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/state/track/finished.py                |       33 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/state/track/memory.py                  |       33 |        0 |        2 |        0 |    100% |           |
| src/cline\_hooks/state/track/retrospective.py           |       30 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/state/track/skills.py                  |      109 |        3 |       30 |        1 |     97% |181, 186-187 |
| src/cline\_hooks/state/track/workspace.py               |       23 |        0 |        4 |        0 |    100% |           |
| src/cline\_hooks/uninstall.py                           |       60 |        2 |       22 |        2 |     95% |    37, 88 |
| **TOTAL**                                               | **7796** |  **624** | **2052** |  **123** | **91%** |           |


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/fayers-ai/hooks/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/fayers-ai/hooks/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/fayers-ai/hooks/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/fayers-ai/hooks/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2Ffayers-ai%2Fhooks%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/fayers-ai/hooks/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.