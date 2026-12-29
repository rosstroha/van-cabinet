# Browser viewer

Inspect the cabinet geometry and moving parts in a local browser.

Start from the project directory:

```sh
cd viewer
npm start
```

Open http://127.0.0.1:8765. Drag to orbit, scroll to zoom, and right-drag to pan. Camera buttons and the part selector also work with the keyboard. On phones, open the controls below the model.

Extend the toilet drawer and dog platform independently. The toilet front is attached to the drawer and moves with it. Hide front panels or the countertop to inspect the interior. Toggle part labels to identify every visible cabinet part and reserved component. Leader lines connect each label to its part. Click a part, or select it from the list, to see its dimensions. The separation slider spreads parts for inspection. Reset restores the initial view.

Use **Storage drawers** to extend both boxes and their overlay faces together from 0 to 15″. **Extended** and **Stowed** include both drawers. The preview uses nominal runner travel. The runner and catch envelopes stay fixed. The STEP exports keep the storage drawers closed.

Choose **Engineering → Bed-side water passage**, then **Rear**. Inspect the route below the sled and behind the tank. Select the divider or right side for the bore centers. The curve illustrates clearance, not the bend radius of a selected hose.

Extend **Dog platform** to 15″. Under **Engineering**, choose **Dog deck · MOVENTO and pull-out shelf lock**. The side releases, lock units and synchronization rod move with the shelf. The runner and latch spaces stay fixed. The preview does not simulate latch engagement or lever motion.

Use the door slider to preview the full-height left door opening toward the aisle from its right edge. The pivot illustrates the swing direction. Select **Engineering** to review the divider overlay and remaining space beside the tank. Confirm these with the chosen Euro hinges before drilling.

Choose **View CNC hinge pockets** to isolate the inside face of the door. The hinge edge appears on the left in this view. Download **Door cups DXF (mm)** for the two blind-pocket boundaries. Set pocket depth in CAM and verify the exact hinge before machining.

Choose Rear to see the C-pillar foot and left corner notch. Verify the foot's shape and fit in the van. The component envelopes control also hides the foot.

The selected structural countertop includes a rectangular sink opening. Hide component envelopes and select **Top** to inspect it. The comparison moves the opening with the sink for previews only. Confirm the VA930 template, mounting hardware and top joints before cutting.

## Compare and inspect

Select **Engineering** and choose a storage drawer to highlight its TANDEM runner spaces. Choose the corresponding Southco entry and **Top** to see the rear catch and support. The closed drawer model shows the clearances, not the latch motion or screw locations.

Open **Compare upper supports** for a side-by-side study of construction options. The previews change only the comparison page. The downloadable STEP files, materials estimate and engineering checks describe the current cabinet.

In the main viewer, isolate a selected part, move a section plane through the cabinet, or measure between two surface points. Use the assembled position for clearance measurements. Inspect the highlighted parts for each engineering finding. A check only covers the geometry it describes.

**Materials & decisions** groups panel blanks by thickness and finish. Change the sheet size to compare 48 × 48″ and 48 × 96″ stock. The layout packs rectangles in rows, with the long edges parallel to the sheet length. It estimates stock rather than generating CNC toolpaths. Enter the density of your material to estimate panel weight from CAD volume. The 42 lb/ft³ starting value is an assumption for all panels.

The decision record separates requirements, owner decisions, provisional parts and open questions. Change `decisions.json` only after approval and rebuild the website to publish the record.

## Update the model

After editing the approved CAD parameters, regenerate the model and browser bundle:

```sh
npm run rebuild
```

For interface-only changes, run `npm run build`. On a fresh checkout, install the pinned JavaScript dependencies with `npm ci`. CAD generation also needs the Python environment described in [the project README](../README.md).

All viewer source files and JavaScript dependencies live in this directory. Source files are `viewer.html`, `viewer.css`, `viewer.js`, `export_viewer.py`, `build_viewer.mjs` and `serve_viewer.py`. Generated browser assets live in `dist/`. The viewer uses local assets and serves only that directory on loopback.

Run `npm test` while the server is running to verify loading, selection, orientation, motion, visibility, camera presets and mobile layout. Browser screenshots are saved under `dist/qa-*.png`. Tests use the installed Chromium; set `CABINET_BROWSER_PATH` for another Chromium executable.

## Page plan

Goal: inspect the cabinet in three dimensions. Audience: the cabinet owner and fabricator reviewing the preliminary layout. Content: CAD geometry, motion controls, visibility, part dimensions, downloads and concept status. Open decisions: component approval, finished depth, plumbing, hardware and structural validation.
