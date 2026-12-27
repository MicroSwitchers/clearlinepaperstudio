# ClearLine Paper Studio workflow review

December 26, 2026 · Working version based on 2.17.0

## Retest after fixes

The nine numbered entries below record the original problems and reproduction steps. All nine were addressed in the working version. These were the results in isolated Chrome sessions with synthetic student data.

| Test | Result after changes |
|---|---|
| 1. Editable export | With **Include my writing** cleared, the OAPF file contained none of the test answers from visible or removed pages. The original stayed in the library. |
| 2. Profiles | Switching opened a blank paper, cleared undo and print state, and kept the first profile's answers unchanged. Creation, reload, switching back and deletion were tested. Profiles are still accessible to anyone using the app. |
| 3. Home printing | Chrome's print rendering showed only instructions to select a paper. No library entries or answers appeared. |
| 4. Print source | The top Print Studio tab showed the three-page edited paper after previously viewing Shopping List. |
| 5. Filtered pages | Switching from Odd to This one on page 3 kept page 3. The downloaded PDF contained its unique test answer. |
| 6. PDF forms | Checked 474 fields across all 25 default Letter examples. No intersections, empty rectangles, duplicate field names within a document or fields outside the page were found. |
| 7. Long answers | **Continue on new pages** placed lines 1–16 on the original page and 17–24 on the next. Undo, redo and reload preserved the text and corresponding page count. |
| 8. Writing size | The paragraph flowed onto two pages at 69.5 pt throughout. Printing with unresolved overflow was blocked. Blank output remained available. |
| 9. Large text | At 360 × 740 and 200% app text, **Go to paper** brought the page into view. Return controls focused the drawing tab or design controls. The shortcuts take their own space instead of covering other controls. |

Also tested an imported paper with 62 mm spacing, a 32 mm gap and 5% opacity. The controls now reflect those values. All 100 example downloads passed basic file checks again. The splash screen matched the original at all three widths.

## Sharing and classroom use

Use a clean example or a template without student answers when sharing an editable file. Check the downloaded copy before sending it. For printing an example, choose **View and print**, check the title and page count, then print from Print Studio. Use separate browser profiles or device accounts when students must have separate workspaces.

## Original findings and reproduction steps

### 1. An editable download can include answers the user excluded

In Handwriting Practice, make three pages and type different words on each. Reduce the paper to one page. In File, clear **Include my writing** and download an OAPF. Reopen the file, then increase the page count to three.

The first page still had the test name and answer. The other answers were recoverable by adding the pages back. The file stored them in `clearline:not-on-page`. The same checkbox excluded test writing from the print PDF, fillable PDF and ODT in the three-page test.

The File menu handler for `btn-dl-oapf` passes the writing regardless of the checkbox. Check both visible content and stored extras, including text descriptions, ink, labels, notes and filled squares. Test by opening the result in a fresh browser profile. Preserve the original work in the library.

### 2. Switching student profiles leaves the previous paper open for editing

Save a paper under the default profile. In Write Studio, open Settings, select the saving tab, add a profile and close Settings. Type a change. Return to the original profile and reopen its saved paper.

The new profile's library was empty, but the editor still showed the original work. The edit made in the new profile saved to the original profile's paper. In `wireProfiles`, changing the active profile redraws Home. The open document stays active and `findPaper` searches every profile.

Save pending edits before switching, then clear or restore the new profile's editor, undo history, print selection and draft. Test switching, creating, deleting and reloading profiles. Explain that local profiles do not provide access control.

### 3. Browser printing from Home can expose unrelated work

Create a three-page paper with a distinctive test name, go Home and preview Shopping List. Use browser printing while the preview is open. In Chrome's print rendering, the resulting ten pages contained the Home screen, saved work and the previously open three-page paper. The test name appeared on pages 1, 7 and 8. Page totals can vary with the library and window size.

The print stylesheet hides the preview dialog but leaves `.home-view` printable. The `beforeprint` handler prepares the editor's paper. Restrict printing to an explicit document, exclude Home from print, and test both keyboard and browser-menu printing with a different document open in the editor.

## Paper selection and printing

### 4. Print Studio can reopen a different paper

Use **View and print** on Shopping List. Return Home, change the design of Handwriting Practice to three pages, type on it and select the top Print Studio tab. The title still read Shopping List, one page. The tab reuses `ps.source` in `setAppView`. Opening the editor's Print dialog and going to Print Studio from there explicitly selects the current paper.

Make the target clear when moving between studios. Test after opening an example, saved paper and external file.

### 5. Choosing “This one” after filtering can print a different page

Use three pages with unique words. Select **Odd**, go to page 3, then select **This one**. The preview changed to page 2 and the exported PDF contained page 2's word. The filtered list position in `ps.at` is reused against the complete list. Preserve the displayed source page when changing the filter. Also test reverse order and multiple pages per sheet.

### 6. Two fillable examples have overlapping typing fields

Inspect the widget rectangles in the default US Letter fillable PDFs. Wide + Dotted Half had seven adjacent pairs overlapping by about 5.8 mm vertically. Split Draw & Write had four pairs overlapping by about 4.8 mm. A click in the overlap may select an unintended row depending on the PDF viewer.

In `buildPdfBytes`, single-line field height is 1.24 times the font size. Constrain the interaction area to the row while preserving baseline placement and letter tails. Verify in multiple PDF viewers.

## Writing and low vision

### 7. Long answers can be silently cut off

Open Split Draw & Write in Write Studio. Paste 24 short numbered lines in the drawing area's text box. Download the print PDF with writing included. The PDF contained only lines 1 through 16. The app reported a successful download. The source retained the full answer.

In `addWritingGroups`, wrapped text is sliced to fit the available height. Warn before export, identify the affected page and box, and offer a way to make room. Check margin notes as well.

### 8. The final line can become dramatically smaller

Paste “We went to the park and saw a little dog. ” five times into the first writing row of Handwriting Practice. The exported first six lines were 69.5 pt. The last line was 10.6 pt. The app gave no visible warning at export.

`flowRow` stops at the end of the section and `fitSize` scales the remaining text to fit. Offer another page or section and flag any reduction below the user's readable size.

### 9. Large text creates a long route to the paper on phones

At a 360 by 740 CSS pixel viewport with App Text Size set to 200%, the Draw toolbar alone was about 750 pixels tall. The paper started about 1,546 pixels below the top. In Design Studio the floating Go to paper button covered part of the line-options description while scrolling. This is a usability concern. No horizontal page overflow was detected in the tested views.

Provide a direct route between drawing controls and paper and reserve room for floating controls. Test with touch and magnification.

## Coverage and limits

- Compared the splash screen against Git commit `a3ddaaa` at 1280, 800 and 360 pixels wide, each 760 pixels high, with animations disabled. The screenshots matched exactly.
- Used isolated Chrome sessions and synthetic writing. Tested editing, automatic saving, reload, writing undo and redo, switching profiles, downloading, reopening, page selection and browser print rendering.
- Downloaded all four formats for all 25 examples. Opened the 50 PDFs with PyMuPDF, parsed the XML in the 25 ODT packages and parsed the 25 OAPF files as JSON. These checks establish basic file readability. They do not establish visual fidelity in every viewer.
- Verified a three-page paper printed two pages per sheet with two collated copies in browser print rendering. The PDF download contained one set of two sheets.
- No physical printer, real student data, live screen reader, touch device, packaged desktop app or non-Chromium browser was used. Test those separately before classroom deployment.
