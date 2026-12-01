# CHANGELOG (English)

User-visible changes. Versions follow [SemVer](https://semver.org/).
Versions before 4.19.2 are documented in the Chinese [CHANGELOG.md](CHANGELOG.md).

## 4.32.11 · 2026-12-01 · Bedtime doze-overridden, chatter text stuck on the old theme, unpriced counter inflated

- **Still dozing past 23:00 instead of going to bed (client idle timer)**: the old logic was
  "3 minutes idle → unconditionally `setPose('doze')`", and that branch ran *before* the night check,
  so between 23:00 and 06:00 the pose that should be `sleep` was forced back to `doze` — asleep, then yanked
  awake. Worse, the effect deps were only `[seq, special]`, so the closure's `pose` was frozen at the mount
  frame and no "already in the target pose" check could ever work. Now there is a single 60 s gate: the target
  pose is computed from Beijing time, an already-correct pose returns early (no pointless `setState` every
  5 s), a `sleep` at night is never demoted to `doze`, and `pose` is in the deps.
- **Chatter bubbles kept the previous theme's colors (client chatter timer)**: `[cfg.chatter, cfg.idle,
  showSpecial, playSfx]` was missing `isLight`, so after switching to the light panel the closure still used
  the dark palette and printed warm-white text (1.35:1 on a cream bubble — effectively invisible). With
  `isLight` added, a theme switch repaints the next line correctly.
- **"Unpriced / free" counters inflated (host billing aggregation)**: `agg.unpriced = (agg.unpriced || 0) + 1`
  accumulated per event, but streaming usage fires several times inside one turn, so a single turn counted as N.
  The list showed one row while the header said "N unpriced turns". These are now 0/1 flags
  (`agg.unpriced = 1` / `agg.free = 1`) — which is what the fields always meant.

## 4.32.10 · 2026-11-30 · Four bugs you only find by clicking: last queue item, no landing mid-flight, search crashing on "unpriced", refresh stampede

- **The last queue item was never shown**: `advance()` collapsed on `next > len - 1`, so an n-item queue
  could only reach `queue[n-2]` — item n never appeared, ever. Now `next > len`: n+1 clicks walk the whole
  queue and the n+2nd collapses.
- **Clicking mid-flight did not land**: `onPointerDown` / `onClick` were missing `flying` and `stopFlight`
  in their deps, so the closure kept reading the pre-flight `false`; clicking during a flight just advanced
  the queue. With the deps fixed, one click after the 900 ms take-off guard lands immediately.
- **Ledger search crashed on any "unpriced" row**: third-party turns carry `amount: null`, and the search
  string did `t.amount.toFixed(2)` → TypeError, so `/xjj/usage.json?q=` returned `{ok:false}` and the whole
  detail list went blank. `null` now renders as the words "未计价": search works again, and typing
  "未计价" finds exactly those turns.
- **Refresh stamped on the balance API**: panel polling plus a manual refresh each hit the balance endpoint
  on their own (8 s timeout) and slowed each other down. They now share a single `inflight` promise.
- **Tests**: `test-routes` gains 6 assertions for "third-party turn + `q=` search" (the exact crash path;
  red on the old code); new `npm run test:web` (`verify/click_flow.py`) drives a real browser to prove the
  last queue item is reachable and a click mid-flight lands. Both were verified red against the 4.32.9 build.

## 4.32.9 · 2026-11-29 · Reconciliation is official-only on both sides; historical daily rows get their split backfilled

- **Problem**: the "+/- difference" line was computed across two different bases — our archived `daily` rows
  only carry a grand total (third-party money included), and the DSH cost ledger also records workbuddy /
  tencent-hub route costs at its own price table. Neither side was official-only.
- **Fix**:
  - `readLedger`: for legacy `daily` rows without `usedOfficial`, derive it from `byModel` — keys carrying
    `" @route"` count as third-party, the rest as official; the state is rewritten once, only when it changed.
  - `readCostMeter`: sum only `byProviderModel` entries whose provider starts with `deepseek`; third-party
    routes stay out of the reconciliation. Rows without the breakdown fall back to the whole-day `cost`.
- **Effect**: the 25-day total difference goes from −72.67 to −30.17 (DSH official 524.15 vs ours 493.99),
  and the worst days become 11-03 +9.22 / 11-06 −4.84 / 10-31 −3.18.

## 4.32.8 · 2026-11-29 · Per-turn ledger rows become the same card + green bar

- The per-turn list used to be packed text rows (time / model / amount). Each turn is now a
  `.xjj-model` card: header reads "date time · model" with the amount on the right (third-party
  turns say "unpriced"), and a green gradient bar below scaled to the largest turn on screen.
- The scroll container stays `.xjj-list` (max-height 170px); rows live in a `.xjj-turns` stack.
  The old `.xjj-item / -t / -m / -v` styles have no references left and were removed.

## 4.32.7 · 2026-11-29 · "By session" block now uses the same card + green bar as the model rows

- The session block used to be a plain two-column text list, visually unrelated to the model bars above.
  It now reuses `.xjj-model`: a card container, one row per session with "name + ¥amount · N turns",
  and a green gradient bar whose width is proportional to the largest session in the list.
  The old `.xjj-sess / -n / -v` text styles are removed.
- The divider styling retired with it (no more underlines separating sessions).

## 4.32.6 · 2026-11-29 · Never price third-party platforms: amounts are DSH official only, all ≈ removed

- **Rule (owner's call)**: we only hold DSH's official price table; other platforms' prices are unknown,
  so a third-party turn records tokens only, carries **no amount**, and is labelled "unpriced".
  No `≈` converted figures anywhere in the UI.
- Host: third-party turns no longer enter `todayUsed`, model groups or per-session amounts;
  `usage.json` items expose `amount: null` for them.
- Frontend: the data page drops the "DSH balance / third-party equivalent" rows; ledger rows, the
  bubble's "last turn" and the per-turn cost bubble show "unpriced" for third-party routes; the
  sub-line now reads "third-party route, no DSH balance charge".
- Tests: §7 asserts third-party turns stay out of `todayUsed`, are counted as unpriced and stay out of
  model groups; §16 rewritten around the unpriced caliber; §9 compares unpriced as a delta;
  mutant M19 now mutates "third-party priced again".

## 4.32.5 · 2026-11-29 · Every ledger statistic switches to the official-only figure

- **Rule (owner's call)**: every spending number in the ledger counts only money actually deducted
  from the DSH balance at official prices; other platforms' prices are never included. Balance and
  spending sync with the official account only.
- Host `usageView` / `computeState.history` / `reconcileView`: range totals, model bars, per-session
  amounts, month-to-date, the 7-day bars and the DSH reconciliation now read the official amount
  (`usedOfficial`, falling back to `used` for daily rows archived by older versions).
- Cross-day archiving now stores `usedOfficial` / `usedEquiv`, so every past day can be read on the
  official basis; today's figure uses the live split values.
- Models that only ran on third-party routes drop out of the model bars (official amount is 0);
  per-turn rows keep the `≈` marker so the third-party spend is still traceable.

## 4.32.4 · 2026-11-29 · Dividers between "by session" rows in the ledger tab

- Each row of the ledger tab's "by session" block now has a soft divider (`--xjj-divider-soft`),
  4px breathing room above and below, and no line under the last row — parallel sessions no
  longer blur into one block.

## 4.32.3 · 2026-11-29 · Data page "today used" switches to the official-only figure

- **Rule (owner's call)**: every "used/spent" statistic counts only money actually deducted from the
  DSH balance at official prices; other platforms' prices are never included. Balance and spending
  sync with the official account only.
- The data page's "today used" row now reads `todayUsedOfficial` (¥0.00 on a fully third-party day);
  the per-turn average under "turns today" and the bubble `{avg}` var follow the same figure.
- The official/equiv split rows and per-turn `≈` markers stay, so the difference is still traceable;
  the `todayUsed` grand total and reconciliation are unchanged.

## 4.32.2 · 2026-11-29 · Bubble "today" now shows only real DSH balance deductions

- **Rule (owner's call)**: the bubble's "today" = money actually deducted from the DSH balance at
  official prices (`todayUsedOfficial`). Third-party routes spend another platform's credits and are
  excluded from the bubble — a fully third-party day reads ¥0.00. Equivalent amounts remain visible
  in the data page split rows and per-turn details; the `todayUsed` grand total and reconciliation are unchanged.
- Custom `{today}` / `{todayRaw}` formats follow the official-only value too.

## 4.32.1 · 2026-11-29 · Fix split fields polluted by historical turns + bubble "today" line now follows the split

- **Symptom**: the bubble's "today ¥17.29" looked like a real DSH balance deduction while every turn today
  ran on third-party routes (equivalent amounts); the data page's official/equiv rows read 81.29 / 34.95 —
  far more than spent today. An early backfill revision summed the whole 90-day turn history into both
  fields and persisted the dirty values; the old gate (re-derive only when both fields are missing) never fired.
- **Fix**:
  - Host: widen the self-heal gate — re-derive from today's turns when either split field is missing
    or the two no longer add up to `todayUsed`.
  - Frontend: the bubble's "today" line follows the split — third-party only shows `≈equiv`; both shows
    `official + ≈equiv`; official-only keeps the plain total. Custom `{today}` / `{todayRaw}` modules included.
  - Tests: §16 adds dirty-split self-heal assertions; the baseline is taken after readLedger's self-heal.

## 4.32.0 · 2026-11-29 · "Spent today" split: real DSH balance deductions vs third-party credit equivalents

- **Symptom**: the ledger's last charge read ¥8.95, but that turn ran on WorkBuddy — it spent WorkBuddy
  credits while the DSH balance never moved. The UI made it look like your own money was going out.
- **Fix (Option 1, grand total unchanged)**:
  - Host: ledger turns already stored `provider`; it is now surfaced on `lastTurn`, `/xjj/turn.json` and
    `/xjj/usage.json` items, and "spent today" is split into `todayUsedOfficial` (official route — a real
    DSH balance deduction) + `todayUsedEquiv` (third-party routes priced at official rates — an equivalent
    amount paid in another platform's credits). `todayUsed` keeps its meaning, so reconciliation vs the
    DSH cost ledger is unaffected.
  - Old ledgers without the split fields are back-filled once from today's turns by `provider`; turns with
    no `provider` at all (older still) all count as official — same semantics as before the upgrade, no guessing.
  - Frontend: the data page shows two extra rows under "Spent today" ("· DSH balance spent" / "· Third-party
    equivalent ≈"); "Last charge" renders third-party turns as `≈¥8.95 @workbuddy`; the per-turn bubble adds
    a line "Spends workbuddy credits — not your DSH balance"; ledger item rows carry the `@route` tail.
- **Acceptance**: `test-billing.mjs` section 16 — a workbuddy turn only feeds equiv, an official turn only
  feeds official, the two sum to the total, `turn.json`/`state.json`/`usage.json` all carry provider, and the
  old-ledger back-fill derives correctly.

## 4.31.2 · 2026-11-20 · The talisman icon shrinks so it stops dwarfing the figure

- **Symptom**: the talisman above the head read as bigger than the character — the figure looked small,
  the icon looked large, and the whole thing felt off.
- **Measured**: inside the widget the figure's head (hair included) is a median **38px** wide
  (32-49px; poses with a raised arm read wider because the arm enters the head band). The icon used a
  58px box times `TALISMAN_FIT` (0.85-1.25), giving a median visible edge of **52px, up to 72px** —
  37% wider than the head, and 55% of the ~95px shoulder width.
- **Cause**: `TALISMAN_FIT` was calibrated for "ink coverage 0.323 at 28px", which balances the 22 icons
  **against each other**; the 58px **box base** was never calibrated against the figure, so the 28px
  picker scale was simply carried over to the widget at full size.
- **Fix**: one dimension only — the `.xjj-tal` box goes 58px -> **42px** (median visible 52px -> 37px,
  level with the head width) with every `TALISMAN_FIT` value left untouched. The hit area stays 64x64 so
  it remains easy to click, and the icon now sits flush to the button's bottom edge (`align-items:flex-end`
  plus 3px bottom padding) so its lower edge lands exactly where it did before — the 9px gap to the head
  and the geometry gate assertions are unchanged.
- **Result**: median icon edge 37px against a 38px head, i.e. about 1.0; the largest icons
  (sword case / flute / vase / tassel) drop from 72px to 52px.

## 4.31.1 · 2026-11-20 · The white robe is no longer a head taller than the ink one

- **Symptom**: switching to the white robe made the figure clearly taller — its head touched the widget's
  top edge, and the talisman icon and bubble drifted out of place with it.
- **Cause**: the sprite is `height:100%` inside the 270px root, with the width following each image's own
  aspect ratio. The ink set was cropped with 41/520 = 7.9% empty space above the figure (content height
  ratio 0.919), while the white set was cropped tight to the pixels (ratio 1.000). Under one CSS rule the
  white figure therefore rendered 270px tall against the ink figure's 248.7px: **the white robe was scaled
  up 8.6%, 21.3px taller**, and two things followed it — the click area (`src/hitboxes.json` is measured
  from the ink set, so white was 8% narrow) and the talisman/bubble lift (`gearLift()` reads the ink set's
  8% top margin, while white had none).
- **Fix**: only the 22 standing white poses got transparent padding above the figure (520 -> 566px; the
  artwork is shifted down, feet stay put, no scaling or resampling), so each pose's content ratio matches
  its ink counterpart (0.842-0.919). The 24 sword-dance frames already fill their canvases in both sets and
  are untouched; `idle` already matched and is untouched too.
- **Result**: standing-pose height difference 21.3px -> **0.7px (0.3%)**, width within 2% (compound
  differences such as `ledger` aside); click-area error down from 8% to under 2%. Asset size +12%
  (about +190 KB across the white set), still fully inlined, no network calls.
- Tool: `tools/pad_white_top.py` (`--dry-run` to preview, `--apply` to write; targets come from the ink
  set per pose).

## 4.31.0 · 2026-11-20 · The About panel gains a community-group QR code

- The bottom of the About panel used to show the donation code alone; it is now **two columns side by side**:
  WeChat donation code on the left, the QQ plugin group code on the right (group 1136802758).
- The group code was cropped out of the group-card screenshot: the source is 303×430 (avatar, title and a
  footer line included), so the code body was located by the dense blue dot-matrix region
  (x 29–276 / y 116–363), padded with a 10px quiet zone on each side, squared up and exported as a
  480×480 webp (`assets/about/group-qr.webp`, 27 KB), inlined by `build.py`'s `__GROUP_QR__` placeholder —
  no network request, same as every other asset.
- Each column takes half the width (capped at 186px) and shrinks on narrow screens without overflowing the
  420px panel.
- Chinese and English stay in sync: the group number and both captions are in `src/i18n/en.json`.

## 4.30.0 · 2026-11-20 · The ledger now knows who spent the money: by session, plus this month

- **Gap**: the Sorceress plugin's billing page has "By session" and "This month", while the Jianxian ledger
  only had today / last 7 days / all time — you could not tell which conversation burned the most, nor see
  a monthly total.
- **Root cause**: each turn record stored `ts / turn / amount / tokens / model` and **no session id or
  session name**, so turns could not be grouped by conversation; months had to be added up by hand.
- **Changes**:
  1. turn records now carry `sid` (session id) and `name` (the title from `session/title`; at most 200 kept,
     oldest evicted);
  2. `usageView()` returns `bySession` (sorted by amount, with turns / tokens / last seen), `months`
     (six consecutive months, missing months filled with 0) and `monthUsed` / `monthTurns`;
  3. the ledger page gained a "This month …" line and the top six sessions (hover for tokens).
- **How to read it**: turn records written before 4.29.0 have no `sid` and are grouped as "unattributed" —
  no guessing which conversation they belonged to; the same goes for turns already rolled into `daily`, so
  "By session" only covers the 90 days / 500 records still in the ledger.
- Guards: `test-billing` 42 → 50 assertions (session id, session name, per-session amount/turns, six
  consecutive months, this month includes today); `test-teeth` gained M24 (turns drop the session) and
  M25 (this month misses today).

## 4.29.0 · 2026-11-19 · The ledger recognises renamed models, and reconciles against the DSH cost ledger

- **Symptom**: 11-08 and 11-09 were recorded as ¥0.00 although 110 and 39 turns really ran; DSH's own
  cost ledger shows 11.76 and 1.50 (USD) for those two days.
- **Root cause**: the same model under a different name could not be priced — the workbuddy entry point
  reports flash as `deepseek-v4.1-flash`, and those 8 turns / 141M tokens were all marked "未计价".
  Checked against the price list: 0.15 / 0.6 / 0.003 (USD, off-peak) recomputes 11-08 to 6.34 versus
  DSH's 6.33 — same tier as official flash, the same model under another name.
- **Three changes**:
  1. `canonicalModel()` now normalises before pricing: strips the entry prefix (`deepseek/xxx`), strips
     snapshot suffixes (`-1017` / `-0813` / `-2024-07-18`), then consults the alias table;
     `deepseek-v4.1-flash` and `deepseek-v41-flash` were added to `MODEL_ALIASES`.
  2. **Free-tier models are tracked separately**: `hy4free` / `hy4flash-free` return a zero price and are
     tagged `free`, so they no longer inflate `todayUnpriced` — that number is reserved for models whose
     price is genuinely unknown, and mixing them hides whether the books are leaking. Detail rows carry
     `free: 1`, `lastTurn` carries it too, and it survives a restart.
  3. New `GET /xjj/reconcile.json`: reads DSH's cost ledger
     (`$DSH_HOME/storages/cost-meter/ledger.json`, where `cost` is USD and is converted with
     `exchangeRate`), returns the per-day "Jianxian − DSH" gap plus the three worst days; the ledger page
     ends with one "Reconcile vs DSH" line. When that ledger is absent it shows "DSH cost ledger not
     found" (`ok:false`, no throw) and nothing else is affected.
- **Backfill**: `tools/backfill.mjs` gained `--merge` — it only fills days that are missing or stuck at 0,
  never touching a day that already has a positive figure (a full overwrite would replace well-computed
  history with whatever the surviving session logs still cover). 11-08 (¥0 → ¥43.76) and 11-09
  (¥0 → ¥24.07) were restored; the other 32 days were left alone. The book was backed up as
  `.xjj-state.json.bak-before-recalc-*` before writing.
- **How to read it**: reconcile looks for **jumps**, not equality — Jianxian prices at official list
  price while DSH prices at each gateway's contract price, so the two never match to the cent
  (measured over 25 days: Jianxian ¥624.40 vs DSH ¥697.07; 11-08 short, 11-09 over).
- Guards: `test-billing` 31 → 42 assertions (3 normalisation, 3 free-tier, 5 reconcile); `test-routes`
  gained "reconcile is registered" and the route list is now 9; `test-teeth` gained M21 (snapshot suffix
  not stripped), M22 (free tier counted as unpriced) and M23 (reconcile skips the exchange rate), with
  the M6 / M8 anchors moved to the new code.

## 4.28.0 · 2026-11-14 · The ledger now reconciles with the DSH "total spent": third-party routes are no longer kept out of the books

- **Symptom**: the panel's "All time" showed ¥566.30 while DSH showed ¥624.87 — ¥58.57 short.
- **Three root causes**:
  1. `priceFor()` used `OFFICIAL_PROVIDERS` as a pricing gate, so the same `deepseek-flash` /
     `deepseek-v4-pro` served through a third-party gateway (Workbuddy, modlens, …) was marked
     "未计价" — tokens recorded, money dropped (¥45.11 in total; 11-04 alone: plugin ¥20.25 vs ¥65.66);
  2. `compaction/summary` — the summarisation call made during compaction — was never handled,
     dropping 16 real calls worth ¥1.07;
  3. the earlier days' `daily` rows came from a one-off backfill whose basis differed from the live
     accumulator (10-20 / 10-22 / 10-23 / 10-29 / 11-01 were about ¥11 short together).
- **Fix**: the provider list is now a label, not a gate — one price table whatever the entry point,
  and the per-model breakdown appends ` @route` so you can tell which entry a charge came through;
  `handleSessionEvent()` also accepts `compaction/summary` (same four token fields);
  `tools/backfill.mjs` was rewritten to recompute and rewrite `daily` on the same basis, and the two
  missing days (11-08 / 11-09, all free-tier traffic worth ¥0) are filled in.
- **Caveat**: the estimate still uses the official price table; a third-party route's real contract
  price may differ. That is why the route is printed per row — read the row, not just the total, when
  you only care about what the official account was actually billed.
- Guards: `test-billing` 28 → 31 assertions (route pricing, `@route` grouping, compaction charge);
  `test-teeth` gains M19 (third-party route gated out again) and M20 (compaction charge dropped),
  and M8 moved to the price-table gate.

## 4.27.8 · 2026-11-12 · Ledger history no longer vanishes: the missing "last 7 days / all time" money is back

- **An empty `daily` wipes out the whole history**: the "Last 7 days" and "All time" totals only read
  `daily` (the per-day rollup). In the observed case `daily` was `{}`, so both pages showed today only —
  11-10 (¥7.22) and 11-11 (¥25.34) disappeared together.
- **Per-turn entries were discarded on day change**: `readLedger()` cleared `turns` when the date rolled
  over and pushed nothing to the archive, so "All time" had no detail beyond today either, despite the
  documented 90-day window.
- Three changes:
  1. day change no longer clears the entries; the 90-day / 500-entry trim and `pushArchive` in
     `finalizeTurn` own that;
  2. when a day change is detected, any day present in the entries but missing from `daily` is restored
     from those entries (self-healing);
  3. `usageView` resolves each day as "daily first, entries as fallback", and builds the date axis from
     daily ∪ entry days ∪ today.
- **"Last 7 days" now means seven consecutive calendar days**: the old code took "the last six days that
  have records", so a gap pulled earlier dates in (spanning 9 days in practice). A day with no spending now
  shows 0 and the axis stays consecutive.
- The history was backfilled from session logs (official route only, same price table, same peak/off-peak
  rules) for 25 days (10-16 ~ 11-11); the original file was copied to `.xjj-state.json.bak-before-daily-backfill-*`.
- Guards: four new assertions in `test-routes.mjs` (rollup on day change / entries must survive / fallback
  when a day is missing / 7 days must be consecutive) with mutants M16, M17 and M18 in `test-teeth.mjs`.

## 4.27.7 · 2026-11-12 · "Last turn" survives a restart, in-flight turns are visible

- **"Last turn" always showed `—` after a restart**: `lastTurn` only lives in host memory, and startup
  restored just `turnSeq` — amount, tokens, model and timestamp stayed empty, while `/xjj/state.json`
  only emits `lastTurn` when `lastTurn.ts` exists. The ledger had the previous turn (20 turns, full
  detail) and the panel still said `—`.
  Fix: restore `lastTurn` from the ledger's last entry at startup, today-only — yesterday's entry never
  poses as today's.
- **"Spent today" does not move mid-turn**: the ledger settles per turn (`turn/end`), so the number is
  supposed to stay put inside a turn — but nothing on the panel said so and it read as broken bookkeeping.
  `/xjj/state.json` now carries `live` (cost / tokens / unpriced of in-flight turns, outside the 55 s
  cache), and the "Spent today" subline appends "· this turn +¥0.04" while a turn is running.
- **Unpriced turns** now read "Unpriced" in "Last turn" instead of `—` (distinct from "no records" and ¥0.00).
- Guards: two new assertions in `test-routes.mjs` (in-flight visible / restored after restart) with
  mutants M14 and M15 in `test-teeth.mjs`; `npm test` all green.

## 4.27.6 · 2026-11-08 · The Backlight row no longer clips in English

- **`Off` was cut off in the English UI**: the Look tab's Backlight row packs six options onto one line.
  Chinese `跟随 / 紫 / 红 / 青 / 金 / 关` fits; English `Match / Purple / Red / Cyan / Gold / Off`
  measured 299 px of content inside a 246 px row, so the trailing `Off` was clipped — you could not
  switch the glow off, and nothing said so.
- One-line fix: the option container gets `flexWrap: 'wrap'` and `minWidth: 0`, so it folds to a second
  line when it does not fit. Chinese stays on one line (211 px / 211 px, no clipping); English wraps to
  two (184 px / 184 px, all six buttons whole).
- Layout only, the glow itself is untouched: colours, strength, the breathing animation and the meaning
  of `glow: 'none'` are exactly as before. Nothing about `filter` / `drop-shadow` changed here either.
- `check-copy` / `check-i18n` / `check-docs` green, full `npm test` exit=0.

## 4.27.5 · 2026-11-08 · Eight more talismans (never released on its own)

- **Talismans go from 14 to 22**: added sword case, thunder talisman, jade slip, sword tassel,
  jade pendant, cauldron, frost orb and lotus — all 256×256, sitting in the same menu-button skin
  picker (Look tab; the panel wraps and scrolls on its own, layout untouched).
  The coin sword made from the same batch is not included: its square hole smears at 28 px and the
  body is too thin. It stays in `assets/talisman10/` and does not ship.
- The scale factors are measured, not guessed: the existing 14 were rendered to 28×28 at their own
  `TALISMAN_FIT`, and their alpha>24 ink coverage has a median of 0.323. The eight new images were
  solved back to that target, clamped to 0.85–1.25. Thin pieces (sword case 1.22, sword tassel 1.25)
  sit at the ceiling; chunky ones (jade slip / cauldron / frost orb / lotus) land at 0.85.
- Docs updated: `meta.description` and `description` in `plugin/locale/zh.json` / `en.json`, the
  feature tables and panel notes in both READMEs, the `description` of `package.json` /
  `plugin/package.json`, and the about-panel line — 14 becomes 22 everywhere.
- Additive only, no behaviour change: poses, sword dance, sounds, reminders and the peak/off-peak
  maths are exactly as before. `check-copy` / `check-i18n` / `check-docs` green, full `npm test` exit=0.

## 4.27.4 · 2026-11-08 · Document the peak/off-peak module (never released on its own)

- **The docs never mentioned a module that has always existed**: the bubble editor's `peak` module
  (`{type:'peak'}`, there since 4.14) renders whether it is off-peak or peak right now plus a live
  countdown to the next switch (`{label} · 距{next} {cd}`; `fmtCd` prints `mm:ss`, or `h:mm:ss` past an
  hour), colours itself by state (off-peak `#6FE7B8` green / peak `#FFB265` orange, with deeper
  `#1E7A4C` / `#A85A1A` on the light theme) and goes bold — yet none of the plugin-page description or the
  two READMEs said a word about it.
