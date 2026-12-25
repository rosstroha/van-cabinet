# Toilet door attached to the pull-out sled

## Review

This is a plausible way to avoid a swinging door, but the current model does not establish that it will work during use. The design already lists this option as an open question in `TODO.md`; no approval or measurements for it are recorded.

The model has a separate `toilet_hinged_door` panel and a `toilet_sled`. The viewer rotates the door up to 95 degrees and translates the sled independently by up to 18 inches. The viewer forces the door open before translating the sled. The sled is a floor-supported tray with provisional rollers, and the toilet is only a reserved bounding envelope. There is no modeled door-to-sled attachment, latch, handle, retention hardware, occupant posture, or intermediate-clearance check. The validation notes also say full motion and hinge verification is absent.

Attaching the door to the sled would change its motion from rotating in place to translating with the toilet. That removes the swing envelope, but makes the door part of the moving and occupied assembly. A full-height panel could obstruct access or force the seated person to straddle it, depending on toilet orientation and how the door sits relative to the sled. The door and its fasteners would also add moving mass, need positive retention while driving, and need a secure open/use position. The existing model does not resolve these interfaces.

## Affected parts and checks

- **Door and sled:** Determine how the door attaches to the sled, whether it stays vertical, and how it latches in stowed and deployed positions. Check that the assembly clears the opening through the complete 18-inch travel, including the initial movement.
- **Toilet orientation and use:** Confirm the toilet faces the direction that leaves usable seated access with the door attached. Check a full-scale mockup or measured occupant clearance before fixing the door height and position.
- **Sled support and floor path:** Include the door and hardware in the moving load. Confirm the floor is level and clear, and design roller parking restraint and travel retention. The current floor rollers are provisional and have no load rating.
- **Neighboring parts:** Check the lower opening, toe-kick panel that moves with the sled, dog platform above the toilet, drawers, and nearby cabinet fronts through deployment. The dog platform is a separate 12-inch slide; this review does not change it.
- **Vehicle and cabinet interfaces:** Verify the door does not interfere with the bed, van wall, side step, C-pillar clearance, mounting rails, water-line route, or greywater service access. The project files do not provide measured door swing space, final van fit, or a released mounting pattern.

## Decision needed before a design edit

Please confirm whether you want the door attached to the sled, and provide the toilet's intended orientation and the door's intended use position. A measured full-scale mockup or clearance dimensions would resolve the open question about seated access. If the door needs to fold or detach after the sled extends, that is a related mechanism change requiring its own review before implementation.

No CAD, viewer, or other project design files were changed for this review. The checkout already contains multiple modified and untracked project files, so those existing edits were treated as live evidence and left untouched.
