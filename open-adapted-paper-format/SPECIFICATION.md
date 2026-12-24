# Open Adapted Paper Format (OAPF)

**Version 1.0 · File extension `.oapf` · Media type `application/vnd.oapf+json`**

OAPF is a file format for paper that is designed around how a person sees and writes: lined, graph and drawing paper, and whatever someone has put on it. Any program may read and write it.

This document is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Section 13 says what that means.

It is meant to do four things well:

1. **Print the same everywhere.** Sizes are real millimeters.
2. **Keep its meaning.** A row is a row and a graph square is a graph square, not just strokes, so a program can type on the row, color the square, or read both aloud.
3. **Still be readable in thirty years.** It is plain JSON text.
4. **Grow without breaking.** Programs can add things, and older readers still show the page.

The words **must**, **should** and **may** have the meanings given in RFC 2119.

A **writer** is a program that makes OAPF files. A **reader** is one that opens them. Section 10 says what each kind of program has to do. If you are adding OAPF to a program, start with the smallest file below, then section 10, then the test files.

## 1. The file

- An `.oapf` file is one JSON object (RFC 8259) in UTF-8, without a byte order mark. It is not compressed.
- It **must** have the member `"oapf"`, a string holding the version, such as `"1.0"`. A writer **should** put it first, so that the file can be recognized from its first few bytes.
- No object may have the same member twice. Numbers are ordinary JSON numbers, so there is no `NaN` or infinity. Three decimals of a millimeter are plenty.
- The media type is `application/vnd.oapf+json`. It has not been registered with IANA yet.
- All lengths are **millimeters**. The origin is the **top left** corner of the sheet, x goes right and y goes **down**.
- Colors are `#rrggbb`, or `#rrggbbaa` with opacity, in sRGB. Capital and small letters mean the same.
- Dates are RFC 3339 with a time zone, such as `2026-01-31T09:30:00Z`. Languages are BCP 47 tags, such as `en` or `ar`.
- In any text, `\n` starts a new line.
- Member order has no meaning. The order of a list does.
- Ids are case sensitive. Item ids are unique on their sheet, and sheet, pen and resource ids are the names of members.

### The smallest useful file

```json
{
  "oapf": "1.0",
  "title": "Three thick lines",
  "sheets": {
    "a": {
      "size": { "width": 215.9, "height": 279.4 },
      "pens": { "main": { "color": "#000000", "width": 1 } },
      "items": [
        {
          "type": "ruling", "id": "rows", "name": "Writing lines",
          "box": { "x": 0, "y": 20, "width": 215.9, "height": 90 },
          "rows": { "count": 3, "height": 30 },
          "lines": [{ "at": 1, "pen": "main", "role": "base" }]
        }
      ]
    }
  },
  "pages": [{ "sheet": "a" }]
}
```

## 2. The document

| Member | Type | Meaning |
|---|---|---|
| `oapf` | string, required | Format version, `major.minor` |
| `kind` | string | `paper` (default), `template` (meant to be copied before use) or `collection` (section 7) |
| `id` | string | Stays the same for the life of the document, in every saved version. A UUID is suggested. A copy gets a new one |
| `derivedFrom` | string | The `id` of the document this one was made from, when a program changed it into something of its own (section 10) |
| `title` | string | Shown to people |
| `folder` | string | Where it is filed. `/` separates levels: `Math/Graphs` |
| `tags` | list of strings | Words to find it by |
| `description` | string | What it is for |
| `language`, `direction` | string | Language of the document. Direction is `ltr` (default) or `rtl` |
| `created`, `modified` | date | `modified` changes with every change to the document |
| `generator` | object | `name` and `version` of the program that wrote it |
| `authors` | list | Objects with `name` |
| `license`, `source` | string | The license of this paper, best as an SPDX name such as `CC0-1.0`, and where it came from |
| `sheets` | object | Printed designs, by id (section 3) |
| `pages` | list | The pages, in order (section 5) |
| `resources` | object | Pictures, by id (section 4.7) |
| `extensions` | object | Section 8 |
| `requires` | list of strings | Extensions without which the file makes no sense (section 8) |