- Filled in: `plugin/locale/zh.json` / `en.json` (`meta.description` and `description`, the editor
  capability sentence), the feature table in `README.md` / `README.en.md`, and the module list in
  section 4 of `plugin/README.md` / `.en.md`.
- Variables spelled out: `{label}` `{next}` `{window}` `{cd}`; default format `{label} · 距{next} {cd}`.
- Copy only — no behaviour change and no change to the peak maths (weekdays 9–12 and 14–18 are peak;
  weekends and statutory holidays are off-peak all day, exactly as before).
  `check-copy` / `check-i18n` / `check-docs` green, full `npm test` exit=0.

## 4.27.3 · 2026-10-30 · Plugin description catches up with the editor

- **Stale copy**: the plugin-page description (`plugin/locale/zh.json` / `en.json`,
  `meta.description`) still said “a per-line bubble editor with one-click reset”. Since 4.23.0, Reset
  restores **only the target you have open** (no longer the whole queue), shows
  “Reset?” first and runs after **one confirmation**, and the button sits in the editor header.
- The description now also lists what the editor always did but the copy never said: add / remove /
  reorder lines, in-line modules, and per-line size / color / bold / italic / underline
  (`setStyle({fontSize|color|fontWeight|fontStyle|textDecoration})`).
- `plugin/README.md` / `.en.md` already documented this correctly since 4.23.0
  (“只重置当前目标并二次确认” / “per-target and confirmed”); this release brings the **plugin-page
  description** in line, in both languages.
