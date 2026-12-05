# Year-End Self-Reflection — 2026

Draft of the task-level entries prepared for the year-end performance review.

---

## 1. AIF Team onboarding guide

- Wrote a Confluence onboarding guide for new joiners of the AI Factory team during my own onboarding, sourced from the doubts I was resolving in real time.
- Pivoted from a Confluence blog to a standard page after the blog feature was flagged for decommissioning, and took the guide through review with the manager and two senior colleagues.
- Served as the starting reference point for a new apprentice who joined a few weeks later, reducing onboarding effort on seniors.

## 2. Support ticket tagging analysis and taxonomy setup

- Scoped and clustered an initial batch of inferencing-side support tickets with a teammate, later extended across multiple release lines to a total of roughly 450 tickets analysed.
- Root-caused inflated median close-times (40 to 57 days on some slices) as downstream sign-off lag through a multi-stage ticket lineage, not slow fixes, after triangulating with three senior colleagues; proposed three structural fixes — a handoff-stage SLA with auto-close, per-stage SLAs more broadly, and a classifier-based intake flow.
- Rebuilt the taxonomy in three passes — 22 tags / 89 sub-tags, then 24 tags / 0 sub-tags, then a final locked 12 tags / 0 sub-tags — each pass verified manually against raw data and documented along the way for traceability through review rounds with the manager and support lead.
- Extended the work with the production security lead's team to segregate production vs non-production tickets, and handed the taxonomy off as the base for a bank-wide standardisation effort another team is now carrying forward.
- Published the final taxonomy on the internal wiki with a tag-selection process diagram, briefed the support squad in a dedicated session, and the taxonomy is now live in the non-production support ticket flow.

## 3. Testing: Manual coverage

- Running manual testing on the AIF Service Bench Onboarding application across two user stories, which is the source of truth for the application's behaviour as it onboards new use cases.
- Coordinated progress through a shared tracking sheet and daily checkpoints with the supervising senior, keeping the broader bug-summary view in sync with ticket status throughout.
- Documented test cases and findings along the way for traceability and clean handoff.

## 4. Onboarding pipeline merge conflict initiative

- Took on the engagement after a direct approach from the owning engineer; confirmed scope with the manager with a commitment the primary task would not slip, and secured his approval and KT plan.
- Framed the problem with the owning engineer (preference: avoid the race condition where practical, automate only as fallback), and connected with the colleague maintaining the current parallel-repo workaround to understand the day-to-day mechanism.
- Extended session with a senior surfaced the structural root cause — a single shared repository spans development, staging and production — so no merge-tool change can resolve it alone.
- Shared my understanding and recommended any previously-unseen conflict type be routed to human review rather than auto-merged, given each change propagates to production and the approver carries liability.
- Secondary outcome: a working KT on a repository and pipeline set I previously had no exposure to.

## 5. Cross-squad outreach

- Proactively reached out to other squad leads, with the manager's prior approval, to understand their teams' work and where I could contribute next, in line with his stated intent to rotate me across squads.
- One of these conversations directly surfaced the onboarding pipeline merge conflict engagement, turning the outreach into an actual contribution rather than pure networking.

## 6. Release support

- Supported scheduled production releases alongside the responsible senior, handled incidents as they surfaced during the release window, and raised a vendor ticket for a version/language error so it could be tested and deployed the same day.
- Participated in release-day coordination across multiple teammates handling different parts of the deployment.

## 7. Peer support for a new joiner

- Walked a new apprentice (introduced to me by a senior colleague) through my own onboarding approach, pointed him at the joiners' guide, and unblocked him on specific questions around package installation and internal tooling.
- Explained the support-ticket analysis work to him in enough detail that he could follow team conversations on it.

## 8. Continuous learning

- Progressed through an external AI Engineering course and a cloud administrator certification track, with infrastructure-as-code lined up next.
- Used these actively to close gaps a senior colleague had flagged — networking primitives, service identity, release pipeline stages — rather than as abstract study.
