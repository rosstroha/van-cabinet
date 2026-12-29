---
name: cabinet-change-review
description: Review or change Sprinter cabinet geometry, openings, hardware, plumbing, mounting, fit, motion, loads or travel restraint. Trace related parts and obtain approval before changing them.
---

# Cabinet change review

1. Run `python3 review.py SCOPE` from the project root (`structure`, `pullouts`, `door`, `plumbing`, `drawers`; omit for overview). Use `pullouts` for the toilet or dog platform. Reuse current evidence. Stale or missing CAD requires fresh validation before relying on measurements.
2. Trace the proposal through shared parts, travel and load paths. Follow affected interfaces even when the baseline is unchanged. Read only relevant parameters, decisions, component notes and CAD sections. Expand for shared inputs or uncertain dependencies. Use [review guidance](references/review.md) for interface checks or specialist assignments.
3. Report evidence, conflicts, unknowns and proposed related edits. Get approval before changing dimensions or related components. Keep dependent edits pending; proceed with independent review. If nothing else changes, name the checks and proceed within scope. Geometry never proves strength, physical fit or crash retention.
4. For approved edits or recording a completed review, follow [verification](references/verify.md). Keep all CAD checks and website verification. For advice alone, stop before edits or regeneration.