- Copy only — no behaviour, style or panel changes. `check-copy` / `check-i18n` / `check-docs` green,
  full `npm test` exit=0.

## 4.27.2 · 2026-10-27 · English truncation fixes + comparison screenshots

- **Two truncations in the English UI**: the `Ledger` tab collapsed to `Ledg…` and the title
  `Azure Cloud Sword Immortal` to `Azure Cloud Sword I…`. The English title bar was tightened (padding 13→10,
  gap 18→12, title 12→11.5px, About 11→10.5px); measured `clientWidth = scrollWidth = 169`, both now fit.
- **All of `docs/img` re-shot as comparison images**: `hero-compare` (white/light vs ink/dark), `hero-lang`
  (中文 / English), `panel-compare`, `panel-look-compare`, `about-compare` — labelled, equal height,
  captured at 2× and trimmed to content.
- Removed the superseded images: `hero-shot`, `panel`, `panel-look`, `hero-white`, `hero-ink`, `about`,
  `about-dark`, `panel-dark`.
- `npm test` exits 0.

## 4.27.1 · 2026-10-27 · Breathing room between the status dot and "About"

- In 4.27.0 the dot sat right against `About` (10px visual gap, reading like its own bullet). The title bar
  now uses `gap:18px`; the About button lost its left padding so the gap is the only spacing, and the English
  rule that added `margin-left:8px` to the money span is zeroed out.
