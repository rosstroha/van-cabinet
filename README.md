# Van cabinet concept

Review the first layout in [front and interior layout](concept/layout.png), [CAD perspective](concept/isometric.svg), [moving-part preview](concept/review.png) and [front drawing](concept/review.svg). The sink is on the left, with removable greywater below. The toilet and independent dog platform are on the right. Full-overlay birch fronts use grouped diagonal rounded vent slots inspired by the bed.

Overall: 30 W x 18 D x 33 H inches. Height is confirmed; depth remains provisional. Width includes the countertop and closed fronts, with 1/8 inch remaining below the maximum. The countertop and cabinet back align at the wall. A left rear notch accommodates the C-pillar foot, measured 6 inches wide, 4 1/2 inches high and 5/8 inch deep. The notch adds 1/8 inch clearance in width, height and depth. It assumes the foot starts at the left edge, wall plane and finished floor. Verify its actual shape, wall plane, floor height, trim and installation tolerance in the van.

The five movable fronts use 3-inch-wide by 1/2-inch-high openings at their top edges, 2 inches from the right edge. The rounded lower corners follow the finger-pull openings shown in `visual-references/concept-birch.webp`. Opening dimensions and position are parameterized in `parameters.json`.

The back starts 18.94 inches above the floor, matching the height shown on sheet 3 of the bed drawing. Its staggered horizontal mounting slots approximate the drawing; their dimensions and placement are not specified there. Confirm the slots against van structure, washers, wall spacers and accessible fastener locations before fabrication. The upper and lower mounting rails remain provisional.

The cabinet rests on its plywood sides, divider and recessed plinth, with no cabinet feet. One 3-inch toe-kick panel spans both bays and sits 2 inches behind the closed fronts. The divider has a matching lower-front notch so the panel fits across it.

The tank base rests on the floor and stops behind the toe kick. The tank carrier and reserved tank sit on the base. Tank removal must clear the 3-inch toe kick and the access opening; the removal path and tank connections remain unverified.

The lower right toilet drawer has an attached full-width front and provisional KV 8908-16 slide-clearance envelopes. Both pull-outs model 16 inches of travel, 0.75 inches of side clearance, and 3 inches of slide height. Each moving part is 14.5 inches wide by 15.5 inches deep; modeled extended length is 32 inches. The envelopes show installation clearance, not rail-member geometry. The manufacturer prohibits using these slides as a pull-out platform supporting a person, so they do not validate seated toilet use. Floor rollers have been removed. The dog platform matches the toilet drawer footprint. Slide fit, dog-use capacity, attachment, travel restraint, and platform support remain unverified. A 3 1/8 inch face travels with the platform and covers its slide clearance. The upper drawer boxes retain their prior width and position. Two equal-height drawer fronts fill the space above the platform. The 200 lb seated and 45 lb dog figures are design targets, not validated load ratings.

[COMPONENTS.md](COMPONENTS.md) records RV component candidates and manufacturer sources. The model reserves a Thetford 335 toilet, COMET 19 L wastewater canister and Dometic VA930 sink. Components are unapproved bounding boxes. Sink overlap with the solid countertop is intentional: no sink cutout has been approved. Final sink, faucet, drain trap, vent, tank port orientation and disconnects require measurement.

The bed adjoins the RIGHT side when viewed from the front. That side and the center divider include aligned provisional 1.5 inch water-line openings, 3 inches from the wall and 24 inches above the floor. The left exterior side has no water-entry hole. The route passes behind the drawers and above the tank. Its position needs checking against bed structure and concealed services. No matching bed hole is specified. Rear mounting rails reserve attachment areas for either permitted mounting method. Measure the van structure and account for wall contours at each attachment. No attachment drilling pattern is released.

Import `concept/cabinet_stowed.step` or `concept/cabinet_deployed.step` into Fusion 360. They contain separate named solids in millimetres. In the STEP files, x increases right from the left edge, y increases from the front toward the wall, and z increases above the finished floor. Extended parts have negative y coordinates. The `_clearance.step` variants add component bounding boxes. STEP does not preserve a native Fusion parameter timeline. Edit [parameters.json](parameters.json), then rebuild with `.venv/bin/python build_concept.py` to regenerate the design.

Dependencies are listed in [requirements-cad.txt](requirements-cad.txt). For a new environment, create a virtual environment and install those dependencies. All source scripts live in this directory; generated files live in `concept/`.

The panel list and BRep checks establish preliminary geometry and stock-size feasibility only. All panel bounding rectangles fit within a 48 inch CNC width. This is not a nested toolpath or a production cut list: joinery, tool radii, hinge/slide mounting, plywood thickness measurement, crash retention, motion clearances and load validation remain unfinished.

## Browser viewer

Run `npm --prefix viewer start`, then open http://127.0.0.1:8765 to orbit the CAD model, extend the toilet and dog platform, hide panels, and select parts. See [viewer/README.md](viewer/README.md) for controls, rebuild commands and browser verification.