A **sheet** is what comes out of the printer. A **page** is one sheet of paper, with what a person put on it. Fifty pages of the same paper share one sheet.

## 3. Sheets

| Member | Type | Meaning |
|---|---|---|
| `size` | object, required | `width` and `height` as the paper is held, so landscape is wider than high. Optional `name`, such as `US Letter`, for people only |
| `color` | color | Paper color. Default `#ffffff` |
| `font` | object | `family`: a list of font names, best first. Default is a plain sans serif. See Fonts below |
| `description` | string | The whole sheet in words, for people who do not see it |
| `pens` | object | Named line styles |
| `items` | list | What is printed, painted in order |

### Fonts

`"font": { "family": ["Atkinson Hyperlegible", "Arial", "Helvetica", "sans-serif"] }`

The font applies to all words on the sheet, printed or written. The first name is often a font chosen because a person can read it, so a program should use it when it can, and otherwise the next name it has. Fonts are named, not carried in the file. A program that uses another font measures the words again, and makes a line of words smaller rather than let it run past its place.

### Pens

`{ "color": "#000000", "width": 0.7, "dash": [2.8, 1.75], "cap": "round" }`

`width` is in millimeters. `dash` is lengths of line and gap in turn, repeating; without it the line is solid. `cap` is `butt` (default) or `round`. Wherever a pen is asked for, give the name of one in `pens`, or a pen object. A line is centered on its position, so a 1 mm line at y = 20 covers 19.5 to 20.5.

## 4. Items

Every item has a `type`. All of them may also have:

| Member | Meaning |
|---|---|
| `id` | Unique on the sheet. Required if a page puts something in the item |
| `name` | A short name, such as `Writing lines` |
| `description` | What it looks like, in words. Programs **should** give this to screen readers |
| `role` | What it is for, such as `heading`, `field-label`, `page-number`, `border`, `margin` |
| `fallback` | A list of `text`, `line`, `rect`, `path` and `ellipse` items to paint when a reader does not know the type |

### 4.1 Plain shapes

| Type | Members |
|---|---|
| `line` | `from` `[x, y]`, `to` `[x, y]`, `pen` |
| `rect` | `x`, `y`, `width`, `height`, `pen`, `fill` (color). `of`: the id of the item it frames |
| `ellipse` | the same as `rect`: the ellipse that fits that box |
| `path` | `d`: SVG path data in millimeters, `pen`, `fill` (nonzero rule) |

A shape without a `pen` has no outline, and one without a `fill` is not filled.

### 4.2 `text`

`text`, `x`, `baseline`, `size`, `weight` (400 or 700), `align` (`left`, `center` or `right`: which part of the text is at `x`), `color`.

`size` is the type size in millimeters (1 point = 0.35278 mm). In `text`, `{page}` stands for the page number and `{pages}` for the number of pages.

### 4.3 `field`

A place for a short answer, such as a name. It paints nothing itself.

`purpose` says what belongs there: `name`, `date`, `title`, or any other word. `box` is the area to press or tap. `writing` says how typed words sit (4.8).

### 4.4 `ruling`

Rows to write on.

| Member | Meaning |
|---|---|
| `box` | The area of the rows |
| `rows` | `count`, `height`, and `gap` between rows (default 0) |
| `lines` | The lines each row has: `at` is how far down the row, from 0 (top) to 1 (bottom), with a `pen` and a `role` (`base`, `top` or `guide`). `"rows": "first"` puts it in the first row only |
| `ends` | Upright lines closing each row: `left` and `right`, each a pen |
| `verticals` | Lines down all the rows: `x`, `pen`, `role` |
| `writing` | How typed words sit in a row (4.8). `baseline` is measured from the top of the row |
| `margin` | Room for notes beside each row, divided into `parts` (default 1). `x`, `width`, `size`, `color`, `lineHeight`. `y` and `height` place the first part, from the top of the row, and each later part is `height` lower. `pen` draws a line from the left of `box` to the first of `verticals`, at each 1/`parts` of the row |