- Measured: dot's right edge to About's left edge is **18px** (was 10px), the panel stays 272px wide, and both
  languages agree.
- `npm test` exits 0.

## 4.27.0 · 2026-10-27 · About moves to the title bar, money becomes a status dot, About page rewritten

- **Entry point**: `About` moved out of the More tab into the **right side of the panel title bar**, taking the
  slot the balance used to occupy (the More row is gone).
- **Money → status dot**: the title bar no longer prints `¥12.34`; a 6px dot carries the same green / yellow /
  red states, still pulsing when critical. The amount moved into the tooltip
  (`余额 ¥12.34 · 低于告急阈值 ¥10`), and the reclaimed width pays for `About`.
- **About page rewritten** in three sections — `<能做什么>` (5 rows quoting the real 23 / 24 / 14 / 10 figures),
  `<好在哪里>` (4 rows) and `<怎么用>` (3 rows) — laid out as a three-column grid of
  "number + category + detail" so nothing is aligned with spaces (a font swap cannot break it), with a
  separate column width for English.
- The subtitle is now "ink and white outfits · English and Chinese · a DSH desktop widget": the earlier
  "白发双版本" was inaccurate (both outfits are white-haired; what differs is the robe) and so was
  "supports switching languages" (there is no language switch — it follows the host UI via `props.lang`).
