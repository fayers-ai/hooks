# Changelog

## [0.22.1](https://github.com/fayers-ai/hooks/compare/v0.22.0...v0.22.1) (2026-12-30)


### Bug Fixes

* keep running when a plugin exits ([#701](https://github.com/fayers-ai/hooks/issues/701)) ([06cc8c8](https://github.com/fayers-ai/hooks/commit/06cc8c8454cdb6c72b7a552e73d2eed1a4b8224d))

## [0.22.0](https://github.com/fayers-ai/hooks/compare/v0.21.0...v0.22.0) (2026-12-29)


### Features

* export parse_command from plugin_api ([#699](https://github.com/fayers-ai/hooks/issues/699)) ([95737bf](https://github.com/fayers-ai/hooks/commit/95737bff072a29cf33ca0b20dca6a013073e52ce))

## [0.21.0](https://github.com/fayers-ai/hooks/compare/v0.20.2...v0.21.0) (2026-12-22)


### Features

* log the hook server's pid and socket path when it starts ([#691](https://github.com/fayers-ai/hooks/issues/691)) ([eaf6004](https://github.com/fayers-ai/hooks/commit/eaf600403553d6611951697c212ca3e7c10c9c36))
* remove the bundled plugins ([#695](https://github.com/fayers-ai/hooks/issues/695)) ([dba28ba](https://github.com/fayers-ai/hooks/commit/dba28ba55cd70f92529ca1e76009bd71f38c867c))


### Bug Fixes

* count every mcp-memory write tool as a memory write ([#692](https://github.com/fayers-ai/hooks/issues/692)) ([6cdbadb](https://github.com/fayers-ai/hooks/commit/6cdbadb69786f1c39b8273b80b6cef56176c72b8))

#### codex

* map Codex's own tool names and parse apply_patch paths ([#690](https://github.com/fayers-ai/hooks/issues/690)) ([64e7891](https://github.com/fayers-ai/hooks/commit/64e789110150ec803c272da6942b05eb96121302))

#### plugins

* deliver the git-usage skill on the first read-only git call ([#688](https://github.com/fayers-ai/hooks/issues/688)) ([9b8b821](https://github.com/fayers-ai/hooks/commit/9b8b82122deec44493d1084eeb9da879dd224027))

#### server

* retry a request that fails after the code was reinstalled ([#689](https://github.com/fayers-ai/hooks/issues/689)) ([fa22508](https://github.com/fayers-ai/hooks/commit/fa22508e389ceb709e1e6017c0d4ca4bcd9e5f10))

## [0.20.2](https://github.com/fayers-ai/hooks/compare/v0.20.1...v0.20.2) (2026-12-21)


### Bug Fixes

#### pi

* name a recover script found on PATH in the hook failure hint ([#682](https://github.com/fayers-ai/hooks/issues/682)) ([b07cf0d](https://github.com/fayers-ai/hooks/commit/b07cf0d2ea55466a29bd886df930a459912d9615))

## [0.20.1](https://github.com/fayers-ai/hooks/compare/v0.20.0...v0.20.1) (2026-12-20)


### Bug Fixes

* allow git range-diff and other read-only git commands in the checkout lock ([#666](https://github.com/fayers-ai/hooks/issues/666)) ([d32585d](https://github.com/fayers-ai/hooks/commit/d32585d3757f108d36bdaf365bfcef7a64e43434))
* let unlock free a worktree lock and never drop another session's lock ([#668](https://github.com/fayers-ai/hooks/issues/668)) ([ddce036](https://github.com/fayers-ai/hooks/commit/ddce03664148c01619fc2ead8bfc0482d9bd0d32))

#### checkout-lock

* take no lock for a refused tool call ([#673](https://github.com/fayers-ai/hooks/issues/673)) ([1313a1e](https://github.com/fayers-ai/hooks/commit/1313a1e5afa5875e88b4ca5de9a723d091f116f0))


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#672](https://github.com/fayers-ai/hooks/issues/672)) ([2b8e076](https://github.com/fayers-ai/hooks/commit/2b8e076f5d4a8810dd8b1c61b98f92f6fd37654d))
* update all non-major dependencies ([#678](https://github.com/fayers-ai/hooks/issues/678)) ([ae03ff4](https://github.com/fayers-ai/hooks/commit/ae03ff45f08f13bda6dc903beb2338cdd05069a4))

## [0.20.0](https://github.com/fayers-ai/hooks/compare/v0.19.0...v0.20.0) (2026-12-19)


### Features

* log each served event's time and print p50 and p99 per frontend ([#657](https://github.com/fayers-ai/hooks/issues/657)) ([0d2579a](https://github.com/fayers-ai/hooks/commit/0d2579aff65ea9eb1453fbcf1b426fe91b00b121))
* serve a core frontend with no hooks package through a generic adapter ([#653](https://github.com/fayers-ai/hooks/issues/653)) ([9a2cfaa](https://github.com/fayers-ai/hooks/commit/9a2cfaaca5e9e955c2c47455044f1418a6f9bbad))
* take hook fields from core parse_event ([#649](https://github.com/fayers-ai/hooks/issues/649)) ([77e88ec](https://github.com/fayers-ai/hooks/commit/77e88ec1f459a2d1b48e752b6895694376a8eba2))
* take session env keys and handback fields from core parse_event ([#655](https://github.com/fayers-ai/hooks/issues/655)) ([84a2c33](https://github.com/fayers-ai/hooks/commit/84a2c3352f1b8f975b4d07f12caec04e22eb7ab2))
* take the hook name from core parse_event ([#651](https://github.com/fayers-ai/hooks/issues/651)) ([17f069a](https://github.com/fayers-ai/hooks/commit/17f069a96d1c808f84e9003a9a9cd90a359376e1))
* take the user message and stop fields from core parse_event ([#652](https://github.com/fayers-ai/hooks/issues/652)) ([f2682cc](https://github.com/fayers-ai/hooks/commit/f2682ccd39c637c1700897bba9a2ff0d68603ef4))
* take tool event fields from core parse_event ([#654](https://github.com/fayers-ai/hooks/issues/654)) ([67d63a8](https://github.com/fayers-ai/hooks/commit/67d63a8288969b72416c5e12939b0f5d1aa417a0))

#### ci

* add the retired commit scopes file ([#656](https://github.com/fayers-ai/hooks/issues/656)) ([2cbde1e](https://github.com/fayers-ai/hooks/commit/2cbde1e1e199216dc29f854cf41273b1b69998e1))

#### stub

* start the hook server from the stub where none runs ([#658](https://github.com/fayers-ai/hooks/issues/658)) ([5268937](https://github.com/fayers-ai/hooks/commit/52689379de96c0a506d170e2b00fc64b3228011d))


### Bug Fixes

* allow reflog with a ref or log flags first ([#647](https://github.com/fayers-ai/hooks/issues/647)) ([dd60b17](https://github.com/fayers-ai/hooks/commit/dd60b174859787d080c08d515af8fe8aff838313))
* allow stash list format and count flags ([#646](https://github.com/fayers-ai/hooks/issues/646)) ([d87eb7c](https://github.com/fayers-ai/hooks/commit/d87eb7cc49978036265d59afe19cf4825220ad1c))
* import frontend definitions from their ai path ([#650](https://github.com/fayers-ai/hooks/issues/650)) ([fa2d200](https://github.com/fayers-ai/hooks/commit/fa2d20009fd8c7a2eeb749a5be80424acafc5471))
* send user notes on UserPromptSubmit ([#638](https://github.com/fayers-ai/hooks/issues/638)) ([6a20328](https://github.com/fayers-ai/hooks/commit/6a203287fc6797df379dcf830111606ec2160f74))

#### nudges

* stop the delegates-stopped nudge firing after a delegate reports ([#640](https://github.com/fayers-ai/hooks/issues/640)) ([307190d](https://github.com/fayers-ai/hooks/commit/307190d1cc89aa9b43d34ad872acf671c3c94093))

#### plugins

* read the large-read guard's temp directory per call ([#663](https://github.com/fayers-ai/hooks/issues/663)) ([3e1e1f2](https://github.com/fayers-ai/hooks/commit/3e1e1f284cec2742d30ef6c5b2f1066f3b97c038))


### Miscellaneous Chores

* drop CONTRIBUTING.md for the org default (+1 more) ([#662](https://github.com/fayers-ai/hooks/issues/662)) ([561faf3](https://github.com/fayers-ai/hooks/commit/561faf3601c205fdf383074c1a484ceede50f534))

## [0.19.0](https://github.com/fayers-ai/hooks/compare/v0.18.1...v0.19.0) (2026-12-17)


### Features

* find hooks frontends through core discovery ([#633](https://github.com/fayers-ai/hooks/issues/633)) ([5705632](https://github.com/fayers-ai/hooks/commit/5705632fc89901eaa1801af0a92f350d4cc5f286))

#### stub

* add a Rust hook entry point that forwards events to the hook server ([#634](https://github.com/fayers-ai/hooks/issues/634)) ([df1036a](https://github.com/fayers-ai/hooks/commit/df1036ae892bc89d849ec41766f62b09fc79ff38))


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#635](https://github.com/fayers-ai/hooks/issues/635)) ([f1e787c](https://github.com/fayers-ai/hooks/commit/f1e787c661141121e13303b4e891642f72a9a1fd))

## [0.18.1](https://github.com/fayers-ai/hooks/compare/v0.18.0...v0.18.1) (2026-12-16)


### Bug Fixes

* allow a hook whose input fails to parse before a protocol is set ([#623](https://github.com/fayers-ai/hooks/issues/623)) ([62cf595](https://github.com/fayers-ai/hooks/commit/62cf5950045728fb107de04df3084ef9cdaae69b))


### Miscellaneous Chores

#### deps

* lock file maintenance ([#585](https://github.com/fayers-ai/hooks/issues/585)) ([95bcae5](https://github.com/fayers-ai/hooks/commit/95bcae513ab16c9ec1c834c777a571637f6e41b3))

## [0.18.0](https://github.com/fayers-ai/hooks/compare/v0.17.0...v0.18.0) (2026-12-15)


### Features

#### cli

* add fai-hooks and deprecate cline-hook ([#563](https://github.com/fayers-ai/hooks/issues/563)) ([1bd51c5](https://github.com/fayers-ai/hooks/commit/1bd51c59adc51b8adfa9d9a1e9d0e4ec72942b0a))

#### context-usage

* warn about a long session after 175 turns and name handoff ([#604](https://github.com/fayers-ai/hooks/issues/604)) ([34cef47](https://github.com/fayers-ai/hooks/commit/34cef474bd22b4201b9c4b3b33a69a8e76f16d3f))

#### context

* tell the model when the session is in a linked worktree ([#607](https://github.com/fayers-ai/hooks/issues/607)) ([d5b2a2c](https://github.com/fayers-ai/hooks/commit/d5b2a2c9840941500255cde8d245354a710b9f04))

#### plugins

* block a delegate from messaging a peer session ([#584](https://github.com/fayers-ai/hooks/issues/584)) ([c7fdb66](https://github.com/fayers-ai/hooks/commit/c7fdb66cca6401f72159e0d0e75217759be66a86))

#### shell-guards

* block git stash in a repo with linked worktrees (+1 more) ([#589](https://github.com/fayers-ai/hooks/issues/589)) ([0ba1bd0](https://github.com/fayers-ai/hooks/commit/0ba1bd0cc50825b96996c5c42912b03094f6b4dc))


### Bug Fixes

* detect Codex payloads by their turn_id field ([#578](https://github.com/fayers-ai/hooks/issues/578)) ([15e7df2](https://github.com/fayers-ai/hooks/commit/15e7df2a03386862b76cec576529ded0f9f92aed))

#### command-rules

* block the standalone echo only for one bare print of literal text ([#598](https://github.com/fayers-ai/hooks/issues/598)) ([475ba0b](https://github.com/fayers-ai/hooks/commit/475ba0b8db97422a7bd82afe307a17ea12a76576))

#### nudges

* drop the session title nudge ([#613](https://github.com/fayers-ai/hooks/issues/613)) ([5dcf511](https://github.com/fayers-ai/hooks/commit/5dcf511c3df1aedd8574e0c471f3436ab6a5b449))

#### pi

* clear the session note once the first agent turn starts ([#602](https://github.com/fayers-ai/hooks/issues/602)) ([5fbae82](https://github.com/fayers-ai/hooks/commit/5fbae8298d8a6b13de25debe64a6c471c4a24c76))
* keep the session start note on screen ([#582](https://github.com/fayers-ai/hooks/issues/582)) ([3b2966f](https://github.com/fayers-ai/hooks/commit/3b2966f98e7aa3f059f10e2d120c21375f735422))
* show the session note again after a reload ([#595](https://github.com/fayers-ai/hooks/issues/595)) ([10f1927](https://github.com/fayers-ai/hooks/commit/10f1927d41132077f2e50e54a1470283a8747174))

#### plugin

* skip a distribution with no name when listing recover scripts ([#608](https://github.com/fayers-ai/hooks/issues/608)) ([ed836f1](https://github.com/fayers-ai/hooks/commit/ed836f149e2a95e9dcfff090c4034aa6a8b08249))

#### skill-guard

* block a command until its skill is read ([#579](https://github.com/fayers-ai/hooks/issues/579)) ([f2e8566](https://github.com/fayers-ai/hooks/commit/f2e85660c8c70e834f01832d7063583a4881a1b0))


### Miscellaneous Chores

* drop CONTRIBUTING.md for the org default ([#583](https://github.com/fayers-ai/hooks/issues/583)) ([71c2e43](https://github.com/fayers-ai/hooks/commit/71c2e43e8664b7c5d064ac10c3a723fbe46fcc34))

#### deps

* update all non-major dependencies ([#567](https://github.com/fayers-ai/hooks/issues/567)) ([db83ead](https://github.com/fayers-ai/hooks/commit/db83eadb1abeda5f74ef791d19ff62356e0e6dad))
* update all non-major dependencies ([#569](https://github.com/fayers-ai/hooks/issues/569)) ([a4c10f1](https://github.com/fayers-ai/hooks/commit/a4c10f1e19e49fb01d560ab7362ecac25304d534))
* update all non-major dependencies to v1.10.0 ([#603](https://github.com/fayers-ai/hooks/issues/603)) ([5bd4fd1](https://github.com/fayers-ai/hooks/commit/5bd4fd1eba80d8dd4d60df98dcca081d3cb44d0d))
* update all non-major dependencies to v1.9.0 ([#564](https://github.com/fayers-ai/hooks/issues/564)) ([09ebb06](https://github.com/fayers-ai/hooks/commit/09ebb064e1b8f3f2f904797c7be64a752a13fc3f))
* update biome ([#599](https://github.com/fayers-ai/hooks/issues/599)) ([2c60c45](https://github.com/fayers-ai/hooks/commit/2c60c451d83fe92781d40e38aea826ce905d75d5))
* update biome ([#606](https://github.com/fayers-ai/hooks/issues/606)) ([a265ef6](https://github.com/fayers-ai/hooks/commit/a265ef61925d24ca8d0e87d9929cd476eae8324e))

## [0.17.0](https://github.com/fayers-ai/hooks/compare/v0.16.0...v0.17.0) (2026-12-11)


### Features

#### pi

* skip the start message on a warm fork's first prompt ([#542](https://github.com/fayers-ai/hooks/issues/542)) ([7bde3bb](https://github.com/fayers-ai/hooks/commit/7bde3bb59bd13848df1e566d420d446ad786176f))
* tell hooks whether the session is headless ([#554](https://github.com/fayers-ai/hooks/issues/554)) ([e28ca14](https://github.com/fayers-ai/hooks/commit/e28ca14eed8a81245017990da04b8543ef786106))

#### plugins

* let an entry point plugin replace a bundled one of the same name ([#544](https://github.com/fayers-ai/hooks/issues/544)) ([722e220](https://github.com/fayers-ai/hooks/commit/722e220b4f250b0b840aba6864c8435402a1aa3d))
* suggest a narrower path in the large-tree search block ([#553](https://github.com/fayers-ai/hooks/issues/553)) ([71e24b4](https://github.com/fayers-ai/hooks/commit/71e24b4bacd4c76e0f08d0eddd5c96152e4c39b2))


### Bug Fixes

#### build-guard

* run a filter that reads a build log from the same call with a note ([#556](https://github.com/fayers-ai/hooks/issues/556)) ([0577841](https://github.com/fayers-ai/hooks/commit/05778413d5801a57828a027538997445494e7944))

#### persistence

* stop repeating the error in the failure note ([#549](https://github.com/fayers-ai/hooks/issues/549)) ([f2f5dc9](https://github.com/fayers-ai/hooks/commit/f2f5dc938705facc764bcfa8d31ca955c6945492))

#### research

* show the pi main-session research trace without a new turn ([#555](https://github.com/fayers-ai/hooks/issues/555)) ([047f9b4](https://github.com/fayers-ai/hooks/commit/047f9b40a7c334d95a011baeaa8663f11457cfa2))

#### server

* use each request's TMPDIR for temp files ([#551](https://github.com/fayers-ai/hooks/issues/551)) ([7188b58](https://github.com/fayers-ai/hooks/commit/7188b584bd3e62716800f79dbf0f506d73422c6d))

#### skill-guard

* run a call that needs a skill part and attach its text ([#552](https://github.com/fayers-ai/hooks/issues/552)) ([d2a4bb2](https://github.com/fayers-ai/hooks/commit/d2a4bb2fc57fa9b35b3bea332ef77bcd279b164b))

## [0.16.0](https://github.com/fayers-ai/hooks/compare/v0.15.1...v0.16.0) (2026-12-10)


### Features

#### quality

* let a small fix grow an over-limit file ([#538](https://github.com/fayers-ai/hooks/issues/538)) ([e0c97d5](https://github.com/fayers-ai/hooks/commit/e0c97d5ff555dc2564b45841f2ffc4fe22313cce))
* suggest splitting a long file into several files or a module folder ([#536](https://github.com/fayers-ai/hooks/issues/536)) ([3e46c02](https://github.com/fayers-ai/hooks/commit/3e46c025ada754d6d49b0593ef08b37ffffdf0f8))

#### skill-guard

* read each command's skills from the installed skills manifest ([#524](https://github.com/fayers-ai/hooks/issues/524)) ([75a173e](https://github.com/fayers-ai/hooks/commit/75a173e8436e70a1008a2af8ab5777f251a0a69f))


### Bug Fixes

#### git

* compare with the remote's default branch, not main ([#531](https://github.com/fayers-ai/hooks/issues/531)) ([4b3a06c](https://github.com/fayers-ai/hooks/commit/4b3a06cfcbdfb550f9ba0dcb95e19a777cc17a1f))

#### pi

* skip tool_result hooks for a call main runs for a fork ([#534](https://github.com/fayers-ai/hooks/issues/534)) ([3fa8cdf](https://github.com/fayers-ai/hooks/commit/3fa8cdf51ed4a3ad1b4cb0c2f29c3ce8cf8c0345))

#### skill-guard

* block a command until its skill is read ([e55e494](https://github.com/fayers-ai/hooks/commit/e55e494a2f2955e04813a4f612323ea70e3a57fa))

#### state

* ignore stored keys that are no longer state fields ([#529](https://github.com/fayers-ai/hooks/issues/529)) ([e1e23df](https://github.com/fayers-ai/hooks/commit/e1e23df1b7d634132df546d81ba924c92727fec6))


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#541](https://github.com/fayers-ai/hooks/issues/541)) ([cd17189](https://github.com/fayers-ai/hooks/commit/cd171891bbd3c6557a5c6999a419bbf5be608ac6))

## [0.15.1](https://github.com/fayers-ai/hooks/compare/v0.15.0...v0.15.1) (2026-12-10)


### Bug Fixes

#### limits

* let a hook's long-running child lift the CPU time cap ([#519](https://github.com/fayers-ai/hooks/issues/519)) ([37a0bdc](https://github.com/fayers-ai/hooks/commit/37a0bdc00d68d5bac4e7f0ca8a0d351122889acb))

#### pi

* skip the git context and TIME notes in a warm pi fork ([#520](https://github.com/fayers-ai/hooks/issues/520)) ([5cf6e54](https://github.com/fayers-ai/hooks/commit/5cf6e549452ccf0ebe544691413a8c85569eace6))
* skip tool_call hooks for a call main runs for a fork ([#516](https://github.com/fayers-ai/hooks/issues/516)) ([f9a2258](https://github.com/fayers-ai/hooks/commit/f9a225878920c798ad87c24ece10cedcb1fa08b3))

#### plugins

* show an applies() error and keep listing the other plugins ([#517](https://github.com/fayers-ai/hooks/issues/517)) ([fe5585c](https://github.com/fayers-ai/hooks/commit/fe5585c8a6219d71e734c0376b6e63ed730bf9d2))

#### state

* bound the state file lock wait and shorten the lock hold ([#513](https://github.com/fayers-ai/hooks/issues/513)) ([de131d5](https://github.com/fayers-ai/hooks/commit/de131d57058eb223354fb6a277bbeccdd1fd9758))

## [0.15.0](https://github.com/fayers-ai/hooks/compare/v0.14.0...v0.15.0) (2026-12-09)


### Features

#### plugin

* skip a plugin whose applies() is false for the workspace ([#497](https://github.com/fayers-ai/hooks/issues/497)) ([58bccc3](https://github.com/fayers-ai/hooks/commit/58bccc3186913441cbfa7e823f067fd6a72c5c03))

#### skill-guard

* run a command that needs only a base skill and attach its text ([#502](https://github.com/fayers-ai/hooks/issues/502)) ([ad95ed2](https://github.com/fayers-ai/hooks/commit/ad95ed2b43585cee242c1559f04cce9e8ab65821))

#### telemetry

* store a Claude Code session's tool waits and token totals ([#491](https://github.com/fayers-ai/hooks/issues/491)) ([824045e](https://github.com/fayers-ai/hooks/commit/824045ed91271065da85b933cbd901e608e46901))

#### transcript

* read a session's custom entries ([#507](https://github.com/fayers-ai/hooks/issues/507)) ([17579d9](https://github.com/fayers-ai/hooks/commit/17579d99e871032d5fa1f40862ac8b2214fbbc11))


### Bug Fixes

#### build-redirect

* remove build log folders older than a day ([#511](https://github.com/fayers-ai/hooks/issues/511)) ([fc1170a](https://github.com/fayers-ai/hooks/commit/fc1170aa48ba356e8850c03dae210eeafeaba949))

#### pi

* block any tool call whose hook failed ([#509](https://github.com/fayers-ai/hooks/issues/509)) ([8d940b9](https://github.com/fayers-ai/hooks/commit/8d940b9f78731c49067eab70ce51d3bf928c38bf))

#### server

* reply with a failure naming the signal when a hook child is killed ([#489](https://github.com/fayers-ai/hooks/issues/489)) ([074b767](https://github.com/fayers-ai/hooks/commit/074b7678f552b75144594317e9443722fad05b10))
* start the hook server in its own systemd user scope ([#504](https://github.com/fayers-ai/hooks/issues/504)) ([6db7737](https://github.com/fayers-ai/hooks/commit/6db77370ce81f6f5659cb64b46d89f2e750544c0))


### Performance Improvements

#### state

* compare state entries as JSON text instead of deep-copying them ([#500](https://github.com/fayers-ai/hooks/issues/500)) ([f41b1da](https://github.com/fayers-ai/hooks/commit/f41b1da95dbcdbea83b52d8c9c3e4ce34512d383))
* shrink the plugin state files ([#505](https://github.com/fayers-ai/hooks/issues/505)) ([a639484](https://github.com/fayers-ai/hooks/commit/a639484d8d5769bf466a2fa26ffe537f388500ca))


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#492](https://github.com/fayers-ai/hooks/issues/492)) ([47d18f3](https://github.com/fayers-ai/hooks/commit/47d18f3834897d65654f442276eb2d012dd2686c))

## [0.14.0](https://github.com/fayers-ai/hooks/compare/v0.13.1...v0.14.0) (2026-12-08)


### Features

#### context

* tell a long Claude Code main session to compact ([#485](https://github.com/fayers-ai/hooks/issues/485)) ([434119d](https://github.com/fayers-ai/hooks/commit/434119dd7fc6d720acc7bd242347a4ec5723f516))


### Bug Fixes

#### guards

* list source dirs in the broad-search block and allow full reads of temp files ([#484](https://github.com/fayers-ai/hooks/issues/484)) ([7566997](https://github.com/fayers-ai/hooks/commit/756699706ac8e360ff54ce3401915d757e11444b))

#### nudges

* nudge for a title when a new session's transcript is not written yet ([#488](https://github.com/fayers-ai/hooks/issues/488)) ([0a912a2](https://github.com/fayers-ai/hooks/commit/0a912a267759be6d2e8257bc0864ac5e15539842))

#### pi

* read the server setting from config.toml ([#477](https://github.com/fayers-ai/hooks/issues/477)) ([b7ea65a](https://github.com/fayers-ai/hooks/commit/b7ea65ae49cfebd25d9dd1297a8de2bcf9a691be))

#### server

* restart the hook server when a plugin is installed ([#473](https://github.com/fayers-ai/hooks/issues/473)) ([fbd2267](https://github.com/fayers-ai/hooks/commit/fbd2267527ac2367dcd97dd96111f7dfedf6ce6f))
* warn when the hook server allows an event it did not answer ([#474](https://github.com/fayers-ai/hooks/issues/474)) ([181712f](https://github.com/fayers-ai/hooks/commit/181712fce0f2c0297bb3924d77550eb201275104))

## [0.13.1](https://github.com/fayers-ai/hooks/compare/v0.13.0...v0.13.1) (2026-12-07)


### Bug Fixes

#### quality

* measure an unstaged rename against its old path ([#470](https://github.com/fayers-ai/hooks/issues/470)) ([de58df8](https://github.com/fayers-ai/hooks/commit/de58df8602f0150a7f9fc49d4e2173cea0c81f5e))


### Performance Improvements

* cut random test failures and repeat merge group test runs ([#466](https://github.com/fayers-ai/hooks/issues/466)) ([d063607](https://github.com/fayers-ai/hooks/commit/d0636071ae2c94c70637a0c3319067766f4c55b7))

## [0.13.0](https://github.com/fayers-ai/hooks/compare/v0.12.1...v0.13.0) (2026-12-07)


### Features

* add a stable plugin_api module for external plugins ([#458](https://github.com/fayers-ai/hooks/issues/458)) ([#459](https://github.com/fayers-ai/hooks/issues/459)) ([2b54b00](https://github.com/fayers-ai/hooks/commit/2b54b000db28cb05d399b65ebe7f860c9fa537cd))

#### cli

* hide the agent-only retro-count and unlock commands from help ([#455](https://github.com/fayers-ai/hooks/issues/455)) ([7ffea86](https://github.com/fayers-ai/hooks/commit/7ffea86d4010579f11d48716f713c438930645ca))
* tidy the command line help ([#451](https://github.com/fayers-ai/hooks/issues/451)) ([bc824dd](https://github.com/fayers-ai/hooks/commit/bc824dd4327280053ef81f90f6a4f0ba29cadaea))


### Bug Fixes

#### fork-watch

* allow a --help watch piped to head or tail ([#461](https://github.com/fayers-ai/hooks/issues/461)) ([b0a13bc](https://github.com/fayers-ai/hooks/commit/b0a13bc3ac906dd05b145901b34273ccf1e2f44e))

#### hooks

* cache the console script name so a reinstall cannot block shell calls ([#449](https://github.com/fayers-ai/hooks/issues/449)) ([b944b1f](https://github.com/fayers-ai/hooks/commit/b944b1f6d74fea80fa29078f462429785c959da6))

#### persistence

* name the host tool and the exit line in the failure note ([#452](https://github.com/fayers-ai/hooks/issues/452)) ([83fd9d9](https://github.com/fayers-ai/hooks/commit/83fd9d98ad7ce7e2b63993b4002d56ab07d8d26b))

#### search-scope

* skip unresolved search paths and resolve globs to their matches ([#460](https://github.com/fayers-ai/hooks/issues/460)) ([7f67f55](https://github.com/fayers-ai/hooks/commit/7f67f5594986d0b733c72d13981828d09d893d4a))

#### skill-guard

* block a write command until its required skill is read ([#462](https://github.com/fayers-ai/hooks/issues/462)) ([69bd46b](https://github.com/fayers-ai/hooks/commit/69bd46bf2e1c86cc099e2c1c06856eb9af8deca2))


### Performance Improvements

#### just

* run tests in parallel on half the cores and drop coverage from the local run ([#456](https://github.com/fayers-ai/hooks/issues/456)) ([b04d6e6](https://github.com/fayers-ai/hooks/commit/b04d6e61bead19e239dbf73db5ca324b7ee1a35f))


### Miscellaneous Chores

#### deps

* lock file maintenance ([#454](https://github.com/fayers-ai/hooks/issues/454)) ([90b2824](https://github.com/fayers-ai/hooks/commit/90b28243530deec5b24d52d017bcb4da960f9466))

#### just

* exempt test files and let existing files grow 10% in the file-length check ([#457](https://github.com/fayers-ai/hooks/issues/457)) ([677d179](https://github.com/fayers-ai/hooks/commit/677d17957fe65a2ee37bd0dd38796b4ce4c2ae22))

## [0.12.1](https://github.com/fayers-ai/hooks/compare/v0.12.0...v0.12.1) (2026-12-06)


### Miscellaneous Chores

#### deps

* update all non-major dependencies ([#446](https://github.com/fayers-ai/hooks/issues/446)) ([3f32be4](https://github.com/fayers-ai/hooks/commit/3f32be414a5fd1fbf705eba41f2c9e74107591d4))

## [0.12.0](https://github.com/fayers-ai/hooks/compare/v0.11.0...v0.12.0) (2026-12-06)


### Features

* stop the hook server on uninstall ([#437](https://github.com/fayers-ai/hooks/issues/437)) ([f418191](https://github.com/fayers-ai/hooks/commit/f4181918a6f69255672aab3661f31ddfb01e92e2))

#### guards

* flag AI-tell words in edits, commit messages and replies ([#411](https://github.com/fayers-ai/hooks/issues/411)) ([3116811](https://github.com/fayers-ai/hooks/commit/3116811b53fb3e73902f7142a9116c22bf43fe8c))

#### nudges

* nudge an untitled session to set a title ([#407](https://github.com/fayers-ai/hooks/issues/407)) ([eebb4f0](https://github.com/fayers-ai/hooks/commit/eebb4f07d47c78f8fbe3bd58e8b636be28b12992))
* nudge the lead when every running subagent has stopped ([#410](https://github.com/fayers-ai/hooks/issues/410)) ([d199b39](https://github.com/fayers-ai/hooks/commit/d199b395231aff7d1f917f7e895f044dbb5b1383))
* nudge when a turn ends on a question without the ask tool ([#406](https://github.com/fayers-ai/hooks/issues/406)) ([7e29e3a](https://github.com/fayers-ai/hooks/commit/7e29e3ab7671aa9e083f03f04b8c3e5b1d65afc8))

#### pi

* send hook events to the hook server ([#439](https://github.com/fayers-ai/hooks/issues/439)) ([0e0e35a](https://github.com/fayers-ai/hooks/commit/0e0e35aa8e92515780fb75574a360542e233a8ec))

#### session-context

* list the other running agents at session start ([#404](https://github.com/fayers-ai/hooks/issues/404)) ([ce96fce](https://github.com/fayers-ai/hooks/commit/ce96fceff6ea8e3ee3b2271022dcad2a59455923))

#### state

* a teammate's Stop marks it finished and its next prompt revives it ([#424](https://github.com/fayers-ai/hooks/issues/424)) ([0e1a974](https://github.com/fayers-ai/hooks/commit/0e1a974616e00e9964fa147a42c849827107aecb))
* let a plugin state store opt out of context anchors ([#420](https://github.com/fayers-ai/hooks/issues/420)) ([3d7eff5](https://github.com/fayers-ai/hooks/commit/3d7eff58982ba5876334539b26722e358c88d51f))
* version the shared store and prune entries untouched for 30 days ([#425](https://github.com/fayers-ai/hooks/issues/425)) ([6bd0452](https://github.com/fayers-ai/hooks/commit/6bd04529a996ffcef75823af0efe2a9225b9813f))

#### tracking

* count a pi fork call as a fixed role code, not spawn_agent ([#405](https://github.com/fayers-ai/hooks/issues/405)) ([e494fa5](https://github.com/fayers-ai/hooks/commit/e494fa54baa1d5534fbaf84c3ffd4ab59e265143))


### Bug Fixes

#### background-watch

* allow # in a bounded watch target ([#391](https://github.com/fayers-ai/hooks/issues/391)) ([1ab8a18](https://github.com/fayers-ai/hooks/commit/1ab8a18a60e0231704301bd44a03b97959cd135e))

#### command-rules

* allow standalone cat, head and tail ([#413](https://github.com/fayers-ai/hooks/issues/413)) ([dc5a61e](https://github.com/fayers-ai/hooks/commit/dc5a61e2dfcd481db2e12a537f6bb78d04efe234))

#### commands

* check commands in lines bashlex cannot parse ([#397](https://github.com/fayers-ai/hooks/issues/397)) ([9bbd9ff](https://github.com/fayers-ai/hooks/commit/9bbd9ff67ae8b129efd3b7d012f32e6e36ebfc34))
* keep each command's name as typed ([#392](https://github.com/fayers-ai/hooks/issues/392)) ([6ae04a3](https://github.com/fayers-ai/hooks/commit/6ae04a3ec967c2f564240779b440f020b8f71312))

#### fork-watch

* block a fork's unbounded watch with how to wait instead of detaching it ([#409](https://github.com/fayers-ai/hooks/issues/409)) ([3cb1e97](https://github.com/fayers-ai/hooks/commit/3cb1e972443c711eb35801dd77bfb49d768af1da))

#### frontends

* read Kiro and Antigravity fields the nudges and edit guards missed ([#412](https://github.com/fayers-ai/hooks/issues/412)) ([c637826](https://github.com/fayers-ai/hooks/commit/c6378261af35756da6285ca8b28cafc9bed2a86c))

#### paths

* drop the old-path copy and platformdirs ([#396](https://github.com/fayers-ai/hooks/issues/396)) ([9f7e611](https://github.com/fayers-ai/hooks/commit/9f7e6116cedf5f87ae29a7c27016867a1782cb33))

#### payload

* read Claude Code Bash stdout as the PostToolUse result ([#408](https://github.com/fayers-ai/hooks/issues/408)) ([ea6c3b9](https://github.com/fayers-ai/hooks/commit/ea6c3b95b94a4b38495c0a179d64fd8e418b7ec8))

#### persistence

* name the failed tool and skip guard stops in the failure note ([#400](https://github.com/fayers-ai/hooks/issues/400)) ([bdf6f36](https://github.com/fayers-ai/hooks/commit/bdf6f36fdc0b01a9b523d1bab5433104ee461482))

#### pi

* stop a failed tool hook from passing a call silently ([#436](https://github.com/fayers-ai/hooks/issues/436)) ([2fc38b3](https://github.com/fayers-ai/hooks/commit/2fc38b3905cc2036d0de32c71e19b96b000221a0))

#### plugins

* block the call when a gate plugin raises ([#442](https://github.com/fayers-ai/hooks/issues/442)) ([bf71e29](https://github.com/fayers-ai/hooks/commit/bf71e2908875007fd2d930ffcb8de74c305525cc))
* let every plugin disable command past fail-closed blocks ([#443](https://github.com/fayers-ai/hooks/issues/443)) ([920eba1](https://github.com/fayers-ai/hooks/commit/920eba1a88cf411321a56a654aa9c98d25823303))

#### server

* give each install its own hook server socket ([#428](https://github.com/fayers-ai/hooks/issues/428)) ([a0fbf46](https://github.com/fayers-ai/hooks/commit/a0fbf46c046f8b01f2239f85f5bf1868e5b201f3))
* spawn the hook server in / so the cwd cannot shadow its imports ([#426](https://github.com/fayers-ai/hooks/issues/426)) ([282d511](https://github.com/fayers-ai/hooks/commit/282d511304120b464ef905be43b38703a4a9bb55))
* turn off core dumps for in-process hooks too ([#434](https://github.com/fayers-ai/hooks/issues/434)) ([fee8ba9](https://github.com/fayers-ai/hooks/commit/fee8ba98b4142bf4ea7cc55e7fe2fe74da0183d3))

#### state

* expire a live subagent that goes silent ([#417](https://github.com/fayers-ai/hooks/issues/417)) ([542309f](https://github.com/fayers-ai/hooks/commit/542309fd6e7d22aceaebd018e4fa55f03aa5c3b7))


### Performance Improvements

#### just

* run checks at low priority ([#415](https://github.com/fayers-ai/hooks/issues/415)) ([347bcb0](https://github.com/fayers-ai/hooks/commit/347bcb0c95f2360b8fc271b02d09875c18dd9836))


### Miscellaneous Chores

* add dead-code, duplicate-code and complexity checks ([#430](https://github.com/fayers-ai/hooks/issues/430)) ([30edac8](https://github.com/fayers-ai/hooks/commit/30edac8666b351e03acdbb433dbebe36263ea4e2))
* add more code-quality checks ([#432](https://github.com/fayers-ai/hooks/issues/432)) ([7224b2b](https://github.com/fayers-ai/hooks/commit/7224b2be2dc2717cc77d7da0b0e765d30889b5d1))

#### deps

* update all non-major dependencies ([#423](https://github.com/fayers-ai/hooks/issues/423)) ([6e65651](https://github.com/fayers-ai/hooks/commit/6e656518cfd68124cf7d70a8211ebe0eefe5b3ec))

## [0.11.0](https://github.com/fayers-ai/hooks/compare/v0.10.0...v0.11.0) (2026-12-04)


### Features

* export the settings schema and config path for llm-prompts settings ([#389](https://github.com/fayers-ai/hooks/issues/389)) ([2341cce](https://github.com/fayers-ai/hooks/commit/2341ccecf42cbb5d160033ead2f66f76af1c0f1a))
* say how to recover when a plugin or the hook fails at start ([#387](https://github.com/fayers-ai/hooks/issues/387)) ([a49ff0f](https://github.com/fayers-ai/hooks/commit/a49ff0f2770e6d0e5e056739eb0ce79510990390))

#### core

* pass the raw tool name to plugins ([#384](https://github.com/fayers-ai/hooks/issues/384)) ([c5b31c3](https://github.com/fayers-ai/hooks/commit/c5b31c3dbe06417d49c31e6fa5260e449e1e43e4))

#### pi

* render blocked agent_end hook messages as one muted line ([#360](https://github.com/fayers-ai/hooks/issues/360)) ([eb45fe1](https://github.com/fayers-ai/hooks/commit/eb45fe17000ef1737448410d46f785a2f577bd25))


### Bug Fixes

* keep a bounded or help watch in a fork's foreground ([#388](https://github.com/fayers-ai/hooks/issues/388)) ([5bb6262](https://github.com/fayers-ai/hooks/commit/5bb62620e717d77b2783ce542203d7b6981a8d2d))
* name the tool or command to use in block messages ([#358](https://github.com/fayers-ai/hooks/issues/358)) ([cbc877b](https://github.com/fayers-ai/hooks/commit/cbc877bb61c314429589b0dc7bfae8eee240fce7))

#### gate

* measure Claude MultiEdit edits ([#353](https://github.com/fayers-ai/hooks/issues/353)) ([d4c4b60](https://github.com/fayers-ai/hooks/commit/d4c4b60b626277c668c14e8fcba9f82268cdefe1))

#### pi

* map fork_resume to spawn_agent ([#382](https://github.com/fayers-ai/hooks/issues/382)) ([252797b](https://github.com/fayers-ai/hooks/commit/252797b12b80d3506ff315c662ff4648ae98d1b2))
* say compact_now, not hand off, in context and plan notices ([#350](https://github.com/fayers-ai/hooks/issues/350)) ([b165fbf](https://github.com/fayers-ai/hooks/commit/b165fbfe109bb2b95835b0a374f47fe6dcfbd90e))


### Miscellaneous Chores

* stop passing PROJECTS_TOKEN to the dependencies workflow ([#351](https://github.com/fayers-ai/hooks/issues/351)) ([a2d41e1](https://github.com/fayers-ai/hooks/commit/a2d41e171c3a696e054e660cf78a68f1e8c9289b))

#### deps

* update all non-major dependencies ([#377](https://github.com/fayers-ai/hooks/issues/377)) ([c8b8e15](https://github.com/fayers-ai/hooks/commit/c8b8e15c1e9e7158a7abef16405882e0e4a9665b))
* update all non-major dependencies ([#379](https://github.com/fayers-ai/hooks/issues/379)) ([bfb15cb](https://github.com/fayers-ai/hooks/commit/bfb15cb5cbeed08235d1cc370192585d9bddd019))

#### lint

* drop the stale git_context ruff ignore ([#378](https://github.com/fayers-ai/hooks/issues/378)) ([8a83f2a](https://github.com/fayers-ai/hooks/commit/8a83f2a459e49aa1c8a13ca72071d42ea9be3c20))

## [0.10.0](https://github.com/fayers-ai/hooks/compare/v0.9.0...v0.10.0) (2026-12-02)


### Features

* hide the CONTEXT STATUS note until action is needed ([#347](https://github.com/fayers-ai/hooks/issues/347)) ([0a4934f](https://github.com/fayers-ai/hooks/commit/0a4934f66156dba72ef4c7179c256a5e2253b2bf))
* move the remaining env settings into config.toml ([#345](https://github.com/fayers-ai/hooks/issues/345)) ([7a62166](https://github.com/fayers-ai/hooks/commit/7a62166e95633be8bd859832cb8782e2ded1c23f))
* read settings from config.toml via pydantic-settings ([#341](https://github.com/fayers-ai/hooks/issues/341)) ([7755b8f](https://github.com/fayers-ai/hooks/commit/7755b8fef1eeed46b2bc44992f73171fcd6bdb88))


### Bug Fixes

* keep the replaced text in the SEARCH part of Claude Code, Kiro and Antigravity edits ([#344](https://github.com/fayers-ai/hooks/issues/344)) ([e481116](https://github.com/fayers-ai/hooks/commit/e4811160f3a7a4942be9e465cddc7fb0a21f143f))
* limit the standalone echo check to top-level shell calls that print to the terminal ([#338](https://github.com/fayers-ai/hooks/issues/338)) ([164d7f3](https://github.com/fayers-ai/hooks/commit/164d7f3089bac37b4b9106b06b8d5ef5c71af6e3))
* reread the settings for each hook server request ([#343](https://github.com/fayers-ai/hooks/issues/343)) ([5f1e251](https://github.com/fayers-ai/hooks/commit/5f1e25163bd4545a69a371acd5a39844538950a1))

#### ci

* pass the org app secrets to release dispatch ([#363](https://github.com/fayers-ai/hooks/issues/363)) ([1802634](https://github.com/fayers-ai/hooks/commit/1802634ad3ad8e8e2829abcd47673e7fce4bf2c0))


### Miscellaneous Chores

* sync shared files from ci ([#348](https://github.com/fayers-ai/hooks/issues/348)) ([109fd97](https://github.com/fayers-ai/hooks/commit/109fd9728afc77297b4765668eeafe615afd9586))
* sync shared files from ci ([#354](https://github.com/fayers-ai/hooks/issues/354)) ([ce0f87d](https://github.com/fayers-ai/hooks/commit/ce0f87d461e7e77776520ec764da05a32ab56930))
* sync shared files from ci ([#361](https://github.com/fayers-ai/hooks/issues/361)) ([8c27fa9](https://github.com/fayers-ai/hooks/commit/8c27fa95436bbd63e1f7066a147707cc2b31fa75))
* sync shared files from ci ([#364](https://github.com/fayers-ai/hooks/issues/364)) ([686b1e3](https://github.com/fayers-ai/hooks/commit/686b1e3b91ffcfd2d2a0a4d4bdf29d94c3707ab0))
* sync shared files from llm-prompts-ci ([#339](https://github.com/fayers-ai/hooks/issues/339)) ([a982825](https://github.com/fayers-ai/hooks/commit/a982825ca5288c027c89e82a30870144a708564b))

#### deps

* update all non-major dependencies ([#337](https://github.com/fayers-ai/hooks/issues/337)) ([f8436d2](https://github.com/fayers-ai/hooks/commit/f8436d24932252806aa54c29f8548b52702048c2))

## [0.9.0](https://github.com/alexfayers/cline-hooks/compare/v0.8.0...v0.9.0) (2026-12-01)


### Features

* move the state folder to ~/.local/state ([#328](https://github.com/alexfayers/cline-hooks/issues/328)) ([c6c6792](https://github.com/alexfayers/cline-hooks/commit/c6c6792adc5a7b0d3aa944f8c46ec38a689bc280))
* read the server switch from config.toml ([#327](https://github.com/alexfayers/cline-hooks/issues/327)) ([036d24b](https://github.com/alexfayers/cline-hooks/commit/036d24bb3ff65366cf49210cdfb9aafaf5aff74e))
* report the paths each pi shell call changed to post-call plugins ([#312](https://github.com/alexfayers/cline-hooks/issues/312)) ([7fd244d](https://github.com/alexfayers/cline-hooks/commit/7fd244d3e0e450203e8c4f1c6ce729472380ea15))


### Bug Fixes

* check the TS bridge values against the Python protocol ([#323](https://github.com/alexfayers/cline-hooks/issues/323)) ([37076e7](https://github.com/alexfayers/cline-hooks/commit/37076e77d8fa54e3ace04114dea482c640119665))
* fall back to the state folder for the hook socket ([#326](https://github.com/alexfayers/cline-hooks/issues/326)) ([27510e7](https://github.com/alexfayers/cline-hooks/commit/27510e705a69d8c59770f79f3ca6d8cabff69bdf))
* make served hook calls behave like in-process calls ([#317](https://github.com/alexfayers/cline-hooks/issues/317)) ([3dac288](https://github.com/alexfayers/cline-hooks/commit/3dac288a3637f1059511d38fe42a82acc48a2ec7))


### Miscellaneous Chores

* sync shared files from llm-prompts-ci ([#313](https://github.com/alexfayers/cline-hooks/issues/313)) ([5c8194a](https://github.com/alexfayers/cline-hooks/commit/5c8194a092a45ce7ceb6b6c01699373910f9d678))
* sync shared files from llm-prompts-ci ([#318](https://github.com/alexfayers/cline-hooks/issues/318)) ([eb7f6a0](https://github.com/alexfayers/cline-hooks/commit/eb7f6a0738270d233437fa4788a9dabf361811eb))
* sync shared files from llm-prompts-ci ([#330](https://github.com/alexfayers/cline-hooks/issues/330)) ([e7319a0](https://github.com/alexfayers/cline-hooks/commit/e7319a047bc5ff561b7948f92bf1bf06b2af8e8d))
* sync shared files from llm-prompts-ci ([#332](https://github.com/alexfayers/cline-hooks/issues/332)) ([ad218f2](https://github.com/alexfayers/cline-hooks/commit/ad218f25bfad0165c601db4e8c98babd461fcf6c))

## [0.8.0](https://github.com/alexfayers/cline-hooks/compare/v0.7.1...v0.8.0) (2026-11-30)


### Features

* record per-session usage counts and add session_counts ([#283](https://github.com/alexfayers/cline-hooks/issues/283)) ([8b1c41b](https://github.com/alexfayers/cline-hooks/commit/8b1c41b02b3d9b3bd56f6cc4cae6ddec9c1f0b53))
* suggest checkpoint rewind before compacting in pi's exhausted-context note ([#284](https://github.com/alexfayers/cline-hooks/issues/284)) ([e6c0abe](https://github.com/alexfayers/cline-hooks/commit/e6c0abeefce2bcf06410efa217341cf0f9888f14))
* thin cline-hook client behind CLINE_HOOKS_SERVER ([#294](https://github.com/alexfayers/cline-hooks/issues/294)) ([a68a925](https://github.com/alexfayers/cline-hooks/commit/a68a9259758027e6527dc1440209a3efb8308a52))


### Bug Fixes

* **build-tools:** send the build-failure notice only for build commands ([#296](https://github.com/alexfayers/cline-hooks/issues/296)) ([db15371](https://github.com/alexfayers/cline-hooks/commit/db153716b907f2736887dcacd2dfcd3fdc47842f))
* show the build-failure notice when the build tool call fails ([#298](https://github.com/alexfayers/cline-hooks/issues/298)) ([a2350b6](https://github.com/alexfayers/cline-hooks/commit/a2350b6c308d69760c0ef13fd63420eaf17eb367))


### Miscellaneous Chores

* **deps:** lock file maintenance ([#303](https://github.com/alexfayers/cline-hooks/issues/303)) ([1ab212e](https://github.com/alexfayers/cline-hooks/commit/1ab212ec1f0c616c3cd58de6b25f5815e1899556))
* sync shared files from llm-prompts-ci ([#287](https://github.com/alexfayers/cline-hooks/issues/287)) ([03fef10](https://github.com/alexfayers/cline-hooks/commit/03fef1034ba2ead22b2918755d36266137ad2227))
* sync shared files from llm-prompts-ci ([#299](https://github.com/alexfayers/cline-hooks/issues/299)) ([d368b54](https://github.com/alexfayers/cline-hooks/commit/d368b5470f5c5be14d68264368c2d05dd05dd7ad))
* sync shared files from llm-prompts-ci ([#300](https://github.com/alexfayers/cline-hooks/issues/300)) ([a3c33ba](https://github.com/alexfayers/cline-hooks/commit/a3c33bac37b21752ce0a5b1db978443463fd4174))
* sync shared files from llm-prompts-ci ([#304](https://github.com/alexfayers/cline-hooks/issues/304)) ([084bcf7](https://github.com/alexfayers/cline-hooks/commit/084bcf7a51eeb4a42f8311f7e3df5c1f93c9ca23))
* sync shared files from llm-prompts-ci ([#306](https://github.com/alexfayers/cline-hooks/issues/306)) ([cf24c50](https://github.com/alexfayers/cline-hooks/commit/cf24c50fb96fb11ee6fbb9ebf98ce1b1cee137a4))
* sync shared files from llm-prompts-ci ([#307](https://github.com/alexfayers/cline-hooks/issues/307)) ([35d447d](https://github.com/alexfayers/cline-hooks/commit/35d447d797bb032ea2be4e6defebcfdec6358100))

## [0.7.1](https://github.com/alexfayers/cline-hooks/compare/v0.7.0...v0.7.1) (2026-11-29)


### Miscellaneous Chores

* **deps:** update all non-major dependencies ([#279](https://github.com/alexfayers/cline-hooks/issues/279)) ([f130dd0](https://github.com/alexfayers/cline-hooks/commit/f130dd0371fe9fa56d91612623202e2188861c29))
* **deps:** update all non-major dependencies ([#282](https://github.com/alexfayers/cline-hooks/issues/282)) ([34070d9](https://github.com/alexfayers/cline-hooks/commit/34070d9ee1d5f9f7c095b0f4f1e63d794f430c7c))
* **deps:** update all non-major dependencies ([#285](https://github.com/alexfayers/cline-hooks/issues/285)) ([c869ead](https://github.com/alexfayers/cline-hooks/commit/c869eadd341a7b6fe55724ef902543e146e2b4d9))

## [0.7.0](https://github.com/alexfayers/cline-hooks/compare/v0.6.0...v0.7.0) (2026-11-28)


### Features

* add a --version flag to cline-hook ([#276](https://github.com/alexfayers/cline-hooks/issues/276)) ([4f9b96a](https://github.com/alexfayers/cline-hooks/commit/4f9b96af3a17e7a34541ae1e4a4cc73a84132a40))
* add a plugins verb that disables or enables a plugin for every session ([#266](https://github.com/alexfayers/cline-hooks/issues/266)) ([ae88079](https://github.com/alexfayers/cline-hooks/commit/ae880795fbe1f553613cad52c313dce54102d370))
* add cline-hook serve ([#278](https://github.com/alexfayers/cline-hooks/issues/278)) ([464c461](https://github.com/alexfayers/cline-hooks/commit/464c4616198ffe63f24a61f3cb652ea537f500d3))
* block gh posts whose body holds a truncation marker ([#275](https://github.com/alexfayers/cline-hooks/issues/275)) ([ab1b5da](https://github.com/alexfayers/cline-hooks/commit/ab1b5da4a2f444c6c3037d96e4474366b457f354))
* exit non-zero from cline-hook plugins when a plugin fails to load ([#277](https://github.com/alexfayers/cline-hooks/issues/277)) ([9f88c49](https://github.com/alexfayers/cline-hooks/commit/9f88c49cebfe1b4e5254d7fd4a36c31a725ffa9e))


### Miscellaneous Chores

* **deps:** update all non-major dependencies ([#264](https://github.com/alexfayers/cline-hooks/issues/264)) ([6b3e54d](https://github.com/alexfayers/cline-hooks/commit/6b3e54d9320755714cc694b3ee54cd3b33534442))
* **deps:** update all non-major dependencies ([#267](https://github.com/alexfayers/cline-hooks/issues/267)) ([c37142a](https://github.com/alexfayers/cline-hooks/commit/c37142ac77913c5fd4fbf5e0e74582b8a66e74a6))

## [0.6.0](https://github.com/alexfayers/cline-hooks/compare/v0.5.0...v0.6.0) (2026-11-27)


### Features

* add an uninstall verb for every frontend that removes only cline-hooks' own entries ([#260](https://github.com/alexfayers/cline-hooks/issues/260)) ([afb0f62](https://github.com/alexfayers/cline-hooks/commit/afb0f620e3b4f6749fedf6088c33d041087b2d98))
* only enforce memory reminders once a memory server responds ([#263](https://github.com/alexfayers/cline-hooks/issues/263)) ([db05fab](https://github.com/alexfayers/cline-hooks/commit/db05fab8042918f8b390cb8315e403d8f5c238af))


### Bug Fixes

* delete context-anchor files not written for 7 days ([#262](https://github.com/alexfayers/cline-hooks/issues/262)) ([b0f6997](https://github.com/alexfayers/cline-hooks/commit/b0f6997129f60704eedf9dca8f5d492995759f8c))

## [0.5.0](https://github.com/alexfayers/cline-hooks/compare/v0.4.0...v0.5.0) (2026-11-26)


### Features

* drop pi hook state once a rewind, /tree or compaction removes its point from the context ([#256](https://github.com/alexfayers/cline-hooks/issues/256)) ([0d99c02](https://github.com/alexfayers/cline-hooks/commit/0d99c0228129f832953de791065432f4b5eeb1f7))
* keep state under the shared llm-prompts root, copied once from the old folder ([#254](https://github.com/alexfayers/cline-hooks/issues/254)) ([910a39a](https://github.com/alexfayers/cline-hooks/commit/910a39a3277c1c73b6d4cf31ed7cfddac790e5a8))
* report ahead/behind counts against the cached upstream in session-start git context ([#258](https://github.com/alexfayers/cline-hooks/issues/258)) ([92447ab](https://github.com/alexfayers/cline-hooks/commit/92447abdeeb39bd3335361cc0e95466413f04771))


### Bug Fixes

* cap hook memory by data segment instead of address space ([#259](https://github.com/alexfayers/cline-hooks/issues/259)) ([52cffc2](https://github.com/alexfayers/cline-hooks/commit/52cffc26740de14ef90e868e450481b63b976f4f))

## [0.4.0](https://github.com/alexfayers/cline-hooks/compare/v0.3.2...v0.4.0) (2026-11-26)


### Features

* block inline python and node scripts that parse JSON from stdin ([#253](https://github.com/alexfayers/cline-hooks/issues/253)) ([8da0348](https://github.com/alexfayers/cline-hooks/commit/8da03486e29726aa2f85c86259f48bcf20ac55ab))
* give an oversized recursive search the workspace as its path ([#246](https://github.com/alexfayers/cline-hooks/issues/246)) ([74264d2](https://github.com/alexfayers/cline-hooks/commit/74264d229930fe78af4de55d38d076b8dfafc815))
* give pi bash calls a default timeout ([#242](https://github.com/alexfayers/cline-hooks/issues/242)) ([82a28d6](https://github.com/alexfayers/cline-hooks/commit/82a28d62f00cb8e7f50f67cb31e7cf74efbee631))
* move a fork's foreground watch to the background ([#251](https://github.com/alexfayers/cline-hooks/issues/251)) ([1f5d370](https://github.com/alexfayers/cline-hooks/commit/1f5d370824bcad3897fa1f56a2a8137586de8cd0))
* redirect a filtered build's output to a log instead of blocking ([#247](https://github.com/alexfayers/cline-hooks/issues/247)) ([2897a0f](https://github.com/alexfayers/cline-hooks/commit/2897a0fe596586fcdf86a389b408dafbbe9a50e8))
* redirect a writer's edit in the primary checkout to its worktree ([#248](https://github.com/alexfayers/cline-hooks/issues/248)) ([5abcb4b](https://github.com/alexfayers/cline-hooks/commit/5abcb4bc7fc2a75b92a0e454c1e63a42bc07d6d6))
* run a call and add its skill text once instead of blocking ([#245](https://github.com/alexfayers/cline-hooks/issues/245)) ([92577f9](https://github.com/alexfayers/cline-hooks/commit/92577f90fa5a92153a7750b172b8f3928cb4681b))
* send the lead's test runs, debugging and large reads to a fork ([#252](https://github.com/alexfayers/cline-hooks/issues/252)) ([6efee69](https://github.com/alexfayers/cline-hooks/commit/6efee69e54624617501709f0287e3f19bceedc02))


### Bug Fixes

* let the delegation note allow a small fix inline ([#244](https://github.com/alexfayers/cline-hooks/issues/244)) ([952457b](https://github.com/alexfayers/cline-hooks/commit/952457b9476facbaaa1aaf03cc7b406f815a51ca))
* show a skill note once whether or not it has the reminder prefix ([#250](https://github.com/alexfayers/cline-hooks/issues/250)) ([9e82283](https://github.com/alexfayers/cline-hooks/commit/9e822837ce7329e0a0b9aeb9e1185e633381a7ca))


### Miscellaneous Chores

* sync shared files from llm-prompts-ci ([#230](https://github.com/alexfayers/cline-hooks/issues/230)) ([faa534d](https://github.com/alexfayers/cline-hooks/commit/faa534d7762ee5f84d2a3befe17d7d34d3793d4b))

## [0.3.2](https://github.com/alexfayers/cline-hooks/compare/v0.3.1...v0.3.2) (2026-11-25)


### Bug Fixes

* run hooks without a memory cap where macOS rejects it ([#226](https://github.com/alexfayers/cline-hooks/issues/226)) ([a083816](https://github.com/alexfayers/cline-hooks/commit/a08381688214fd6dad0e5d68b6d369477f2e0b53))


### Miscellaneous Chores

* **deps:** update all non-major dependencies ([#227](https://github.com/alexfayers/cline-hooks/issues/227)) ([419f743](https://github.com/alexfayers/cline-hooks/commit/419f7437153812f20a06029273dcf5703cc65e2f))

## [0.3.1](https://github.com/alexfayers/cline-hooks/compare/v0.3.0...v0.3.1) (2026-11-25)


### Bug Fixes

* cap hook memory, CPU time and run time ([#203](https://github.com/alexfayers/cline-hooks/issues/203)) ([43d19e8](https://github.com/alexfayers/cline-hooks/commit/43d19e8dbd8a1ddcc6d1c3c6b69fbe68d0caef3d))


### Performance Improvements

* **pi:** stream the transcript when finding the active branch ([#204](https://github.com/alexfayers/cline-hooks/issues/204)) ([a0daf35](https://github.com/alexfayers/cline-hooks/commit/a0daf35e382a884bab15753dc46554912b29a732))

## [0.3.0](https://github.com/alexfayers/cline-hooks/compare/v0.2.3...v0.3.0) (2026-11-24)


### Features

* add opencode 2.x frontend and bridge plugin ([#194](https://github.com/alexfayers/cline-hooks/issues/194)) ([2fcce78](https://github.com/alexfayers/cline-hooks/commit/2fcce78ecbebd8c8408353b87157448fb389aaec))


### Miscellaneous Chores

* **deps:** refresh fayers-configs source ([#223](https://github.com/alexfayers/cline-hooks/issues/223)) ([a86e916](https://github.com/alexfayers/cline-hooks/commit/a86e9168c6f4fac9325a948f6909c7d5f6219625))
* **deps:** update all non-major dependencies ([#219](https://github.com/alexfayers/cline-hooks/issues/219)) ([7d4c5d9](https://github.com/alexfayers/cline-hooks/commit/7d4c5d9177b888a409c9275f3c650e1cfa46307f))
* **deps:** update github actions ([#221](https://github.com/alexfayers/cline-hooks/issues/221)) ([09ad74e](https://github.com/alexfayers/cline-hooks/commit/09ad74ee1b22c2891d03a58d2f535f240e23e0eb))
* match the Biome schema to the locked version ([#222](https://github.com/alexfayers/cline-hooks/issues/222)) ([ce33e59](https://github.com/alexfayers/cline-hooks/commit/ce33e5963d9a27fe6dac69ae256d3dc0dca07eb4))

## [0.2.3](https://github.com/alexfayers/cline-hooks/compare/v0.2.2...v0.2.3) (2026-11-23)


### Miscellaneous Chores

* **deps:** lock file maintenance ([#214](https://github.com/alexfayers/cline-hooks/issues/214)) ([86341e9](https://github.com/alexfayers/cline-hooks/commit/86341e9dd3654336f06ecd9ddda0b5d5a55b72aa))

## [0.2.2](https://github.com/alexfayers/cline-hooks/compare/v0.2.1...v0.2.2) (2026-11-22)


### Miscellaneous Chores

* **deps:** update github actions ([#212](https://github.com/alexfayers/cline-hooks/issues/212)) ([3d28b99](https://github.com/alexfayers/cline-hooks/commit/3d28b9990f9fb9d45b9d849edf1cabd278c85ce5))

## [0.2.1](https://github.com/alexfayers/cline-hooks/compare/v0.2.0...v0.2.1) (2026-11-21)


### Performance Improvements

* **hooks:** read git context with plain git commands ([#205](https://github.com/alexfayers/cline-hooks/issues/205)) ([69a7893](https://github.com/alexfayers/cline-hooks/commit/69a7893f635137f07c7e19a4e1836e0534f69120))


### Miscellaneous Chores

* sync shared files from llm-prompts-ci ([#210](https://github.com/alexfayers/cline-hooks/issues/210)) ([625d44b](https://github.com/alexfayers/cline-hooks/commit/625d44bea71b0a609c43a17b8636ac959b21faa5))

## [0.2.0](https://github.com/alexfayers/cline-hooks/compare/v0.1.4...v0.2.0) (2026-11-20)


### Features

* ask subagents to request a replacement at 200k tokens ([#200](https://github.com/alexfayers/cline-hooks/issues/200)) ([8ce86ee](https://github.com/alexfayers/cline-hooks/commit/8ce86ee3012933f6431fe1cb36d169cb47027a80))

## [0.1.4](https://github.com/alexfayers/cline-hooks/compare/v0.1.3...v0.1.4) (2026-11-19)


### Bug Fixes

* set up logging only when the cline-hook command runs ([#198](https://github.com/alexfayers/cline-hooks/issues/198)) ([91497f7](https://github.com/alexfayers/cline-hooks/commit/91497f7f19242d293d1b3b4dbd40abd38759e29d))


### Miscellaneous Chores

* **deps:** update all non-major dependencies ([#199](https://github.com/alexfayers/cline-hooks/issues/199)) ([da04981](https://github.com/alexfayers/cline-hooks/commit/da049818cda9bce3e08ddeb748db8cebf32e081a))
* sync shared files from llm-prompts-ci ([#196](https://github.com/alexfayers/cline-hooks/issues/196)) ([6db2846](https://github.com/alexfayers/cline-hooks/commit/6db28468f4790500a5170e84eac977a2de5ebf65))

## [0.1.3](https://github.com/alexfayers/cline-hooks/compare/v0.1.2...v0.1.3) (2026-11-18)


### Bug Fixes

* **pi:** give forks their own identity so they keep the lead's skill reads ([#191](https://github.com/alexfayers/cline-hooks/issues/191)) ([8293e90](https://github.com/alexfayers/cline-hooks/commit/8293e90bdd8dc89c6951d078740c13f8b3d60e90))

## [0.1.2](https://github.com/alexfayers/cline-hooks/compare/v0.1.1...v0.1.2) (2026-11-17)


### Bug Fixes

* **pi:** send a pi-context writer's worktree as the hook cwd ([#187](https://github.com/alexfayers/cline-hooks/issues/187)) ([6b8c722](https://github.com/alexfayers/cline-hooks/commit/6b8c72271150d3703c3b0b05ed60cf2b5dac6915))


### Miscellaneous Chores

* **deps:** update all non-major dependencies ([#189](https://github.com/alexfayers/cline-hooks/issues/189)) ([fb77354](https://github.com/alexfayers/cline-hooks/commit/fb77354890b00d43dd3866a73de8d9b0adbd1632))
* sync shared files from llm-prompts-ci ([#188](https://github.com/alexfayers/cline-hooks/issues/188)) ([8c0d600](https://github.com/alexfayers/cline-hooks/commit/8c0d600b9369bf80b29ca292b230f67a041be8e1))

## [0.1.1](https://github.com/alexfayers/cline-hooks/compare/v0.1.0...v0.1.1) (2026-11-16)


### Miscellaneous Chores

* **deps:** lock file maintenance ([#185](https://github.com/alexfayers/cline-hooks/issues/185)) ([4b0edab](https://github.com/alexfayers/cline-hooks/commit/4b0edab341a66f91d38a4b12fbab784f62d432ef))
* **deps:** update all non-major dependencies ([#180](https://github.com/alexfayers/cline-hooks/issues/180)) ([d71fb45](https://github.com/alexfayers/cline-hooks/commit/d71fb459a31f48b4c731a790cf5225f3a9f90bb3))
* sync Copilot review rules from llm-prompts-ci ([#181](https://github.com/alexfayers/cline-hooks/issues/181)) ([250d69a](https://github.com/alexfayers/cline-hooks/commit/250d69a93125e857392e89774d4c548fb14055d6))
* sync shared files from llm-prompts-ci ([#182](https://github.com/alexfayers/cline-hooks/issues/182)) ([ad3488e](https://github.com/alexfayers/cline-hooks/commit/ad3488edb54e8e3fa5643c2d83dbd3baa4f2d665))
* sync shared files from llm-prompts-ci ([#184](https://github.com/alexfayers/cline-hooks/issues/184)) ([30d554f](https://github.com/alexfayers/cline-hooks/commit/30d554f44e0798074c31c7403697dfb8a1cc4194))
