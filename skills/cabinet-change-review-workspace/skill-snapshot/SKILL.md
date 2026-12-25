---
name: cabinet-change-review
description: Review and implement changes to the van cabinet CAD design. Use when changing cabinet dimensions, panels, openings, doors, drawers, the toilet sled, dog platform, plumbing, mounting, components, or related geometry. Identify affected parts and obtain approval for related component or dimensional changes before modifying them, then regenerate and review the CAD and viewer.
---

# Cabinet change review

Use this workflow for design changes in the van-cabinet project. Follow the current project instructions and the user's request. Preserve existing work in the working tree.

## Review the proposed change

1. Inspect `git status --short`, the relevant changes in the working tree, `AGENTS.md`, `README.md`, `parameters.json`, and the affected portions of `build_concept.py`. Consult `COMPONENTS.md`, `TODO.md`, and viewer files when relevant. Treat the current files as the source of truth; confirm dimensions and component selections instead of relying on old session history.
2. Identify the requested change, its purpose, and any missing measurements or decisions. Distinguish approved dimensions and components from provisional envelopes. Ask for information that is needed to design or assess the change.
3. Trace the affected interfaces. Check the relevant panels and openings; full-overlay doors, drawers, hinges, slides and pulls; toilet sled and dog platform; adjacent clearances and access; bed, van, C-pillar and step; plumbing, tank service, and mounting. Consider appearance and the bed's vent-slot style. Check the full range of motion and interactions where applicable, including intermediate positions, rather than assuming endpoint clearance proves the path is clear.
4. Review travel restraints and load paths affected by the change. Consider latches, anti-lift features, slide attachments, cabinet anchoring, tank and toilet retention, plumbing movement, and the specified occupants. Separate modeled features from hardware or structural details that remain unselected or unverified.
5. Present the affected components, proposed related changes, dimensions, and unresolved risks to the user. Obtain approval before changing related design components or dimensions. Approval of the requested component does not by itself authorize changes to related components. If no related changes are needed, say what was checked and proceed with the requested change. Keep any required approval pending until the user answers; do independent review in the meantime.

## Implement and verify

1. Make the approved change in the parameterized source. Preserve unrelated edits and keep reusable scripts in the project. Recheck interfaces if the implementation reveals additional affected components; obtain approval before changing them.
2. Regenerate CAD artifacts with `.venv/bin/python build_concept.py`. Update the website to reflect the design change, then run `npm --prefix viewer run rebuild` to regenerate its model and bundle. Update project documentation when the change affects its claims or instructions.
3. Inspect `concept/validation.json`, the generated drawings and relevant CAD views. Verify the changed geometry, neighboring parts, clearances, access, and relevant stowed and deployed positions. Use intermediate positions where they matter. Capture front, side, and deployed views when they help the user review the change. Record checks that the current model or scripts cannot perform.
4. Check the viewer for the changed geometry and controls. If appropriate, start it with `npm --prefix viewer start` and run `npm --prefix viewer test` while the server is running. Review the resulting screenshots when visual layout or motion matters.
5. Report what changed, what was checked, and what still needs measurement, component selection, physical fit, load, or vehicle validation. Existing CAD checks cover selected modeled geometry and dog-platform positions; they do not establish complete motion clearance, a safe load rating, or vehicle crash retention.