- **Doc fix along the way**: `plugin/README.md` / `.en.md` told people to "hover and click `⋯` in the top-right
  corner"; the real control is the **talisman icon above his head** (a `<img class="xjj-tal">` showing the
  currently selected talisman). Both files corrected.
- Verified: light / dark / English screenshots; detect reports **0** on each (the English pass first tripped
  `wide-tracking` and two `tiny-text` findings — the window title's letter-spacing is now zeroed and the
  fine print raised to 12px); the title bar measures `hasMoney=false`, a 6×6 dot and a 272px panel.
  `npm test` exits 0.

## 4.26.0 · 2026-10-27 · New "About" window (with the tip QR)

- The More tab gained a row `About | About this plugin` between `Self-check` and `Version`. It opens a
  420px floating window that reuses the editor shell and follows the light/dark theme.
- Contents: title + version line → one-line intro → local-only note → "How to use" with three entry points
  → `MIT licence · art made in-house` → the tip QR block.
- **Tip QR**: `assets/about/donate-qr.webp` (448px lossless webp, 77KB) inlined through the `__DONATE_QR__`
  token and rendered at 200px; it keeps its own white card and 6px padding so it stays scannable on the
  dark theme.
- Copy (same wording as the WeChat appreciation prompt): 「微信扫一扫，赏本座一碗清茶」 /
  「打赏自愿，不换取任何功能，也不影响使用」 — the second line is the guard rail that keeps this inside
  WeChat's "personal, non-commercial" rule for appreciation codes.
- About body text is **12px** throughout (11.5px body copy trips the tiny-text rule); detect reports **0**
  findings on both themes.
- English kept in sync (14 new strings); both plugin READMEs gained a section.

## 4.25.0 · 2026-10-27 · Editor module boxes flattened so they read as a level below the line cards

- Why: 4.23.1 dismissed `nested-cards` as "intentional", and measuring proved that wrong — `.xjj-ed-line`
  and `.xjj-ed-box` shared the same fill `#FAF5EA`, the same border `rgba(90,70,30,.14)` and the same 8px
  radius. Three layers, one colour: structure without hierarchy.
- Fix: `.xjj-ed-box` fill → **transparent**, radius → 0, border → a **2px left rule**
  (`--xjj-control-border-4`), padding `6px` → `4px 0 4px 8px`. The line cards are untouched: they are
  click targets, and flattening them would remove the "this is selectable" cue.
- Re-measured: `nested-cards` 4 → **2**. The two left are "line card inside the floating window"; the window
  must be a card and the line card must stay clickable, so that one cannot be removed structurally and is
  now a known item.
- `npm test` exits 0.

## 4.24.0 · 2026-10-27 · Ledger / Sound / Look / Alerts tabs put through the same pass

Same routine (measure → report → decide → fix → re-measure) for the remaining four tabs:

**Group A · contrast and type size**
- Ledger search placeholder used the UA grey `#757575` (4.1:1 light / 3.6:1 dark) → now `--xjj-muted`
  (5.18:1 / 5.25:1).
- Ledger `.xjj-ret` body small print 11 → **12px** (11px body copy trips the tiny-text rule).
- Look-tab segment buttons: the root cause was **JS constants, not CSS** — `SEG_MD` 10.5px and
  `SEG_SM` 9.5px are inline styles, so editing `.xjj-seg-b` in CSS never reached them. Both constants
  now sit at **11px** (7 `undersized-ui-text` findings gone). Measured in English: the longest chip
  `Match theme` is 90px and the six backlight chips total 249px, still one line inside the 274px panel.
- The disabled "Apply" button used `opacity:.45` (**2.4:1**); it now uses muted text with a faint border
  on a transparent fill — still unclickable, but readable.

**Group B · hit areas**
- `.xjj-sw` toggles 38×20 → **40×24** (knob 14 → 16px, `on` offset 20 → 21px).
- `SEG_SM` padding 3/4 → 5/5px, segment height 20 → **27px** (≥24).

**Re-measured**: four tabs × light/dark = 8 runs, **7 clean**; the dark Alerts tab keeps 2
`buried-raster` findings (character sprite preloads at `opacity:0` — false positives, confirmed and left
alone). `npm test` exits 0.

## 4.23.1 · 2026-10-27 · Editor micro-labels 10 → 11px

- `.xjj-ed-s` (target / variant / row N / module N - text / line style / saved lines) 10 → **11px**, matching
  the floor used elsewhere; the detector's 9 `undersized-ui-text` findings are gone.
- **Nesting kept on purpose**: line cards inside module boxes are intentional (his call) and are not being
  flattened; a comment in the CSS records that, so the 4 `nested-cards` findings are a known, accepted item.
- `npm test` exits 0.

## 4.23.0 · 2026-10-27 · Editor: per-target reset, confirm strip, theme-aware colours

- **Reset is per target now**: it no longer wipes the whole queue. It restores only what the editor has
  open (the first bubble, or one variant of one queue item), looked up by `id` in `DEFAULT_CONFIG.queue`;
  if no match is found it does nothing rather than touching something else.
- **Confirmation**: clicking Reset first turns into an inline `Reset to default? [Confirm] [Cancel]`
  strip. Switching target collapses it, so a confirm can never land on the wrong bubble.
- **Theme-aware**: the editor used to hard-code a dark fill (`rgba(26,21,16,.99)`) even in the light
  theme. Shell, header, footer, line cards, module boxes and inputs now use `--xjj-ed-*` plus the shared
  semantic variables; measured light theme gives `#FFFDF7→#F4EDDD` with `#2A2418` text.
- Two contrast fixes along the way: the Confirm button was `#D46A6A` on `#E2D6BC` (**2.4:1**) and is
  now `#C41E1E` on the light control background; input placeholders used the UA grey (**4.1:1**) and now
  use `--xjj-muted`.
- Verified in Playwright on both themes: the first bubble and queue item #1 were both dirtied
  ("脏A" / "脏B"); Reset → Confirm restored only the first bubble to 「道 友 ， 请 留 步 。」 while the queue
  stayed "脏B"; switching to 「本座在此」 and repeating restored just that item. `npm test` exits 0.

## 4.22.0 · 2026-10-27 · More-tab buttons normalised; Reset moved into the editor

- The seven More-tab buttons now follow the table he gave: Dance / One lap / **Preview poses** /
  **Remind me** / **Edit bubbles** / **Copy path** / **Build / freshness**. The ellipsis
  (`visual editor…`) and the odd 7-character outlier are gone.
- "Bubble" used to take two rows (edit + restore); it is **one row now**, and **Reset** moved into the
  bubble editor's header, next to Close.
