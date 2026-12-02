# Changelog

English | [Français](CHANGELOG.fr.md)

All notable changes to this project are documented in this file.
Versions follow [Semantic Versioning](https://semver.org/): see [docs/technical/releasing.md](docs/technical/releasing.md).

## [1.5.0] - 2026-12-02

### Features

- backend: count round re-drops (#555)
- backend: game statistics in the results (#556)
- backend: round placements in the account data export (#558)
- backend: changes of mind, timings and re-drops in the seed data (#559)
- frontend: statistics tab on the results page (#560)

### Bug fixes

- frontend: explain a rate limit answered by the host (#548)

### Documentation

- describe the cloudflare rate limiting rule (#549)
- describe the postgresql hardening (#551)
- game statistics (#561)

### Chores

- run postgresql 17 locally and on ci, like production (#552)
- deps: bump the backend-minor-patch group in /backend with 2 updates (#553)
- deps: bump the frontend-minor-patch group in /frontend with 18 updates (#554)

## [1.4.0] - 2026-12-02

### Features

- backend: official templates owned by the site, with a lease to edit them (#506)
- seed: official templates, one of them featured (#507)
- frontend: create, edit, publish and feature official templates (#509)
- frontend: feature the TierList picks on the home and the public templates (#510)
- deploy: switch versions without closing the port (#513)
- backend: keep public templates as favorites (#516)
- frontend: favorite public templates and list them (#517)
- backend: copy public templates and credit their lineage (#520)
- frontend: copy public templates and show their lineage (#521)
- backend: hide the name of an ancestor removed by moderation (#532)
- backend: limit how many templates an account creates per hour (#533)
- frontend: neutral lineage label and template creation limit error (#535)
- backend: export the account data as a JSON file (#537)
- frontend: download my data from the settings panel (#538)

### Build & CI

- run the end-to-end tests in the official Playwright image (#505)
- start the SeaweedFS image named in compose.yaml in the end-to-end job (#512)
- add an e2e check that sums up the three browsers (#545)

### Documentation

- document the official templates and the TierList picks (#511)
- deploying without downtime (#514)
- favorites of public templates (#518)
- template copies and lineage (#522)
- lineage moderation and template creation limit (#536)
- account data export (#539)
- link the backlog issues from the todo list (#544)

### Chores

- deps: bump the backend-minor-patch group in /backend with 5 updates (#499)
- deps: bump the frontend-minor-patch group in /frontend with 13 updates (#500)
- deps: bump chrislusf/seaweedfs from 4.53 to 4.54 (#498)
- deps: bump react-i18next from 17.1.13 to 18.0.2 in /frontend (#501)
- deps: bump astral-sh/setup-uv from 10.3.3 to 10.4.0 (#526)
- deps: bump chrislusf/seaweedfs from 4.54 to 4.55 (#525)
- deps: bump the frontend-minor-patch group in /frontend with 13 updates (#528)
- deps: bump the backend-minor-patch group in /backend with 2 updates (#527)
- deps-dev: bump @testing-library/jest-dom from 7.0.1 to 8.0.0 in /frontend (#529)

## [1.3.0] - 2026-11-20

### Features

- backend: read the like states of a page of marketplace cards (#481)
- frontend: like public templates from the marketplace cards (#482)
- backend: list, restore and permanently delete deleted templates (#494)
- frontend: review, restore and permanently delete deleted templates (#495)

### Bug fixes

- backend: cache robots.txt and the sitemap for five minutes only (#502)

### Documentation

- document liking from the marketplace cards and the signed-in home preview (#483)
- agents: mock up every interface change and challenge it before coding (#493)
- document the deleted templates of the moderation area (#496)

## [1.2.1] - 2026-11-19

### Bug fixes

- backend: let crawlers read the api the pages render from (#486)

### Documentation

- explain why robots.txt no longer blocks the api (#487)

## [1.2.0] - 2026-11-18

### Features

- backend: report errors to sentry (#402)
- frontend: report errors to sentry (#404)
- backend: lighter room loads, image hiding by batches and server time (#417)
- backend: let the owner make a template public or private (#429)
- seed: make some seed templates public (#430)
- frontend: choose the visibility of a template in the editor (#431)
- backend: add template tags (#450)
- frontend: edit template tags (#451)
- backend: open public template pages (#454)
- frontend: public template page (#455)
- backend: write search engine tags, robots.txt and sitemap.xml (#459)
- frontend: name every page and add link preview images (#460)
- backend: start a room with a public template (#463)
- seed: start rooms on public templates of other accounts (#464)
- frontend: start a room from a public template page (#465)
- backend: like public templates (#468)
- backend: paginate my templates (#469)
- backend: list, search and sort the marketplace (#470)
- seed: like public templates (#471)
- frontend: like a public template (#472)
- frontend: load more of my templates (#473)
- frontend: browse public templates (#474)

### Bug fixes

- frontend: polish found while testing the app in a browser (#384)
- rooms: tell a viewer without a seat apart from an unknown room (#385)
- frontend: say at once that a room does not exist (#386)
- auth: answer 204 to a refresh without any session cookie (#389)
- frontend: keep the console quiet for expected answers (#390)
- frontend: keep one's own placement when a newer room event arrives first (#396)
- backend: fix room presence, abandoned games and departing accounts (#407)
- frontend: keep the room channel alive and fix two game dialog bugs (#408)
- frontend: fix template caches, session edge cases and stale errors (#411)
- backend: guard image upload size, report queue race and sentry leftovers (#414)
- frontend: count down on the server clock, hide images by batches, lighter cooldown (#418)
- frontend: fix small state bugs and three accessibility gaps (#424)
- frontend: hide the email banner once the email is confirmed elsewhere (#434)
- frontend: reset the server clock offset to exactly zero between tests (#448)

### Refactoring

- backend: clean up error factories, constants and service boundaries (#421)
- frontend: clean up the api layer and small components (#425)
- frontend: share the confirmation dialog, paged lists and board rows (#426)

### Build & CI

- docs-sync: treat the end-to-end tests as test files (#394)
- run the e2e tests on chromium, firefox and webkit (#398)
- pass the sentry settings to the pods and the bundle build (#403)

### Documentation

- describe the mcp servers of the claude code setup (#380)
- seed: name the banned seed accounts correctly (#383)
- rooms: describe room_not_joined on reading a room (#387)
- auth: describe the 204 of a refresh without session cookie (#391)
- todo: bring the manual steps up to date (#393)
- describe the end-to-end tests (#399)
- describe error monitoring with sentry (#405)
- describe abandoned game closing, departing accounts and ban sockets (#409)
- describe the template caches, codeless errors and session edge cases (#412)
- describe the image size guard and the sentry leftovers (#415)
- describe the server clock, hiding batches and lighter room loads (#419)
- list every error code in the backend readme (#422)
- describe the shared frontend components and the small fixes of batch 6 (#427)
- describe the template visibility (#432)
- keep only the readmes bilingual (#437)
- stop listing every test in the testing guide (#438)
- api: describe the routes and schemas in the openapi schema (#439)
- decide marketplace search, sort and pagination (#449)
- document template tags (#452)
- document the public template page (#456)
- document search engine indexing and link previews (#461)
- document starting a room with a public template (#466)
- document likes, my templates pages and the marketplace (#475)

### Tests

- frontend: add the playwright e2e setup and the account journey (#395)
- frontend: cover the editor, the live game and small screens end to end (#397)
- e2e: drop the dragged tier away from the edge of the tier list (#477)

### Chores

- claude: add the context7 and playwright mcp servers (#379)
- deps: bump astral-sh/setup-uv from 10.3.2 to 10.3.3 in the actions-minor-patch group (#371)
- deps: bump the backend-minor-patch group in /backend with 3 updates (#372)
- deps: bump the frontend-minor-patch group across 1 directory with 18 updates (#382)
- deps: bump the backend-minor-patch group in /backend with 3 updates (#441)
- deps: bump react-i18next from 17.1.12 to 17.1.13 in /frontend (#444)
- deps: bump the frontend-minor-patch group in /frontend with 10 updates (#442)
- deps: bump i18next from 26.7.1 to 27.1.0 in /frontend (#445)
- deps: bump chrislusf/seaweedfs from 4.50 to 4.53 (#440)
- claude: add a dependabot-review skill (#447)
- deps-dev: bump jsdom from 30.1.3 to 31.0.0 in /frontend (#443)

## [1.1.0] - 2026-11-03

### Features

- backend: add the super admin role and its authorization (#286)
- backend: add a command to grant or revoke the super admin role (#287)
- frontend: add the moderation area for super admins (#288)
- backend: record moderation actions in a log (#291)
- backend: list the moderation log for super admins (#292)
- frontend: show the moderation log (#293)
- backend: add a seed script with realistic test data (#297)
- backend: log each seed step and its progress (#301)
- backend: hide, unhide or delete an image as a super admin (#307)
- backend: seed hidden and deleted images (#308)
- frontend: show removed images (#309)
- backend: list the recent uploads for super admins (#312)
- backend: spread the seed uploads over 30 days (#313)
- frontend: review the recent uploads (#314)
- backend: hide, unhide or delete a template as a super admin (#317)
- backend: seed a hidden template (#318)
- frontend: show the templates hidden by moderation (#319)
- backend: review an account as a super admin (#322)
- backend: ban an account temporarily or permanently (#323)
- backend: seed banned accounts (#324)
- frontend: moderate an account from its page (#325)
- frontend: ban an account and explain it at sign-in (#326)
- backend: list the past bans of an account (#344)
- backend: seed an account with a lifted ban (#345)
- frontend: show the past bans on the account page (#346)
- backend: report content from an account or a browser (#349)
- backend: seed open reports (#350)
- frontend: report content from the results and the room (#351)
- backend: list and dismiss the open reports (#354)
- backend: remove a reported nickname or hide a game (#355)
- backend: seed closed reports and a hidden game (#356)
- frontend: handle the reports in the moderation area (#357)
- backend: read a template as a super admin (#361)
- frontend: show a template from the account page (#362)
- backend: show the owner the moderation decisions about their content (#365)
- frontend: show the owner the moderation decisions about their content (#366)

### Bug fixes

- backend: count nobody absent when absent votes are unchecked (#343)

### Performance

- backend: use what python 3.15 brings (lazy boto3, unpadded pkce) (#264)
- backend: seed staging with five times fewer queries (#304)

### Refactoring

- backend: remove the comments that repeat the code (#332)
- remove the comments that repeat the code in scripts and CI (#333)
- frontend: remove the comments that repeat the code (#335)
- backend: say in the code what the comments said (#338)
- frontend: say in the code what the comments said (#339)
- remove the last comments without proof (#341)

### Build & CI

- seed the staging database from a manual workflow (#298)
- docs: exclude claude code skills and agents from the docs sync (#374)

### Documentation

- put public content before blind mode in the roadmap (#265)
- product: design milestone 2 (stories, domain, lifecycles) (#266)
- document the le plateau visual identity (#281)
- product: redraw the milestone 1 screens on the visual identity (#282)
- record the wording validated on the milestone 2 mockups (#283)
- product: draw the milestone 2 screens on the visual identity (#284)
- agents: plan deliverables, split prs by layer and mark them ready (#285)
- document the super admin role (#289)
- document the moderation log (#294)
- document the seed data (#299)
- describe the seed progress logs (#302)
- explain the direct writes of the seed (#305)
- document the image moderation (#310)
- document the recent uploads review (#315)
- document the template moderation (#320)
- document the account moderation (#327)
- agents: write no comment by default (#331)
- correct the statements that contradict the code (#342)
- describe the past bans on the account page (#347)
- describe content reports (#352)
- describe the reports queue (#358)
- describe the template page of the moderation area (#363)
- describe the moderation decisions shown to the owner (#367)
- describe the shared claude code setup (#376)

### Tests

- backend: remove the comments that repeat the tests (#334)
- frontend: remove the comments that repeat the tests (#336)
- pin in tests what the comments said (#340)

### Chores

- claude: share claude code hooks, skills and subagents (#375)

## [1.0.1] - 2026-10-31

### Bug fixes

- frontend: give the test waits a timeout a busy machine can meet (#257)

### Build & CI

- speed up the ci, backend first (#249)
- backend: run the tests in parallel with pytest-xdist (#253)

### Documentation

- add the continuous integration guide (#258)

### Tests

- frontend: run the vitest files without isolation (#255)

### Chores

- backend: move to python 3.15, the python of the new pods (#260)

## [1.0.0] - 2026-10-30

### Features

- frontend: visual identity color tokens (#213)
- frontend: logo, favicon and display font (#214)
- new default tier colors (#215)
- frontend: tier board redesign (#216)
- frontend: home presentation and clearer states (#218)
- frontend: loading skeletons, cooldown stage and panel variants (#221)
- frontend: lucide icons (#222)
- frontend: drag preview on the boards (#227)
- frontend: three-column round layout (#228)
- frontend: cooldown side panel and move here (#229)
- votes of an item in the results (#230)
- frontend: results reveal (#231)
- frontend: terms of use, legal notice and content reports (#237)
- frontend: public home page (#239)
- frontend: shake the final cooldown in its last seconds (#244)
- frontend: add many image tiles at once (#245)

### Bug fixes

- i18n: replace franglais with plain french and english (#220)

### Refactoring

- frontend: ui consistency (#217)
- frontend: one page width for the app (#238)

### Documentation

- mark milestone 1 as done (#234)
- mark node 26 as lts (#243)

### Chores

- deps: bump astral-sh/setup-uv from 10.3.0 to 10.3.2 (#225)
- deps: bump the frontend-minor-patch group with 17 updates (#223)
- deps: bump pillow from 12.3.0 to 13.0.0 (#211)
- unblock the httpx2 and seaweedfs updates (#233)
- deps: bump the backend-minor-patch group with 6 updates (#226)
- deps: bump chrislusf/seaweedfs from 4.48 to 4.50 (#224)

## [0.6.1] - 2026-10-21

### Bug fixes

- deploy: refuse requests that reach the pod without the tunnel (#207)

## [0.6.0] - 2026-10-21

### Features

- rooms: cap rooms at 10 participants and lock arrivals during a game (#156)
- games: start a game with its snapshot and rounds (#164)
- games: place the current item with tier and position (#170)
- games: move rounds on with next, a timer or everyone placed (#171)
- frontend: game screen with the private board and the host controls (#172)
- games: play the final cooldown and end it with a timer or the admin (#175)
- frontend: cooldown screen with the final board, missed items and end now (#176)
- games: save the closed game with its frozen players (#177)
- rooms: close a room (#179)
- rooms: close inactive rooms automatically (#180)
- results: results api for a closed game (#182)
- frontend: results page with the absent votes toggle (#183)
- results: public results link (#184)
- games: play again in the same room (#186)
- history: history of the closed games of an account (#187)
- settings: settings panel in the navbar (#190)
- deploy: deploy to minestrator pods behind a cloudflare tunnel (#193)
- deploy: restart the pod through the minestrator panel api (#195)
- deploy: tell the minestrator panel when the pod is ready (#197)
- legal: privacy policy page (#203)

### Bug fixes

- games: address the audit of the game stack (#178)
- auth: hide private links once the session has ended (#189)
- images: upload tile images with the public-read acl (#199)

### Refactoring

- frontend: share the dialog shell and split the test tools (#169)
- backend: place shared types and helpers by responsibility (#166)
- api: build responses in presenters and share dependency aliases (#167)

### Documentation

- decide the hosting and the continuous deployment (#157)
- use tierlist-staging.ladwein.dev as the staging domain (#194)
- runbook of the staging setup and steps for production (#198)

### Tests

- games: cover coming back to one's seat and joining during a game (#174)

## [0.5.0] - 2026-10-16

### Features

- backend: add template crud api with default tiers (#107)
- frontend: add the my templates page with creation and deletion (#117)
- configure the tiers of a template (#118)
- edit the text tiles of a template (#119)
- decide and compute the game results (median ranking, absent votes) (#132)
- images: upload and compress tile images to s3 storage (#134)
- templates: attach images to tiles with an upload limit and cleanup (#135)
- frontend: upload and show tile images in the template editor (#137)
- templates: freeze a template snapshot when a game starts (#140)
- rooms: create rooms and configure their settings (#142)
- frontend: create a room and show its lobby (#143)
- rooms: join a room with an account (#144)
- rooms: join a room as a guest (#145)
- rooms: follow a room live with a websocket channel and presence (#147)
- rooms: remove or ban a participant from the room (#149)

### Bug fixes

- ci: stop label events from cancelling the docs check (#116)

### Refactoring

- backend: split user models and adopt model mixins (#115)

### Build & CI

- check bilingual docs and the testing guide stay in sync (#68)
- note that the release workflow is read from develop (#108)

### Documentation

- describe the product, game rules, permissions and roadmap (#69)
- split docs into product and technical folders (#70)
- product: design milestone 1 (stories, domain, lifecycles, flow, wireframes) (#73)
- decide the real-time transport for rooms (#122)
- decide the tile image upload, compression and storage (#129)
- point the game start to #91 instead of #90 (#141)

### Chores

- deps: bump sqlalchemy from 2.1.2 to 2.1.3 in /backend (#110)
- deps: bump the frontend-minor-patch group in /frontend with 7 updates (#111)
- deps-dev: bump @types/node from 24.19.0 to 26.6.4 in /frontend (#112)
- switch the node runtime to node 26 (#113)
- frontend: serve the vite dev server on 127.0.0.1 (#121)
- open the dev links in the browser when dev.sh starts (#131)
- deps: bump astral-sh/setup-uv from 10.2.0 to 10.3.0 (#150)
- deps: bump the backend-minor-patch group in /backend with 3 updates (#151)
- deps: bump the frontend-minor-patch group in /frontend with 12 updates (#152)

## [0.4.0] - 2026-10-04

### Features

- backend: reject access tokens issued before a logout or password reset (#56)
- frontend: show a not found page for unknown URLs (#61)
- frontend: catch rendering errors with an error boundary (#62)

### Bug fixes

- backend: handle concurrent first Google sign-ins (#54)
- backend: delete expired refresh tokens at sign-in (#55)
- frontend: redirect signed-in users away from sign-in pages (#60)

### Refactoring

- backend: name database constraints deterministically (#52)
- frontend: share the API error check (#58)
- frontend: share the auth page layout and error message (#59)

### Documentation

- todo: plan end-to-end tests with the tier list editor (#64)

### Tests

- backend: check that migrations match the models (#51)

### Chores

- remove the hello world demo (#57)
- frontend: lint accessibility with eslint-plugin-jsx-a11y-x (#63)
- frontend: detect unused exports, files and dependencies with knip (#65)

## [0.3.0] - 2026-10-03

### Features

- frontend: adopt tailwind css and shadcn/ui as the ui library (#41)
- frontend: add a dark mode (light / dark / system) (#42)
- backend: send transactional emails over smtp (#45)
- verify the email address with a link sent by email (#46)
- reset a forgotten password with a link sent by email (#48)

### Bug fixes

- backend: tolerate clock skew when verifying google id tokens (#39)

### Documentation

- add a french changelog kept up to date by the release script (#38)
- todo: remove the completed setup, checks and release sections (#40)
- todo: plan the design system once the tier list editor exists (#44)

## [0.2.0] - 2026-10-03

### Features

- auth: add account registration and email/password sign-in (#26)
- auth: let users delete their account (#27)
- auth: sign in with google (#29)
- api: return a stable error code with every error response (#31)
- frontend: translate the interface into english (i18n fr / en) (#32)

### Refactoring

- group constants, settings and exceptions (#30)

### Build & CI

- release: skip pnpm git checks when bumping the version (#35)

### Documentation

- agents: explain why automatic head branch deletion is disabled (#25)
- agents: allow merging a stack of prs with gh stack merge (#34)

## [0.1.0] - 2026-10-02

### Features

- backend: configure application logging (#5)
- frontend: fetch server data with TanStack Query and openapi-fetch (#10)
- backend: return every API error in a single JSON format (#12)
- backend: add a /health liveness probe independent of the database (#13)
- dev: start the database from the dev scripts (#14)

### Build & CI

- set up GitHub Actions, type checking, tests and Dependabot (#4)
- add a per-test report to the CI run summary (#7)
- generate frontend API types from the backend OpenAPI schema (#8)
- run the CI on every pull request, including stacked ones (#11)
- scan for secrets with gitleaks before each commit and on CI (#17)
- check commit messages with commitlint (#18)
- version releases with SemVer computed from conventional commits (#22)
- release: run git-cliff from the repository root (#23)

### Documentation

- agents: define merge strategy, English git messages and bilingual docs (#3)
- add testing guide (#6)
- agents: delete work branches once merged into develop (#9)
- add an architecture overview and close the starter roadmap (#19)
- list the Secrets job among the required CI checks (#20)
- remove the completed starter roadmap (#21)

### Chores

- initialise le monorepo TierList (backend FastAPI + frontend React)
- initialise le starter (Hello World, PostgreSQL, outillage) (#1)
- add an .editorconfig shared by every editor (#15)
- vscode: add debug configurations for FastAPI and Vitest (#16)
