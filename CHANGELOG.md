# Changelog

Fork-specific changes to OpenHop Repeater. Upstream changes are in upstream's history. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Releases are HydraHop versions (`MAJOR.MINOR.PATCH`), tagged `hydrahop-vX.Y.Z` across the core, repeater, web UI and hub repositories. Releases up to 19 Nov 2026 used date tags (`kesh-YYYY.MM.DD`).

## [Unreleased]

### Fixed

- **Messages sent from a companion go out without the random repeat hold-off.** A companion's DMs and channel posts (TXT_MSG, GRP_TXT, GRP_DATA) were held for the same random 0-5 x airtime x `tx_delay_factor` window used for repeating other nodes' packets (0-2 s for a typical message at factor 0.5). MeshCore firmware sends its own messages with no such delay; the window exists so neighbours repeating the same packet don't collide. They now go straight to listen-before-talk. Other local packets (ACKs, adverts, responses) keep the delay.
- **Companion apps no longer count one repeat several times.** Every radio on a network hears the same transmission, and a TX-group leg is heard by its sibling radio, so a virtual companion got the same raw RX frame (0x88) once per antenna. Apps count each 0x88 frame as a repeat, so "Heard 5 repeats" listed only 3 repeaters. Each companion now gets byte-identical frames once per 8 s; copies with a different path still count separately, as on a one-radio firmware companion.

### Changed

- **Core pin** moves to `523822e` (core branch `fix/companion-send-ack-on-queue`): companion apps get "sent" as soon as a message is queued instead of after it has been transmitted.

## [1.10.2] - 2026-11-30

### Fixed

- **The identity API no longer saves a companion or room server that the next start would refuse.** Creating or updating an identity whose one-byte key prefix clashed with another of the same class (for example two companions starting `F7`) was saved, failed to activate ("Restart required to activate"), and the next restart refused the whole config, so the repeater stayed down until the entry was removed by hand (happened on the Pi on 30 Nov). The API now runs the startup identity check on the changed config before saving and refuses the change with the reason; a key it generated itself is replaced with one whose prefix is free.

## [1.10.1] - 2026-11-30

### Fixed

- **Status requests no longer fail after about a day of uptime.** The reply packs MeshCore's `RepeaterStats`, whose duplicate counters are 16-bit, but HydraHop passed its unbounded counters. A bridge counts every copy a sibling radio hears as a flood duplicate (about 2,400 an hour on the Pi), so `n_flood_dups` passed 65535 roughly 30 hours after a restart, and from then on every status request raised in `struct.pack` and got no reply (meshwatch: "no status response" on BD6E from 27 Nov). Counters now wrap like the firmware's C integers and signal readings are clamped.
- **Traffic between a co-hosted companion and this node stays off the air.** A packet addressed by full public key to the repeater, a room server, or a companion the loopback reaches is now delivered locally without an RF transmission. Before, a companion polling its own repeater sent the login, the request and the replies over the air (about 1.7 s of airtime per status poll). Packets whose destination is only known by its one-byte hash are still transmitted.

### Changed

- **Core pin** moves to `18c96e0` (hydrahop-v1.10.1): failing request handlers are logged at ERROR with a traceback.

## [1.10.0] - 2026-11-26

### Added

- **Observers can publish the node's own transmissions.** A broker with `publish_tx: true` also receives every successful send (repeats, bridge crossings, adverts, companion traffic) as an MC2MQTT packet with `direction: "tx"`, one per radio that sent it, from that radio's observer feed and with the exact bytes sent. No SNR, RSSI, score or duration is published, so consumers that honour `direction` (CoreScope) never count it as a reception. Off by default; the web UI keeps the setting when brokers are saved.

## [1.9.0] - 2026-11-25

### Added

- **The bridge can join more than two networks.** `fabric.topology.networks` may name three or more networks, each with its own TX radio and frequency (for example Sac 909, Bay 910 and a remote SoCal 927 G3 reached over `modem_tcp`). Channel-bridge `mappings` still decide what crosses, per source and target radio, so nothing new crosses until it is mapped. Flood limits (`traffic_limits`) apply per direction, N×(N−1) directions in all. Needs core 5550cf9 (pinned). Two-network setups behave as before.

### Fixed

- **A channel mapped to two other networks now reaches both.** The echo ledger refused the second translated copy of one source packet ("Bridge duplicate or ledger full"), because the source was already reserved by the first crossing. A source may now cross once to each target network; repeats of the same crossing, our own sent copies heard back, and reservations written by older releases are still refused. Only possible with three or more networks.