- Behaviour is unchanged: it still restores the first bubble plus the whole queue at once
  (`resetBubbles()` is hoisted from an inline arrow so both call sites share it); the only addition is
  `setEditor(null)` so the editor closes after the reset.
- Verified in Playwright: all seven rows in both languages, no clipped labels (widest:
  `产物 / 构建` 80px, `Build / freshness` 113px); the first bubble's first line was dirtied to
  "弄脏测试", then **Reset** in the editor was clicked and `localStorage` was read back showing
  「道 友 ， 请 留 步 。」.
- `npm test` exits 0.

## 4.21.1 · 2026-10-27 · Two More-tab buttons shortened

- "Watch a sword dance (24 frames)" → **"Dance"**; "Fly a lap on the blade (~6 s)" → **"One lap"**.
  The row labels already say Sword dance / Fly, so the buttons keep only the action and no longer repeat
  it; the frame count and duration in brackets are gone as requested (the numbers still live in
  `DANCE_FRAMES` and the README).
- English kept in sync; the entry descriptions in `plugin/README.md` + `.en.md` changed with them.
- Copy only, no behaviour change; `npm test` exits 0.

## 4.21.0 · 2026-10-27 · Bubbles: defaults now match what renders, no black shadow on light, hard noFloor floor

- Trigger: measuring the default bubble (the four lines you get by clicking the character:
  greeting / balance / today / peak) with the same deterministic rules reports **0 findings** on both
  themes — contrast 5.54–16.96:1, every line at 14px. The bubble itself was not broken.
- The real problem was in the **defaults**: `DEFAULT_CONFIG.style.fontSize` said 13 while the render floor
  raised it to 14; 14 default lines carried 10.5 / 11 / 11.5 / 12.5 / 13 / 13.5 yet all rendered at 14;
  the radius said 10 while the CSS said 13; `maxWidth` said 276 while the render forced 296.
  So the number in the editor and the number on screen disagreed.
- Fixed: defaults now equal what renders — bubble base size 13 → **14**, radius 10 → **13**
  (matching the CSS), `maxWidth` 276 → **296**; the 14 default lines are all **14**, with hierarchy
  carried by colour and weight instead of size (gold + 700 from the second line on).
- The light theme no longer draws a black text shadow (`rgba(0,0,0,.45)` smears 14px KaiTi on cream);
  the dark theme keeps it.
- `noFloor` lines now clamp at **11px** instead of 8.
- Follow-up in the same round: the self-check bubble measures 0 findings on light and dark
  (14px, contrast 6.0–16.96:1); a static sweep of the whole file finds 27 declarations below 14px and
  every one is caught by the 14px floor or the 11px noFloor floor. Three places that had copied a
  dark-only treatment onto the light theme are fixed as well: the chatter bubble's third colour
  `#EFD9B8` sat at **1.35:1** on the cream bubble (light now uses ink / gold / grey);
  the hard-coded black shadow on the first chatter line and the cyan/gold glow on
  "waiting for your answer / approval" are now `none` in the light theme.
- Verified by re-measuring: 0 findings per theme; `textShadow` measured as `none` on light and preserved
  on dark; `npm test` exits 0. Anything you prefer differently is yours to change in the bubble editor;
  edited values override these defaults.

## 4.20.0 · 2026-10-27 · Panel legibility: text floor, contrast, hit areas, nested card

- Trigger: the deterministic impeccable detector reported 21 findings on this panel in light × Chinese —
  17 pieces of 10.5px functional text, 3 contrast failures at 3.3–3.8:1, 33×22 tab hit areas,
  and a card nested inside the panel.
- **Type floor**: tabs 10.5 → 11.5px (English 9.5 → 11px); row labels 10.5 → 11.5px;
  small print / summary / model rows / detail rows / return line / mini buttons / inline editors
  9.5~10.5 → 11px; chart axis 9 → 11px.
- **Width** 252 → 272px so the enlarged six tabs keep their room. Measured in English:
  `Data / Ledger / Sound / Look / Alerts / More` all render in full
  (`scrollWidth ≤ clientWidth`, no ellipsis).
