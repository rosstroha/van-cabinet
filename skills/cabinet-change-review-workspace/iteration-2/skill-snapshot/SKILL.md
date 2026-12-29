---
name: cabinet-change-review
description: Review and implement design changes for the Sprinter van cabinet. Use whenever a requested change could affect cabinet geometry, an opening, door, drawer, toilet sled, dog platform, component, plumbing, mounting, fit, motion, or vehicle travel restraint, even if the request only names one part. Identify affected components and seek approval for related changes before modifying them. Regenerate and review the CAD and website after approved design changes.
---

# Cabinet change review

The cabinet's parts share limited space. A change to one opening, platform, or component can affect neighboring parts, access, and travel restraints. Review those interfaces before editing and preserve existing work.

## Establish the change

- Inspect `git status --short` and relevant diffs before changing or regenerating files. Read `AGENTS.md`, `README.md`, `parameters.json`, and the affected code in `build_concept.py`. Check `COMPONENTS.md`, `TODO.md`, and viewer files where relevant. Use the current project files as the source of truth.
- Identify the requested change, what is already approved, and missing measurements or decisions. Component bounding boxes and provisional dimensions are not component approvals. Ask for information needed to assess or implement the change.
- Respect the cabinet width limit and request approval for dimensional changes as specified in the project instructions. Do not silently change related components to make the requested change fit.

## Trace the effects

Follow the actual geometry and motion around the changed part. For each relevant interface, identify what fits, what conflicts, and what is not modeled or measured. Consider:

- Panels, openings, full-overlay doors, drawers, hinges, handles, slides, and the bed's vent-slot appearance.
- Toilet access and seated support, dog-platform access and support, and the available path for each mechanism. Check interactions through travel, including intermediate positions when applicable. Endpoint clearance alone does not establish a clear path.
- The adjacent bed, van wall, C-pillar, side step, mounting, water-line route, and greywater removal.
- Latches, anti-lift features, anchoring, plumbing movement, retained components, attachments, and load paths during travel and use. Identify which features are modeled and which remain unresolved.

Present affected parts, evidence or proposed checks, related changes, and unresolved decisions. Ask for approval before modifying related design components or changing dimensions. A request to change one component does not automatically approve a change to another. If review finds no related changes, state what was checked and proceed with the requested work. If approval or a measurement is needed, continue independent review but leave dependent edits pending.

## Implement and review

1. Edit the parameterized design only within the approved scope. If implementation reveals another affected component, review it and obtain approval before modifying it. Keep reusable project scripts in the repository.
2. Regenerate the CAD with `.venv/bin/python build_concept.py`. Update the website for the design change and rebuild it with `npm --prefix viewer run rebuild`. Update documentation if its dimensions, component status, or instructions changed. Inspect generated changes so existing work is not silently overwritten.
3. Review `concept/validation.json`, drawings, and relevant front, side, and deployed views. Check affected clearances, access, and motion positions, including intermediate positions where needed. Capture views when they help explain the change. Report checks that the available geometry or scripts cannot perform.
4. Verify the updated viewer and controls. When appropriate, run `npm --prefix viewer start`, then `npm --prefix viewer test` while the server is running. Inspect screenshots when visual layout or motion matters.
5. Report the change, approval received, checks performed, and remaining decisions or limitations. Existing geometry checks do not establish complete motion clearance, physical fit, safe load capacity, or crash retention. Distinguish those checks from physical and structural validation.