## [1.8.1] - 2026-11-24

### Fixed

- **Companions no longer miss messages that another receiver heard first.** A companion set to listen on some of a network's radios (`receive_radio_ids: [g3910]`) lost every packet that a different radio of the same network heard first: the dispatcher drops the later, byte-identical copy as a duplicate, so the listed radio's copy never reached the companion. On the Pi the RAK receivers hear most direct traffic first (on 910, about 80% of direct messages over 24 h), so DMs, ACKs and login replies to such companions went missing. `receive_radio_ids` now covers every non-shadow radio of each listed radio's network, the same set `receive_network` gives; startup logs the radios added. Shadow radios are still heard only when listed.

## [1.8.0] - 2026-11-24

### Added

- **RF front-end controls for every radio, not only the default.** `/api/radio_frontend` takes `radio_id`, and the CLI takes an optional radio id: `get|set agc.reset.interval [radio_id]`, `radio.fem.rxgain`, `radio.fem.txgain` and `radio.rxgain`. Settings are saved in that radio's `radios[]` entry. Upstream PR openhop-dev/openhop_repeater#561 by agessaman. HydraHop difference: without a radio id, `agc.reset.interval` still falls back to the repeater-wide setting and HTTP AGC sync when the default radio has no frame AGC; with a radio id it answers `Error: unsupported`.

### Fixed

- **The node's own packets are no longer published to MQTT as receptions.** Packets this node or its companions (such as KeshBot) send carry no signal reading, and went to the brokers as `rx` at RSSI 0 and zero hops, which maps read as a 0 dBm direct reception. A packet is now published only if it has an RSSI or SNR reading. It is still stored and shown locally. About 0.3% of the Pi's packets (roughly 100 a day). Upstream PR openhop-dev/openhop_repeater#490 by obrint.

## [1.7.0] - 2026-11-24

### Added

- **Upstream OpenHop dev merged (7 Nov 2026).** Brings upstream's AGC reset, FEM gain and RX-boost control over the openHop Modem frame protocol (openhop_modem firmware v1.4.2 or later; `modem_tcp:`/`modem_usb:` `agc_reset_interval_seconds`, `fem_rx_gain`, `fem_tx_gain`, `rx_boosted_gain`), `/api/radio_frontend`, CLI `radio.fem.*` and `radio.rxgain`, companion message history, network and per-broker MQTT usage on System Stats, and upstream's DM ACK and login route fixes. Settings now also apply at startup, not only after a reconnect.

### Changed

- **`agc.reset.interval` uses the modem's own control when it has one.** If the default radio supports frame-protocol AGC, the CLI reads and sets it there and saves it under that radio's section. Otherwise (current G3 firmware) it keeps the repeater-wide setting and the HTTP AGC sync, as in 1.6.1. `repeater.agc_reset_interval` is also applied to every modem whose firmware supports frame AGC.
- **The web UI bundle records its source.** `repeater/web/html/frontend-build.json` lists the UI commit and every bundled file's SHA-256; `scripts/check_frontend_bundle.py` and the tests verify it.
- **Old web UI bundles are pruned.** Every UI rebuild kept all earlier hashed assets, so `repeater/web/html/assets` had grown to 657 files (56 MB) in each checkout and Pi release directory. `scripts/prune_web_assets.py` now keeps only the current build's assets and those of the two previous UI bundles (enough for a browser tab left open across an upgrade); this release drops 501 files (40.6 MB). A test checks that every asset the current `index.html` reaches is present.

## [1.6.1] - 2026-11-23

### Fixed

- **`agc.reset.interval` now reaches the radios.** The CLI setting (and `repeater.agc_reset_interval`) was saved and shown back, but no radio ever received it. It is now pushed to openHop Modem G2/G3 radios over their HTTP API (`POST /api/config`, `agc_reset_interval_sec`) for each `modem_tcp` radio with a `modem_tcp.http_password_file`; at startup, after a change and every 10 minutes, so a reset or reflashed modem is put back. `get agc.reset.interval` reports each radio's actual value, or `n/a` where the firmware has no AGC reset (USB modems). The password file must be owned by the service user with mode 0600; its contents never reach config, logs or the API.

## [1.6.0] - 2026-11-22

### Added