- **Hit areas**: tabs 33×22 → 36×28, stepper `−/+` 22×22 → 26×26, segment buttons 5 → 6px padding.
- **Contrast**: light `--xjj-muted` `#8A7B5E → #74674E` (3.87:1 → **5.18:1**; 4.75:1 at the
  gradient's far end, still passing). Dark `--xjj-text-dim` `#7D8B96 → #8B98A4` (5.25 → **6.23:1**),
  `--xjj-muted` `#6F7D8A → #7C8B98` (4.35 → **5.25:1**).
- **Nested card**: "Last 7 days" used to be a second card inside the panel (fill + border + radius);
  it is now a single top divider plus 8px margin.
- Verified by measuring the DOM in Playwright and re-running detect element by element:
  **all four combinations (light/dark × zh/en) report 0 findings** (21 before); `npm test` exits 0.

## 4.19.36 · 2026-10-27 · Fix: character slid out of the window when docked left and enlarged

- Root cause: `--xjx-shift` (the horizontal overflow compensation) is applied inside the scaled container,
  so the visual displacement is shift × scale — and **reversed when the widget is mirrored on the left**.
  The previous version treated shift as visual pixels, both when subtracting it and when storing the result:
  removing the offset used the wrong direction, so the "unshifted edge" was wrong; and when docked left,
  every step of the size control pushed the sprite further left — eventually fully out of the window.
- Now converted with `k = scale × mirrorDirection` and solved directly from the unshifted edges, with no
  incremental accumulation, so it cannot drift and does not rely on repeated passes to converge.
- Verified by measuring the DOM in Playwright across six combinations: docked left `31..157` at 1.0,
  `12..176` at 1.3, `6..207` at 1.6; docked right `1123..1249` / `1104..1268` / `1073..1274` — all inside
  the viewport (6px margin). Right-docked at 1.6 now ends at 1274 instead of 1266 (exactly on the margin;
  the old code over-shifted by 8px). `npm test` exits 0.
- Side note: this change tripped the i18n gate in `build.py` — straight quotes around Chinese text in a
  comment are treated as an untranslated string; switching to 「」 passes. The gate is right, the comment was not.

## 4.19.35 · 2026-10-27 · Fix: menu opened on the right when the character sat on the left

- The panel's horizontal position was hard-wired to `vw - 14 - panelWidth`, so with the character
  docked left (`ui.anchor='bl'`, or dragged to x<240) the panel still stuck to the far right edge,
  a full screen away from him (reported bug).
- It now follows the half the character is in: **left half → 14px from the left; right half → the
  previous 14px from the right**. Horizontal only — the vertical rule (10px above the talisman
  button) is untouched, and right-docked / side-by-side placement behaves exactly as before.
- Verified by measuring the DOM in Playwright, not by eye: `anchor=bl` gives the panel
  `[14,135,266,561]` with the character at `[6,620]`; `anchor=br` gives `[1014,135,1268,561]`,
  pixel-identical to before; `npm test` exits 0.

## 4.19.34 · 2026-10-27 · Docs fix: README still claimed white had no sword dance

- 4.19.33 gave the white outfit its own 24-frame dance, but both READMEs still listed "falls back to
  ink" under known limitations. Stale.
- Both languages now say the two outfits each carry a 24-frame dance, switching outfit switches the
  dance, and the two choreographies are close but not identical.
- `check-docs` D5 only looks for the outfit/backlight keywords, so it cannot catch "feature shipped,
  docs stale" — this was caught by hand.

## 4.19.33 · 2026-10-27 · White sword dance, 24 frames

- The white outfit used to fall back to the ink dance; it now has its own 24 frames (same
  choreography, sampled from a Jimeng clip → cut out → 520 high).
- `POSES_WHITE` gains `dance01`–`dance24`; playback picks the table by outfit, so no more fallback.
- `client.js` grows by roughly 1 MB (24 white frames inlined).

## 4.19.32 · 2026-10-27 · New artwork for the white "standing" pose

- The white idle now uses a new illustration (1080×1920 → cut out → 8% padding → 520 high,
  242×520).
- The old file is backed up at `assets/white-idle-old/idle.webp`.
- The padding step is mandatory: without it `box.top≈0` and the talisman button overlaps the head
  (learned the hard way in 4.19.31).
- `src/hitboxes.json` regenerated.

## 4.19.31 · 2026-10-27 · Tool-surface lock, two more fence mutants, audit-failure evidence

- Added `scripts/tool-surface.mjs`: pins the model-visible surface (tools / commands / skills) in
  `scripts/tool-surface.json`, estimating tokens as JSON characters of name+description+parameters / 4
  against a 4000 budget (same measure as IG5). Any new tool, or any edit to a tool description, turns the
  gate red until `--update` is run with a stated reason. `--selftest` injects a probe tool to prove the
  gate can actually fail — with zero tools today it would otherwise be trivially green.
  Not a new user-facing capability: the widget still registers no agent tools and spends no tokens.
- `test-teeth.mjs` gained M12 (allow forged Host) and M13 (allow non-loopback source). M1 only proved the
  `x-xjj-write` marker check; the other two write-fence checks had no teeth.
- A failed audit write is no longer silent: it now goes to `~/.dsh/.xjj-diag.log`
  (where / route / code / error) while the response still succeeds. Mirrors IG5's post-execute discipline
  in `source/approval_gate.js`.
- No config-format, route or front-end behaviour changes; the panel version line follows the build to 4.19.31.

## 4.19.30 · 2026-10-27 · Sword dance re-choreographed: 16 → 24 frames

- New choreography (opening / chop / lift / sweep / spin / closing, four beats each), taken from a
  10-second sword-dance clip generated in Jimeng, sampled at 2.4fps into 24 frames, cut out and
  scaled to 520 high.
- `DANCE_FRAMES` extended to 24, 130ms per frame, roughly 3.1 seconds; the button now reads
  "Watch a sword dance (24 frames)".
- The old 16 frames are backed up under `assets/v10-old16/`, not deleted.
- Known: frames 9–12 keep a faint ground-shadow residue (the video background was not pure white);
  it is barely visible at 520 high on the dark panel.

## 4.19.29 · 2026-10-27 · Docs: README covers outfit and backlight

- Both READMEs gained an "Outfit & backlight" section: the three outfit modes, the white set covering
  all 23 poses, the sword dance falling back to ink, the backlight colours and strength, and the
  `ui.outfit` / `ui.glow` / `ui.glowAlpha` keys.
- `check-docs` gained a fifth gate (D5): both READMEs must mention outfit and backlight, or it fails.

## 4.19.28 · 2026-10-27 · Structural cleanup (no behaviour change)

- Preference parsing collapsed: theme / outfit / glow used to be six lines inside Widget; they are now
  a module-level pure function `readView(cfg, scheme)` returning
  `{ themePref, isLight, outfitPref, useWhite, glowPref, glowAlpha, glowRgb }`.
- `GLOW_RGB` moved to module level instead of being rebuilt on every render.
- The glow rgb is resolved once in `readView` (following the outfit when `auto`), so `rootStyle` no
  longer branches during render.
- Segmented-button styles became `SEG_MD` / `SEG_SM`, shared by the theme, outfit and backlight rows.
- No behaviour change: CSS palette untouched, no file split, no state refactor.

## 4.19.27 · 2026-10-27 · Fix: "Off" did not turn the backlight off

- The alpha inside `@keyframes xjj-breathe` was hard-coded (.42 / .74), so it overrode
  `--xjj-glow-a` no matter what, and "Off" had no effect.
- Both frames now read `var(--xjj-glow-a, .65)`; the breathing only changes the blur radius (9→21px).
- The flight drop-shadow also read a hard-coded .78 and now uses the same variable.

## 4.19.26 · 2026-10-27 · Backlight is configurable on the Look tab

- New `ui.glow`: `auto` (default: purple on ink, red on white) / `purple` / `red` / `cyan` / `gold` /
  `none` (off).
- New `ui.glowAlpha`: 0.35 low / 0.65 mid / 0.9 high, three buttons.
- Two new rows on the Look tab; turning it off drives `--xjj-glow-a` to 0 so the silhouette glow
  disappears.
- 10 new copy entries in each language.

## 4.19.24 · 2026-10-27 · Pose parade no longer prints the pose name

- Clicking "Preview all poses" used to pop a `1/23 · Standing` bubble on every switch; it now just
  changes the pose, with no text.

## 4.19.23 · 2026-10-27 · Halo is now a silhouette glow

- The circular blob behind the character is gone (the `.xjj-glow` div and its radial-gradient rule);
  the sprite itself now carries a `drop-shadow`, so the light runs along the hair, sleeves and sword
  instead of forming a disc.
- Breathing moved to `@keyframes xjj-breathe`: blur 9→20px, alpha .42→.74, 5.4s loop.
- Flying cancels the breathing and uses a steady 22px / .78 glow.
- Colour still follows the outfit: purple for ink, red for white (`--xjj-glow-rgb`).

## 4.19.22 · 2026-10-27 · Halo radius 240 → 220

- `.xjj-glow` width/height 240 → 220 and margin-left -120 → -110 to keep it centred.
- Opacity unchanged at 0.65.

## 4.19.21 · 2026-10-27 · Fix: flight glow stayed cyan

- The glow on the sprite while flying comes from
  `.xjj-stage.is-flying .xjj-sprite { filter: drop-shadow(...) }` and was hard-coded to
  `rgba(123,234,255,.55)`, independent of `--xjj-glow-rgb`, so the halo change never reached it.
- Now `rgba(var(--xjj-glow-rgb),.62)`: purple for ink, red for white.

## 4.19.20 · 2026-10-27 · Halo radius 210 → 240

- `.xjj-glow` width/height 210 → 240 and margin-left -105 → -120 to keep it centred.
- Opacity unchanged at 0.65; only the footprint grew. Applies to both colours.

## 4.19.19 · 2026-10-27 · Red and purple halos both at 0.65

- `--xjj-glow-a` raised from 0.56 to **0.65** (shared by both colours); both variable blocks updated.

## 4.19.18 · 2026-10-27 · Deeper purple halo

- Purple: `160,120,220` → `148,92,238`, more saturated.
- Opacity pulled out of the hard-coded `.40` into `--xjj-glow-a`: purple **0.56**, red stays 0.40
  (only the purple moved).
- The radial-gradient now reads `var(--xjj-glow-a, .40)`.

## 4.19.17 · 2026-10-27 · Fix: white-robe halo stayed purple in light mode

- Cause: `.xjj-root.is-light` and `.xjj-root.is-w-robe` have equal specificity (0,2,0) and the
  light rule came later, overriding the red back to purple.
- Fix: add `.xjj-root.is-light.is-w-robe` (0,3,0) so light mode with the white robe wins.

## 4.19.16 · 2026-10-27 · Backlight colour follows the outfit (purple / red)

- The halo used to be a fixed cyan. It now follows the outfit: purple for the ink robe, red for white.
- Implementation: a `--xjj-glow-rgb` variable, purple by default on `.xjj-root` and overridden to red
  by `.xjj-root.is-w-robe`; the radial-gradient reads it. The root adds `is-w-robe` when the white
  robe is active.

## 4.19.15 · 2026-10-27 · Fix: white "Look up" was drawn looking straight ahead

- The 23 originals had no look-up shot (only a level-gaze `gaze`), so white `sky` was recoloured
  from that one.
- The user supplied a 1440×2560 look-up original; re-cut into the bundle at 245×520.

## 4.19.14 · 2026-10-27 · Fix: four wrong white pose images

- The originals were misnamed: `xjj-doze-hd2` actually showed the furnace, `xjj-forge-hd2` the money
  pouch, and `sword`/`wipe` were swapped.
- Rebuilt four from the originals the user downloaded and verified: doze, poor, forge, sword, wipe.
- The other 19 are untouched.

## 4.19.13 · 2026-10-27 · Fix: `sleep` fell back to ink under the white outfit

- `sleep` already reuses the doze image in the ink set (`sleep → doze`); the white table was copied
  from filenames and missed that alias, so under white the doze pose was white and `sleep` snapped
  back to ink. Added `sleep: __POSE_WHITE_DOZE__`.
- The 16-frame sword dance still has no white assets and keeps falling back to ink.

## 4.19.12 · 2026-10-27 · White outfit: 23 poses + three-step outfit switch

- White-palette assets: all 23 standing poses recoloured from the ink originals (editing prompt,
  colour-only), 1440×2560 originals, 520-high in the bundle.
- Recolour spec: moon-white robe, silver trim, pale ice-blue inner collar, white sash with silver
  pattern, ivory scabbard with silver clouds, ivory hilt with silver cord, white boots.
- New `ui.outfit`: `auto` (default: white by day, ink by night) / `ink` / `white`, overridable on the
  Look tab only.
- The white set has no 16-frame sword dance and no `sleep`; those fall back to ink
  (`Object.assign({}, POSES, POSES_WHITE)`).
- 4 new i18n entries (Outfit / Match theme / Ink / White).

## 4.19.11 · 2026-10-27 · Fix: flight facing reversed when docked left

- Root cause: flight facing was `baseScaleX * facing`, and `baseScaleX` already carried `mirror`
  (−1 when docked left). `facing` flipped it a second time, so the figure flew right while facing left.
- Fix: flight facing is decided by `facing` alone; `baseScaleX` no longer applies `mirror`.
  Static mirroring still comes from `--xm` and is unaffected.

## 4.19.10 · 2026-10-27 · Three-step widget theme (System / Light / Dark)

- New theme switch on the Look tab, **scoped to the widget only**: it never calls `setTheme`
  and never changes the DSH appearance.
- `ui.theme`: `auto` (default, follows DSH) / `light` (forced paper) / `dark` (forced ink).
- In a forced step, changing the DSH appearance leaves the widget alone; `auto` follows DSH.
- Default lives in `DEFAULT_CONFIG.ui`; `mergeConfig` already merges `ui` wholesale.
- 4 new i18n entries (Theme / System / Light / Dark).

## 4.19.9 · 2026-10-27 · Fix: first bubble line brightened into pale grey in light mode

- Root cause: `style.color = brightenColor(style.color)` re-brightened the just-resolved ink colour
  `#2A2418` in light mode. Only the first line was affected, because it has no colour of its own and
  inherits the root colour; the other lines carry their own colour and bypass the brightening.
- Fix: skip brightening in light mode.

## 4.19.8 · 2026-10-27 · Fix: colours stored in the config must follow the theme too

- Real root cause: `mergeConfig` keeps the user's `first` / `queue` verbatim, so line colours were
  **old hex values**, not the new variables. Changing the template to variables did nothing for
  bubbles already saved in the config — that is why the first two attempts failed.
- Fix: `resolveBub` gained a legacy map; in light mode the old pale colours
  (#F3E6C8 / #F5C24B / #9FE7F5 / #C9D3E0 …) are mapped to their dark counterparts by role.
  No config change, no data migration.

## 4.19.7 · 2026-10-27 · Fix: bubble text unreadable in light mode

- Root cause: bubble text used `var(--xjj-bub-*)`, but that variable did not resolve to the day
  value in light mode (the inline background is computed in JS, so the two sides drifted apart);
  `brightenColor` also pushed dark colours toward white, making things worse.
- Fix: every bubble colour is now resolved in JS from the scheme (`BUB_COLORS` + `resolveBub`)
  instead of relying on CSS variable inheritance; brightening is skipped in light mode.
- The three hard-coded peak/off-peak label colours got light variants too.

## 4.19.6 · 2026-10-27 · Fix: bubble stayed ink-black in light mode

- Root cause: the bubble background came from an **inline style** (`cfg.style.bg`, a dark gradient),
  which overrode the CSS `background:var(--xjj-bub-bg)`. The theme variable never had a chance.
- Fix: default background and text colour follow the theme (light → off-white with ink text);
  values the user explicitly changed are kept.
- The tail (`--xjj-bubble-bg`) follows `userBg`, so no black triangle is left hanging.

## 4.19.5 · 2026-10-27 · Bubble and talisman caption follow the theme

- **Bubble**: dropped the dark gradient and paper texture; switched to `--xjj-bub-*` variables
  (ink background with gold text at night / off-white with ink text by day). 36 inline
  `color:'#xxx'` values were replaced by variables.
- **Talisman caption**: `.xjj-tals-name` was hard-coded `#FFFFFF`, invisible on a light panel → `--xjj-text-2`.
- **The version line on the More tab** was pure white too; fixed as well.
- Bubble shadow and border moved into variables.

## 4.19.4 · 2026-10-27 · Theme following: day palette (rice paper)

- The panel follows DSH Settings → General → Appearance (light / dark) and switches immediately,
  without a reload.
- Wiring: `inject` gained `theme`; reads `ctx.theme.getTheme().active.colorScheme` (not `preference`,
  which may be `system`); subscribes to `theme/change`; the root node gains `is-light`.
- CSS: 78 hard-coded colours replaced by two `--xjj-*` sets — night = ink jade (unchanged),
  day = rice paper (off-white ground, ink text, deep gold).
- Contrast: day primary text `#2A2418` on `#FBF7EE` ≈ 13:1, secondary ≈ 5.5:1, gold `#A9761F` ≈ 4.6:1.
- **Known gap at the time**: bubbles and the bubble editor were still ink-dark (addressed in 4.19.6–4.19.9).

## 4.19.3 · 2026-10-27 · Daily budget steps by 5

- The old `[0, 5, 10, 20, 50, 100]` ladder became ±5 per click: 0 → 5 → 10 → 15 … capped at 100.
- Functional state update, so rapid clicks no longer lose steps.
- Step logic only; the stored key (`budget.daily`) is unchanged.

## 4.19.2 · 2026-10-27 · Fix: daily budget / line library "saved but not read back"

- **The bug was in `mergeConfig`, not in saving**: `budget` and `lineLib` were never merged.
  The POST had succeeded (the file really held `budget.daily: 10`), but the next load started from
  `DEFAULT_CONFIG`, so `budget` fell back to 0 and the UI showed "Off".
- Both branches (legacy migration and normal merge) now merge `budget` and `lineLib`.
- New `test-config-merge.mjs`: extracts `DEFAULT_CONFIG` / `mergeConfig` and runs the real function
  in a VM; 5 cases (budget survives, default 0, lineLib survives, legacy branch, other keys intact).
- Mutation check: removing the merge line turns 2 cases red (normal and legacy branches), exit code 1.
- New `npm run test:config`, wired into the `npm test` chain.