The top of row *n* is `box.y + (n − 1) × (rows.height + rows.gap)`. Rows count from 1.

### 4.5 `grid`

Graph paper.

| Member | Meaning |
|---|---|
| `box` | The area the grid lines cross |
| `origin` | `[x, y]` of the top left corner of the first square |
| `columns`, `rows` | How many squares |
| `cell` | `width` and `height` of a square |
| `pen` | The grid lines |
| `major` | Heavier lines: `pen`, and which `columns` and `rows` lines, counted from 0 at the left and top |
| `axes` | `column` and `row` of the lines the axes lie on, and a `pen`. `arrow` `{length, width}` puts a filled arrowhead at all four ends, with its tip on the edge of `box` and the axis starting half an arrowhead in. `dot` is the radius of a dot where they cross |
| `labels` | Numbers: `text` items without a type. `background` is a box with a `color` painted behind it |
| `writing` | An area for notes (4.8) |

Grid line *i* is at `origin.x + i × cell.width`, for *i* from 0 to `columns`, and it runs the whole height of `box`. Paint grid lines, then major lines in place of the ordinary ones, label backgrounds, labels, then axes.

### 4.6 `space`

Empty room. `purpose` is `drawing` or `empty`. It has a `box`, and may have `writing`. It paints nothing.

### 4.7 `image`

