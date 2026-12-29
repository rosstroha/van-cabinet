# Van cabinet concept

Review the first layout in [front and interior layout](concept/layout.png), [CAD perspective](concept/isometric.svg), [moving-part preview](concept/review.png) and [front drawing](concept/review.svg). The sink is on the left, with removable greywater below. The toilet and independent dog platform are on the right. Full-overlay birch fronts use grouped diagonal rounded vent slots inspired by the bed.

Overall: 30 W x 18 D x 33 H inches. Height is confirmed; depth remains provisional. Width includes the countertop and closed fronts, with 1/8 inch remaining below the maximum. The countertop and cabinet back align at the wall. A left rear notch accommodates the C-pillar foot, measured 6 inches wide, 4 1/2 inches high and 5/8 inch deep. The notch adds 1/8 inch clearance in width, height and depth. It assumes the foot starts at the left edge, wall plane and finished floor. Verify its actual shape, wall plane, floor height, trim and installation tolerance in the van.

All six fronts use ¾″ stock. The full-height left door covers the sink and greywater bay. It hinges on the right at the center divider. Its top finger pull starts 2″ from the left edge. The four pull-outs have matching pulls 2″ from the right. Each opening measures 3″ × ½″ and has rounded lower corners.

The ½″ sides extend 16 15/16″ from the wall, leaving a provisional 1/16″ gap behind the fronts. The door preview rotates around its right front edge. Confirm the actual hinge path, tank removal and travel latch before drilling.

The [hinge cup DXF](concept/door_cups_mm.dxf) contains two pocket boundaries in millimetres for the screw-on Blum CLIP top 110° 71T3550. Lay the door **inside face up**, top away from you, with the hinge edge on your left. Set XY zero at the bottom-left corner. The centers are 20.5 mm from the hinge edge, 120 mm from the bottom and 180 mm from the top. Adjust those end offsets in `parameters.json`.

In CAM, clear each 35 mm circle as a **13 mm deep flat-bottom pocket** from the inside surface. The DXF contains no cutter compensation, screw holes or toolpaths. Check [plate fit](COMPONENTS.md) and test a scrap of the measured door stock before machining.

The back starts 18.94 inches above the floor, matching the height shown on sheet 3 of the bed drawing. Its staggered horizontal mounting slots approximate the drawing; their dimensions and placement are not specified there. Confirm the slots against van structure, washers, wall spacers and accessible fastener locations before fabrication. Both lower rails brace the cabinet only.

The countertop projects ¼″ beyond the closed fronts and sits flush with both sides. The fronts sit 17¾″ from the wall. The fixed 3″ toe kick spans both bays, 2″ behind the countertop edge and 1¾″ behind the closed fronts. The sides and notched divider rest on the floor.

Each upper drawer has a separate ¾″ overlay face and a ½″ plywood box. Seat the inner front and back in the side rabbets. Capture the bottom in grooves on all four edges. The joints engage 3/16″. The 305 mm box leaves 11.01″ of usable depth. Test-fit the runner and clip before cutting the inner front reliefs. Confirm the overlay fasteners before drilling.