- **CRC errors that follow our own sends.** `/api/antenna_stats` gives each radio a `crc_after_sends` estimate: CRC errors per send, the share of the window's CRC errors that follow this node's sends on the radio's network, and the rate left over (`other_per_hour`). CRC errors and sends are counted per five-minute bucket (only buckets in which the radio was sampled) and fitted with a straight line. On the Pi about half of all CRC errors follow our own sends: most likely neighbours repeating what we just sent at the same moment, copies of a packet already sent, so nothing is lost.
- **Bundled web UI** rebuilt from UI bb55b23: Analytics → Antennas splits corrupted packets into those after our sends and those from other causes.

## [1.5.2] - 2026-11-22

### Changed

- **Quieter logs.** Packets the channel bridge deliberately does not forward ("Channel bridge has no allowed destination", "Channel bridge echo") are logged at debug, not warning: about 5,300 warnings a day on the Pi. Discovery responses are no longer offered to companions with no app connected (about 880 warnings a day). An update check that keeps failing the same way is logged once, then at debug until the result changes.
- **Large raw-RX log frames are skipped quietly.** A received packet too large for one companion frame is not sent as a raw-RX log (0x88), as firmware `logRxRaw()` does, without a warning each time. Messages to the companion are unaffected.

### Fixed

- **MQTT recovery was invisible.** After a logged disconnect or failed reconnect, the successful reconnect is now logged at INFO ("Reconnected to … after N attempt(s)"), so a broker outage no longer looks permanent in the log. Routine token-refresh reconnects stay at debug.

## [1.5.1] - 2026-11-21

### Changed

- **Bundled web UI** rebuilt from UI f757c55: HydraHop features in the menu, and the Dashboard card heading, are marked with a small fork icon instead of the letters "HH", which are a hate symbol.

## [1.5.0] - 2026-11-21

### Added

- **Bundled web UI** rebuilt from UI 594567e: a HydraHop status card on the Dashboard, warnings for retired one-byte antenna codes (Dashboard, Analytics → Antennas, Crossing diagnostics) and HydraHop markers with new-feature dots in the menu.
- **Why a one-byte code was retired.** `tx_identity_aliases` and `/api/bridge_diagnostics` give `retired_reasons` per retired code (which relay, how many hops away), so the web UI can show it.

## [1.4.2] - 2026-11-21

### Fixed

- **One-byte codes were retired by relays far away.** Adverts flood in from across the state, so on the Pi three of four codes were retired at startup by repeaters 5 to 9 hops away. Only a repeater or room heard within 2 hops now retires a code: anything further cannot hear packets addressed to this node. The startup check reads hop counts from stored advert packets.

## [1.4.1] - 2026-11-21

### Added

