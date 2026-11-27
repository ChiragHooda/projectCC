# Automated dev.yml Merge + PR Pipeline — Technical Explanation

## 1. The problem

`dev.yml` holds fixed-format config blocks — one per model/endpoint/
workspace being provisioned. Every engineer appends their own block as
part of their change. Because many people touch the same file in the
same region at roughly the same time, git's default line-based merge
sees overlapping line ranges and raises a conflict, even when the
actual changes are logically independent (two unrelated new entries).

Today this is resolved by hand on every collision.

## 2. Why a naive "just append the diff" fix doesn't work

The instinct is: pull the latest file, keep what's new there, append
whatever's in my copy that isn't. That's correct for pure additions,
but it can't distinguish "a brand-new block" from "an edit to an
existing block" — a pure text-level append either duplicates content
or silently drops a change. The fix has to compare by **config key**,
not by **line position**.

## 3. The solution, in two parts

- **`merge_dev_yml.py`** — pure merge logic. Takes two YAML files
  (latest from the target branch, mine from the feature branch),
  merges them key-by-key, and fails loudly on real conflicts. Knows
  nothing about git, ADO, or pipelines.
- **`azure-pipelines.yml`** — orchestration. Triggers on push to
  `dev/*`, fetches the target branch fresh, runs the merge script
  (with automatic retry if the target branch moved mid-merge), pushes
  the result back to the *feature* branch, and raises a PR. Never
  pushes to `main` directly, never auto-completes the PR.

The split matters operationally: the merge algorithm can change
(e.g. a new validation rule) without touching the pipeline, and the
pipeline can be ported to a different CI system without touching the
merge logic.

## 4. `merge_dev_yml.py` in detail

**Two custom exceptions** — `InvalidYamlError` and
`MergeConflictError` — so the caller (and the pipeline's retry logic)
can tell "malformed input" and "genuine conflict" apart from "the
target branch simply moved," which is handled differently upstream.

**`load_yaml_strict(path, label)`** loads a file and enforces:
missing file -> fail; empty file -> fail (an empty "latest" almost
always means a bad checkout, never treated as `{}`); parses but isn't
a top-level dict -> fail. Uses `yaml.safe_load`, which restricts
parsing to plain Python types and refuses YAML's tag system that can
construct arbitrary objects — a deliberate security boundary when
parsing files from arbitrary branches in CI.

**`merge_configs(latest, mine)`** is the core algorithm:
- Start from a copy of `latest` (the source of truth).
- For every key in `mine`: not present in `latest` -> new block,
  added, no conflict. Present with an identical value -> no-op.
  Present with a **different** value -> collected as a conflict.
- All conflicts are raised together in one error, listing every
  colliding key with both values side by side, rather than failing
  one at a time.

Important nuance: a key that exists in both with a different value is
*always* flagged, even if the "conflict" is really just you updating
your own earlier block. The script cannot distinguish "my intentional
self-edit" from "someone else's conflicting change" — both look
identical (same key, different value), so both get surfaced for a
human to confirm. This is a deliberate conservative choice, not a gap.

**`main()`** wires it together: load both files, merge, catch both
exception types and exit 1 with a clear stderr message on failure.
On success, writes the merged YAML with `sort_keys=False` (preserves
`latest`'s existing order, appends new keys at the end, so the PR
diff reads as "here's what's new" rather than a full reshuffle), then
re-parses its own output as a round-trip sanity check before
declaring success.

The script's entire contract with the outside world is its exit code
(0 or non-zero) plus stderr text — it has no other side effects.

## 5. `azure-pipelines.yml` in detail

**Trigger**: only `dev/*` branches — never `main` — which is part of
what prevents the pipeline from ever triggering on its own output.

**Checkout**: `persistCredentials: true` (default strips credentials
after checkout; we need them retained for the later `git push`) and
`fetchDepth: 0` (full history, required for `git show`/diff against
`origin/main` to resolve correctly).

**Merge-with-retry step** (the hardened part):
1. Snapshots the branch's original `dev.yml` once, before any merge
   attempt, as `mine_dev_original.yml`. Every retry re-merges from
   this frozen copy — never from a previous attempt's output — to
   avoid merge-of-a-merge compounding errors.
2. Loop, up to 3 attempts, 5 seconds apart:
   - Fetch `main` fresh, run the merge script against the frozen
     snapshot.
   - If the merge script itself fails (real conflict / bad YAML) ->
     fail immediately, **no retry** — a retry can't fix a genuine
     conflict, only a race against a moving target.
   - If the merge succeeds, re-fetch `main` again and diff it
     against what was just merged against. Unchanged -> proceed.
     Changed (another branch merged into `main` in the meantime) ->
     discard this attempt, sleep, retry from a clean fetch.
3. If all 3 attempts still find `main` moving, fail the pipeline with
   a message saying contention was too high for auto-retry — a
   deliberate ceiling rather than looping indefinitely.
4. On success: commit with `[skip ci]` in the message (Azure
   Pipelines recognizes this token and skips re-triggering on this
   push — without it, the bot's own commit would re-trigger itself,
   causing an infinite loop) and push to the *feature* branch.

**PR step**: `az repos pr create` using `$(System.AccessToken)` — the
pipeline job's own scoped OAuth token, not a personal PAT, which keeps
the action attributable to "the pipeline" for audit purposes.
`--auto-complete false` is the line that keeps the human checkpoint
intact; flipping it would be a deliberate, visible change to this
file, not something that happens by accident.

**Prerequisites** (one-time setup, not in the YAML itself):
pipeline's build service identity needs Contribute + Create branch
permissions on the repo; the pipeline setting "Allow scripts to
access the OAuth token" must be explicitly enabled; branch policy on
`main` should still require review — this pipeline raises the PR, it
never bypasses policy.

## 6. Alternatives considered, and why this approach instead

- **Git's built-in `union` merge driver (gitattributes)** — simpler,
  one line of config, handles pure line-level appends well. Rejected
  as the primary approach because it's text-level: it doesn't
  understand YAML structure, won't catch duplicate keys, and can't
  tell a real conflict from two independent additions that happen to
  look different in text. Could still be a cheap fallback for
  genuinely append-only files elsewhere.
- **Rebasing branches against each other** — doesn't help; rebase is
  still git's line-based three-way merge under the hood, so the same
  collision resurfaces.

## 7. Known limitations (be ready for these questions)

- Conflict detection is **whole-value equality** at the top level —
  it doesn't drill into *which* nested field differs inside a block,
  it just flags the whole block as conflicting and shows both full
  values.
- No automatic conflict resolution exists, by design. Every conflict
  always needs a human decision.
- The retry loop handles "main moved" (common case under moderate
  contention). Under sustained heavy contention it still fails after
  3 attempts and needs a manual re-run — not auto-healing indefinitely.
- Failure mode is always a loud pipeline failure, never a silent bad
  push. That's the core safety argument for the whole design.

## 8. One-line summary for the room

Git conflicts happen because git compares lines; our conflicts are
actually about independent config keys. So we stopped asking git to
merge the file and instead merge the data structure directly, with a
human still approving everything through a normal PR.