`x`, `y`, `width`, `height`, `resource` (an id in the document's `resources`) and `description`, which **must** be present and may be empty only for decoration.

A resource is `{ "type": "image/png", "data": "<base64>" }`. The types allowed are `image/png`, `image/jpeg` and `image/svg+xml`. An SVG **must not** hold scripts or links to anything outside itself. The picture is made as large as fits in its box without changing its shape, and centered there.

### 4.8 `writing`: where typed words go

| Member | Meaning |
|---|---|
| `x`, `width` | Left edge and room for words |
| `size`, `color` | Type size and color |
| `baseline` | For one line of words. If the words are wider than `width`, make them smaller until they fit |
| `y`, `height`, `lineHeight` | For an area of words, instead of `baseline`. Wrap at `width`. Words too long for a line are broken. The first baseline is at `y + 0.95 × size`, and each next one is `lineHeight × size` lower (default 1.2). Leave out lines that do not fit in `height` |

## 5. Pages

| Member | Meaning |
|---|---|
| `id` | Optional name of the page |
| `sheet` | Id of the sheet, required |
| `description` | What is on the page, in words |
| `content` | What was put on the page, painted in order |

A page's content never changes the printed sheet.

| Type | Members |
|---|---|
| `text` | `in`: the item it is typed in. `row` for a ruling. `"place": "margin"` with `row` and `part` for a margin. `text` |
| `fill` | Colored graph squares. `in`: a grid. `color`. `cells`: column and row of each square in turn, `[column, row, column, row, …]`, from 0 at the top left |
| `ink` | Handwriting. `points`, `pen`, `tool` (`pen` or `highlighter`), and `channels` (below) |
| `line`, `arrow` | `from`, `to`, `pen`. An arrow has its tip at `to`. `head` is the length of its two strokes, each 0.5 radians from the shaft |
| `rect`, `ellipse` | `from`, `to`: opposite corners, in any order. `pen` |
| `dot` | `at`, `radius`, `color` |
| `label` | Words placed anywhere: `at` (top left), `width`, `text`, `size`, `color`, `padding` `[x, y]`, `lineHeight`. Wrapped as in 4.8 |
| `note` | The same, on a card with a `background` and a `pen`. The card is as high as its words and padding need |

Ink is joined with round caps and corners. **`points`** is one flat list of numbers. Unless `channels` says otherwise it is x and y in turn. `"channels": ["x", "y", "pressure", "time"]` means four numbers for each point. `x` and `y` come first, `pressure` is 0 to 1, `time` is milliseconds from the start of the stroke, and `tiltX` and `tiltY` are degrees. A reader ignores channels it does not know, but must count them. A stroke with one point is a dot.

### Painting order

1. The paper color.
2. Content with `"layer": "under"`, such as a highlighter.
3. All `fill` content.
4. The sheet's items.
5. `text` content.
6. The rest of the content, except notes and labels.
7. Notes and labels.

So color never hides a grid line, and a line never hides handwriting.

## 6. Accessibility

This format exists for people who are blind or have low vision, so these are part of it, not extras.

- A writer **must** give each `ruling`, `grid`, `space`, `field` and `image` a `name` or a `description`.
- A writer **should** give each sheet a `description`, and each page with content one too.
- Meaning **must not** be carried by color alone where words can carry it too. `description`, `role` and `name` are there for that.
- A reader **should** offer the items in order, by name, with the rows of a ruling and the squares of a grid reachable from the keyboard.
- A reader **should** let people change colors and sizes on the screen without changing the file.

## 7. Collections

A `collection` holds many documents in one file, for a backup or to share a set. It has `documents`, a list of complete documents, and no `sheets` or `pages` of its own.

A collection **must not** hold another collection.

When the same `id` is already present, a program **should** keep the one with the later `modified`, and **should not** discard the other without a way to get it back.

## 8. Growing the format

**Versions.** Version 1.1 may add to 1.0 but not change it. A reader for 1.x **must** open any 1.y file and **must** refuse a file with a different major version, saying why.

**Unknown things.** A reader **must** ignore members it does not know. It paints the `fallback` of an unknown item, or skips it and tells the person that something could not be shown.

**Extensions.** Any object may have `extensions`: an object whose keys are `name:thing`, such as `clearline:design`. `name` is your program or project, in small letters. Use one that nobody else would, and describe your extensions somewhere people can find. An item or content `type` of your own is written the same way, such as `example:music-staff`, and **should** have a `fallback`. Names without a colon belong to this specification. An extension describes the object it sits on, and never replaces the plain members: a file must look right to a reader that ignores every extension.

**`requires`** lists extensions a reader must know to open the file at all. A reader that does not know one of them **must** refuse the file and say which. Avoid it.

**Changing the specification.** Something in use is never given another meaning. A new minor version only adds members, types and values, each with a default or fallback that keeps older readers right. Anything else needs a new major version. Every version lists its changes in section 13, and comes with test files for them.

## 9. Safety

- A file never contains programs. A reader **must not** run anything found in it.
- A reader **must not** fetch anything from a network because of a file.
- A reader **must** treat every value as untrusted: check numbers, limit sizes, and show text only as text.
- Files can hold a person's name and handwriting. Programs should say so before sharing them.

## 10. What each kind of program has to do

A program can do one of these jobs or several. Say which, for example "OAPF 1.0 viewer and importer".

### Writer

1. **Must** make files that `check_oapf.py` finds correct.
2. **Must** give the plain members everything needed to paint the page, and not leave it to its extensions.
3. **Must** follow the first rule of section 6, and **should** follow the others there.
4. **Should** give each document an `id`, a `title`, `modified` and `generator`.

### Viewer

Shows or prints the pages as they are.

1. **Must** open every file in `tests/open`, refuse every file in `tests/refuse` and say why, and carry on with every file in `tests/faulty`.
2. **Must** paint in the order of section 5, at the real size when printing.
3. **Must** follow section 9.
4. **Should** follow the reader rules of section 6.

### Editor

Opens a file, lets people change it and saves the same document. As a viewer, and also:

1. **Must** keep the `id`, and give `modified` the time of the change.
2. **Must** keep everything it did not change, including members, content and extensions it does not know.
3. **Must** drop extensions it does not know from an object it did change, since they may no longer be true. This does not go for the document itself, whose extensions are kept.

### Importer

Turns a file into its own kind of document, as closely as it can. Many programs cannot keep every detail, and that is allowed when they are honest about it.

1. **Must** tell the person that the result may differ, and **must not** write over the file.
2. **Must** give the result a new `id` when it was rebuilt from another program's design, and **should** put the first one in `derivedFrom`.
3. **Must** keep `description`, `language`, `direction`, `tags`, `authors`, `license`, `source` and the document's extensions, and write them back.
4. **Must** follow section 9, and refuse the files in `tests/refuse`.

## 11. Defaults and faults

### When a member is left out

| Member | Default |
|---|---|
| `kind` | `paper` |
| `direction` | `ltr` |
| sheet `color` | `#ffffff` |
| `font` | a plain sans serif |
| pen `dash`, `cap` | solid, `butt` |
| any `color` of words | `#000000` |
| text `weight`, `align` | `400`, `left` |
| rows `gap` | `0` |
| `rows` of a ruling line | `all` |
| `parts` of a margin | `1` |
| `lineHeight` | `1.2` in `writing`, `1.25` in a `label` or `note` |
| `padding` | `[0, 0]` |
| `head` of an arrow | `4` |
| `channels` | `["x", "y"]` |
| `tool` | `pen` |
| `layer` | painted in its usual place |
| an item without `writing` | nothing can be typed there |

### When something is wrong

A reader **must** refuse the whole file when:

- it is not JSON, or has no `oapf` member
- its major version is not one the reader knows
- it `requires` an extension the reader does not know
- no page has a sheet with a size

For any other fault, such as a missing pen, an unknown item id or a list of the wrong length, a reader **must** leave out that part only, show the rest, and tell the person that something could not be shown.

### Sizes to expect

A reader **should** cope with a file of 20 MB, 200 pages, 1,000 items on a sheet and 100,000 numbers in one ink stroke. It **may** refuse more, or show part of it, when it says so.

## 12. What comes with this specification

| File | What it is |
|---|---|
| `oapf.schema.json` | A JSON Schema (2020-12) of the format |
| `check_oapf.py` | Checks files with the schema, and for what a schema cannot say, such as whether a pen that is asked for exists. Needs only Python. `python check_oapf.py paper.oapf` |
| `oapf_to_svg.py` | A small viewer, written from this document alone, that turns any page into an SVG picture |
| `examples/` | Real files |
| `tests/` | Files to try a reader with. `tests.json` says what should happen with each, and why |
| `LICENSE.txt` | The license (section 13) |

When this document and a program disagree, this document is right.

### Details for registering the type

| | |
|---|---|
| Type name | `application` |
| Subtype name | `vnd.oapf+json` |
| Parameters | none |
| Encoding | UTF-8 |
| File extension | `.oapf` |
| Fragment identifiers | as for `+json` (RFC 6839) |
| Security | section 9 |

## 13. License

This specification and everything in its folder are licensed under **Creative Commons Attribution 4.0 International** ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Anyone may share and change them for any purpose, also commercially, by giving credit, linking to the license and saying what was changed. The credit is:

> Open Adapted Paper Format (OAPF) by ClearLine Paper Studio, CC BY 4.0

This covers the documents and programs here, not the use of the format. A program may read and write OAPF files, and a person may make and share papers in it, without credit or permission. Each paper belongs to whoever made it, and can name its own `license`.

## 14. History

**1.0** (December 2026). First version. While it was being written the format was called OAPA: those files end in `.oapa` and have the member `oapa` in place of `oapf`, and are otherwise the same. A reader **may** open them. A writer **must not** make them.