- **One-byte antenna identity codes.** `tx_identity_experiment.one_byte` gives chosen transmitters a hand-picked 1-byte code (and an optional crossing code), so 1-byte floods, most traffic on a busy mesh, are tagged and counted in `/api/relay_stats`. A code is retired as soon as a repeater or room advertising that byte is heard, live or in the last 30 days of stored adverts. See [docs/tx-identities.md](docs/tx-identities.md#one-byte-codes).

### Fixed

- **`/api/relay_stats` could credit the wrong copy** when an older hop in the path shared a code's bytes; it now matches the newest hop, which is the one this node added.
- **`/api/relay_stats` returned a stray `codes` field** for a radio none of whose copies carried a distinct code yet. Only the documented fields are returned.

## [1.4.0] - 2026-11-20

### Added

- **Which copy did neighbours relay?** `GET /api/relay_stats` matches the relays this node hears back against the identity code on each copy of a double-sent packet, per neighbour, radio and send position (first or second). Needs per-radio identity codes; identical copies are counted as untagged. See [docs/fork/bridge-api.md](docs/fork/bridge-api.md).
- **Random double-TX order.** `fabric.topology.tx_group_orders: {primary: random}` shuffles which radio sends first for every send, so the relay comparison is fair. Default `fixed`. Saving a single transmitter clears it.
- **Bundled web UI** rebuilt from UI 131f94e (Antennas: which copy neighbours relayed).

### Changed

- Core pinned to `hydrahop-v1.4.0` (63bad05).

## [1.3.3] - 2026-11-20

### Added

- **Pause between double-TX sends.** `fabric.topology.tx_group_gaps_ms` (per TX group, `[min, max]` ms) waits a random time before the second radio sends, instead of keying up the instant the first finishes, when neighbours are rebroadcasting the first copy. The pause is outside the TX lock. Default is no pause. See [docs/ordered-dual-tx.md](docs/ordered-dual-tx.md#pause-between-the-two-sends).

### Fixed

- **A shadow radio could be configured as a TX-group transmitter.** Shadow radios are receive-only; the topology now refuses them in `tx_groups` and the send path checks again. The web UI no longer offers them as a second transmitter. `receiver` radios can still be backup transmitters.

### Changed

- Core pinned to `hydrahop-v1.3.3` (fe35c0a).

## [1.3.2] - 2026-11-20

### Fixed

- **Double-TX radios showed zero transmit airtime.** A TX group (e.g. `g3910`+`rak910`) stored only its primary radio in `packets.tx_radio_ids`, so the dashboard's airtime chart, per-radio packet rates and MQTT `tx_radio_ids` never counted the group's other radio. Every successful leg is now listed. Rows stored before this fix keep the old attribution (the per-leg `packet_egress` rows were always correct).

## [1.3.1] - 2026-11-20

### Fixed

- **Antenna signal comparison measured relays, not antennas.** `signal_gaps` now compares only the same RF frame (same packet, same relay, within 1 s) and reports how many `frames` it is based on; previously two different relays of one packet counted as "heard by both" and their best readings were compared. Coverage (`heard_by`) still counts distinct packets.
- **Bridge echoes skewed antenna figures.** Receptions of neighbours repeating a packet this node bridged are now left out of coverage, signal averages and upstream counts, and counted separately as `bridge_echoes`.
- **Antenna roles could claim a radio transmits when it does not.** Each radio now reports `transmits` (`all`, `crossings` or null) from the running topology, `recorded` (false for shadow radios, whose receptions are not stored) and `has_data`, so "no data" is distinguishable from zero.
- **Bridge antenna codes came from today's settings, not the air.** `radio_pairs[].antenna_code` is now read from the stored sent bytes; `antenna_codes[]` lists up to three with counts and `node_code` gives this node's own code.
- **An unreadable history looked like no bridge traffic.** `/api/bridge_stats` now returns an error instead of an empty report when the database read fails.
- **Installs could get different core code for the same version.** `openhop_core` is pinned to an exact commit instead of the moving `kesh/bridge` branch, in the dependencies and the `hardware` extra.
- **Bundled web UI** rebuilt from UI 5195f3b (truthful Antennas and Bridge pages).

### Changed

- Core pinned to `hydrahop-v1.3.1` (09edf94).

## [1.3.0] - 2026-11-20

### Added

- **Antenna statistics API.** `GET /api/antenna_stats` compares the antennas on each network from stored history: which antennas heard each packet, packets only one antenna heard, average signal difference, noise floor, CRC errors, upstream repeaters heard (and only heard by one antenna), and sends with channel-busy holds. Drives the web UI's new Antennas page.
- **Antennas page in the bundled web UI** (Analytics → Antennas), rebuilt from UI 2e489f9.

## [1.2.0] - 2026-11-20

### Added

- **Bridge statistics API.** `GET /api/bridge_stats` reports packets bridged in each direction, local repeats, why heard packets were not sent, and sends per antenna pair, from stored packet history. Drives the web UI's new Bridge page.
- **Bridge page in the bundled web UI** (Analytics → Bridge), rebuilt from UI a8b3efb.

## [1.1.0] - 2026-11-19

### Added

- **Alias names in MQTT status.** Each observer status message lists the antenna aliases as `hop_aliases` (`key`, `label`, e.g. `BD6E g3910→rak910`), so a map can name alias hops automatically. The SacMesh CoreScope fork reads it from trusted observers.

## [1.0.3] - 2026-11-19

### Changed

- No changes. Tagged so all four repositories share the HydraHop version.

## [1.0.2] - 2026-11-19

### Fixed

- **MQTT observers report relayed copies.** Each logical observer published a packet only the first time it was heard, so copies relayed by other repeaters (same packet, different path) were dropped. CoreScope counted roughly a third as many observations as a Heltec observer at the same site, and lost the paths showing which repeaters the site can hear. Each distinct wire image (packet plus path) is now reported once. Identical copies heard by both ears of a pair (G3 and RAK) still collapse to one report.

### Changed

- **Docs:** examples and diagrams use the radio IDs `g3909` and `g3910` (formerly `host-rf` and `bay`), matching `rak909` and `rak910`.

## [1.0.1] - 2026-11-19

### Changed

- **Docs:** TX group examples use the radio id `rak910` (the production RAK was renamed from `rak910-shadow`; it is an active receiver, not a shadow).

## [1.0.0] - 2026-11-19

### Fixed

- **Victron VE.Direct sensor** always reads at least once before checking its deadline. If opening the port took longer than the read deadline (a busy host), a frame already waiting was discarded and the reading failed. This also made a CI test fail at random.

### Changed

- **Versioning**: releases are now HydraHop semantic versions tagged `hydrahop-vX.Y.Z`; this is HydraHop 1.0.0. Date tags (`kesh-YYYY.MM.DD`) stay as history.
- **Observer `firmware_version`** reads `HydraHop <version>` instead of `OpenHop <version>`, so the fork's version isn't mistaken for an upstream release.
- **Links** point at the renamed hub, `kesh33w/hydrahop`.
- **Observer label**: MQTT status now reports `client_version` as `💧🍴 OpenHop HydraHop v<version>` and `model` as `OpenHop HydraHop`, replacing `quad-radio-bridge`. The fork is named HydraHop; README and CONTRIBUTING titles follow.

## [kesh-2026.11.19] - 2026-11-19

### Changed

- **README and CONTRIBUTING** point feedback and bug reports at the hub's issues, the single place for all four repositories.
- **Docs:** `docs/tx-identities.md` describes the web UI setting for switching modes and records that the unused key file was removed from the Pi.

## [kesh-2026.11.18.2] - 2026-11-19

### Added

- **Bundled web UI** rebuilt from openHop_RepeaterUI `1e88667`, adding the Antenna identities control.
- **Antenna identity setting**: `GET /api/antenna_identities` and `POST /api/update_antenna_identities` stage Off, Transmitting-antenna or Receiving + transmitting codes for restart. Off keeps the section, so routes learned through aliases still resolve.

## [kesh-2026.11.18.1] - 2026-11-18

### Changed

- **Bundled web UI** rebuilt from openHop_RepeaterUI `358d8ab`. It now includes the Bridge control center, which the Pi has served unmerged since 2026-11-17, and the Radio names editor. The `kesh-2026.11.18` UI lacked both, so upgrading to that release would have removed them from the live dashboard.

## [kesh-2026.11.18] - 2026-11-18

This is the first tagged fork release. It covers everything since the fork's upstream base, `openhop-dev/openhop_repeater` `dev` at `72266e2` (2026-10-27). Feature details: [docs/fork/README.md](docs/fork/README.md).

### Added

- **Channel translation bridge** (`channel_bridge`):
  - authenticated, directional channel mappings with write-only keys;
  - a durable echo ledger;
  - native queueing and airtime accounting for crossings;
  - explicit home radios for origins and companions.
- **Protocol transit**: explicit-path DM and ACK crossing (`direct_routes`), plus opt-in discovery, repeater administration and TRACE transit with distinct peer routing.
- **Bridge safeguards**:
  - per-direction flood budgets and pending limits;
  - live, saved pause;
  - per-channel and per-direction enable switches;
  - per-type overrides (`packet_types`).
- **Sender markers** (`text_prefix`) on translated messages, safe for UTF-8 and for messages that have already crossed.
- **Network topology** (`fabric.topology`):
  - two logical networks, each with one designated transmitter;
  - `receiver` and `shadow` radios;
  - per-network duplicate suppression and companion inputs;
  - logical MQTT observer streams.
- **Ordered dual TX** (`fabric.topology.tx_groups`) with per-leg results, plus the `/api/tx_groups` and `/api/update_tx_group` endpoints.
- **Bridged-only dual TX** (`fabric.topology.tx_group_scopes: {<primary>: crossings}`): only packets bridged from the other network use both transmitters. Ordinary local repeats keep a single send. This has a selector in Bridge settings.
- **Antenna identities** (`tx_identity_experiment`):
  - flood-hop aliases naming the receiving and transmitting antennas (`rx_tx`, the default) or only the transmitting antenna (`tx`);
  - an alias table in the bridge diagnostics and the web UI.
- **Per-radio CAD**:
  - acknowledged on/off control (`/api/set_cad_enabled`, CLI `get cad` and `set cad`);
  - calibration per physical radio.
- **Observability**:
  - per-radio MQTT observer identities and counters;
  - per-radio RF receive age;
  - independent reception evidence from allowlisted observers;
  - `/api/bridge_diagnostics`.
- **Internet Link (iLink) integration** for the kesh-openhop-bridge sidecar, with bounded status and controls in the Bridge API.
- **Bot RF receipts**: an authenticated Unix socket for a local bot's raw RF fallback.
- Fork documentation: the README, a feature reference, the API reference, the upstream sync guide, CONTRIBUTING and SECURITY.
- CI that runs upstream's full pre-commit gate on pushes to `kesh/bridge` and on pull requests.

### Changed

- **Discovery, guest and admin replies** go back out on the radio the request arrived on.
- **The main bridge identity** advertises on both radio sides.
- **TX outcomes** keep their reason, and suppressed duplicates are excluded from failure metrics.
- **CAD failures:** when a modem's CAD check fails or times out, the packet is now sent anyway, as upstream does (in openhop_core).
- **Topology without `fabric.tx_mode`** now repeats on the network a packet arrived on (`sticky`). An explicit `default` logs a warning.
- **Dependencies:**
  - the package depends on `kesh33w/openhop_core@kesh/bridge`;
  - the dev extra includes the build backend.
- **Fork code** now passes upstream's ruff, format and bandit gate.

### Fixed

- **Config saving:**
  - Saves were blocked when `identity_key` differed from `identity_file`, after a backup restore, or with line-wrapped key files.
  - CAD edits are now staged under the config lock, so live sections are never replaced.
- **Duplicates and echoes:**
  - The repeater's own packets heard back on another network were flooded again.
  - A re-flooded crossing was forwarded back to its source network (in core).
- **Message loss:**
  - The bridge deadline dropped the repeater's own messages that the airtime limit had delayed.
  - A one-way channel mapping let opaque copies cross in the reverse direction.
- **TRACE:** setting `packet_types.trace` alone had no effect.
- **Internet Link:**
  - Saves blocked the radio loop.
  - A hung runtime change left controls pending until restart.
  - `private_island.enabled: "false"` started the service.
- **Bot receipt server:**
  - Shutdown hung for 5 s while a bot was connected.
  - An unauthenticated client could hold the only session slot.
- **MQTT and stats:**
  - The reception subscriber now pins the paho callback API and reloads a rotated password.
  - Stats failed on installs without the hardware extra.
- **Antenna identities** (the experiment deployed on 2026-11-18):
  - Invalid config no longer stops the repeater.
  - 1-byte paths are never tagged or rewritten.
- **Tests:** the suite now passes from a clean checkout, without machine-specific paths or the `private_link` sidecar.

### Security

- Channel keys are never returned by any endpoint, including config export with secrets.
- Bot receipts compare their HMAC in constant time and fail closed. Secret files are opened with `O_NOFOLLOW` and owner/mode checks.

[Unreleased]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.8.0...kesh/bridge
[1.8.0]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.7.0...hydrahop-v1.8.0
[1.7.0]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.6.1...hydrahop-v1.7.0
[1.6.1]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.6.0...hydrahop-v1.6.1
[1.6.0]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.5.2...hydrahop-v1.6.0
[1.5.2]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.5.1...hydrahop-v1.5.2
[1.5.1]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.5.0...hydrahop-v1.5.1
[1.5.0]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.4.2...hydrahop-v1.5.0
[1.4.2]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.4.1...hydrahop-v1.4.2
[1.4.1]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.4.0...hydrahop-v1.4.1
[1.4.0]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.3.3...hydrahop-v1.4.0
[1.3.3]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.3.2...hydrahop-v1.3.3
[1.3.2]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.3.1...hydrahop-v1.3.2
[1.3.1]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.3.0...hydrahop-v1.3.1
[1.3.0]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.2.0...hydrahop-v1.3.0
[1.2.0]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.1.0...hydrahop-v1.2.0
[1.1.0]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.0.3...hydrahop-v1.1.0
[1.0.3]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.0.2...hydrahop-v1.0.3
[1.0.2]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.0.1...hydrahop-v1.0.2
[1.0.1]: https://github.com/kesh33w/openhop_repeater/compare/hydrahop-v1.0.0...hydrahop-v1.0.1
[1.0.0]: https://github.com/kesh33w/openhop_repeater/compare/kesh-2026.11.19...hydrahop-v1.0.0
[kesh-2026.11.19]: https://github.com/kesh33w/openhop_repeater/compare/kesh-2026.11.18.2...kesh-2026.11.19
[kesh-2026.11.18.2]: https://github.com/kesh33w/openhop_repeater/compare/kesh-2026.11.18.1...kesh-2026.11.18.2
[kesh-2026.11.18.1]: https://github.com/kesh33w/openhop_repeater/compare/kesh-2026.11.18...kesh-2026.11.18.1
[kesh-2026.11.18]: https://github.com/kesh33w/openhop_repeater/compare/72266e2...kesh-2026.11.18