Each storage drawer uses 12″ Blum TANDEM plus BLUMOTION undermounts and a separate concealed Southco catch. The drawer backs have runner notches and hook bores. The 13 mm bottom recess leaves about 1.49″ of usable height inside the box. See [hardware and test-fit requirements](COMPONENTS.md#upper-storage-drawers) before machining.

The viewer shows both storage drawers closed. Hide the front panels to see the inner fronts. Isolate an inner front and choose **Rear** to inspect the bottom groove. Under **Engineering**, select a TANDEM or Southco entry to highlight the installation space. The clearance STEP files include the runner, catch and support envelopes. The supports are provisional and excluded from the plywood estimate.

The tank base rests on the floor and stops behind the toe kick. The tank carrier and reserved tank sit on the base. Tank removal must clear the 3-inch toe kick and the access opening; the removal path and tank connections remain unverified.

The lower right toilet drawer has an attached full-width front and provisional KV 8908-16 slide-clearance envelopes. Both pull-outs model 16 inches of travel, 0.75 inches of side clearance, and 3 inches of slide height. Each moving part is 14.5 inches wide by 15.5 inches deep; modeled extended length is 32 inches. The envelopes show installation clearance, not rail-member geometry. The manufacturer prohibits using these slides as a pull-out platform supporting a person, so they do not validate seated toilet use. Floor rollers have been removed. The dog platform matches the toilet drawer footprint. Slide fit, dog-use capacity, attachment, travel restraint, and platform support remain unverified. A 3 1/8 inch face travels with the platform and covers its slide clearance. The upper drawer boxes retain their prior width and position. Two equal-height drawer fronts fill the space above the platform. The 200 lb seated and 45 lb dog figures are design targets, not validated load ratings.

The ¾″ structural countertop ties the sides, back and divider together without separate upper boards. Its provisional 272 × 372 mm opening leaves about 1.20″ in front and 2.16″ behind. Confirm the template, rim support and clip clearance after sink selection. Confirm top material and panel joints before cutting. Removing the top also removes the upper brace.

[COMPONENTS.md](COMPONENTS.md) records the component candidates. The model reserves a Thetford 335 toilet, COMET 19 L wastewater canister and Dometic VA930 sink. The sink envelope uses the opening through the countertop and reserves the full outer footprint below it. Confirm the actual bowl, clips, faucet, trap, vent, tank ports and disconnects before fabrication.

The bed adjoins the RIGHT side when viewed from the front. That side and the center divider include aligned provisional 1.5 inch water-line openings, 3 inches from the wall and 24 inches above the floor. The left exterior side has no water-entry hole. The route passes behind the drawers and above the tank. Its position needs checking against bed structure and concealed services. No matching bed hole is specified.

Fasten the cabinet to the van wall through the back slots with long screws or bolts and large washers. Drive vertical floor screws through the permanent tank base and the right floor strip. Pocket-screw the strip to the divider and right side directly behind the toe kick. Measure the van structure and account for wall contours at each attachment. No attachment drilling pattern is released.

Import `concept/cabinet_stowed.step` or `concept/cabinet_deployed.step` into Fusion 360. They contain separate named solids in millimetres. In the STEP files, x increases right from the left edge, y increases from the front toward the wall, and z increases above the finished floor. Extended parts have negative y coordinates. The `_clearance.step` variants add component bounding boxes. STEP does not preserve a native Fusion parameter timeline. Edit [parameters.json](parameters.json), then rebuild with `.venv/bin/python build_concept.py` to regenerate the design.

Dependencies are listed in [requirements-cad.txt](requirements-cad.txt). For a new environment, create a virtual environment and install those dependencies. All source scripts live in this directory; generated files live in `concept/`.

The panel list and BRep checks establish preliminary geometry and stock-size feasibility only. All panel bounding rectangles fit within a 48 inch CNC width. This is not a nested toolpath or a production cut list: joinery, tool radii, hinge/slide mounting, plywood thickness measurement, crash retention, motion clearances and load validation remain unfinished.

## Review a design change

Run `python3 review.py` for changed inputs, review status, clearances and unresolved checks.
Use `python3 review.py pullouts` for the toilet and dog platform. Other scopes: `structure`, `door`, `plumbing`, `drawers`.
Follow shared interfaces into adjacent scopes. A stale or missing report needs a rebuild before you rely on its measurements.

Check [requirements, decisions and open questions](decisions.json) and verify the finished van, fittings and hardware.
Treat component boxes as reserved space, not purchase approvals.

1. For upper bracing, open **Compare upper supports** in the viewer. Test the current sink position first. Preview controls leave the cabinet and STEP files unchanged.
2. Inspect the affected parts in the main model. Check the engineering findings in [validation.json](concept/validation.json). An unknown result needs a measurement or a physical check. A geometry pass does not establish structural strength.
3. Open **Materials & decisions** to estimate panel weight and stock. Confirm related panel, component and dimension changes before updating the design. Record approved choices in `decisions.json`.
4. Regenerate with `npm --prefix viewer run rebuild`. Review the drawings, CAD, engineering findings and browser controls before accepting the change.
5. After reviewing a scope, run `python3 review.py SCOPE --record "Evidence, assumptions and remaining checks"` with your findings. Commit the resulting `reviews/SCOPE.json` with the design. Each record replaces that scope's previous review. Recording never grants approval or clears warnings.

The command compares dimensions, CAD sources, component notes, decisions and engineering findings with the last review.
Update `COMPONENTS.md` or `decisions.json` when hardware, materials or field measurements change.
Shared or unrecognized inputs reopen all scopes. Every CAD build still runs the complete validation.

## Browser viewer

Run `npm --prefix viewer start`, then open http://127.0.0.1:8765 to orbit the CAD model, extend the toilet and dog platform, hide panels, and select parts. See [viewer/README.md](viewer/README.md) for controls, rebuild commands and browser verification.
