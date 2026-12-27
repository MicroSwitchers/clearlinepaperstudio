# ClearLine Paper Studio

ClearLine Paper Studio helps educators design their own adapted paper and fillable documents for each learner. It supports visual and motor access for people of all ages, with particular attention to young learners with low vision.

**The built-in papers are examples only.** They show what you can make with the design tools. You can use one as it is, adapt a copy or start from scratch. You never need to find a matching example to create the paper you need.

- **Design:** lined, graph and drawing paper with precise control of spacing, thickness, contrast, color, font and layout
- **Print:** actual size, with exact measurements
- **Fillable documents:** PDF and ODF files with typing fields that match the lines
- **Print Studio:** view an OAPF file or saved paper as it is, and choose its pages, size, line thickness and color for printing, with 1, 2 or 4 pages on a sheet
- **Examples:** see how to use a dashed guide for letter height, a separate box for each answer or two lined columns for spelling practice
- Works offline, can be installed as an app, and keeps everything on your own device
- You can also type, write and draw on the paper in the app, in Write Studio

## Use it

**[Open ClearLine Paper Studio](https://microswitchers.github.io/clearlinepaperstudio/)**

You can also download these files and open `index.html` in a current browser. There is nothing to build or install. Installing it as an app, offline use and automatic updates start working once it is on a web address that begins with `https://`.

## Put it online

This repository is the website: GitHub Pages publishes the `main` branch, so pushing a change updates the live app. To put a copy somewhere else, upload these files to any web host. It works at the top of a website or in a folder of one.

- **GitHub Pages:** put these files in a repository, then choose Settings, Pages, and deploy from the branch.
- **Netlify or Cloudflare Pages:** upload the folder. There is no build command. The `_headers` file holds the settings.
- **Other web hosts:** copy the files over. Hosts that use Apache read the `.htaccess` file.

Files that start with a dot can be hidden on your computer. The app works without them.

**To update it,** upload the new files over the old ones. Open copies show an “Update now” button, and others get the new version the next time they open.

**For a picture on shared links,** some websites need its full address. In `index.html`, find `og:url` and `og:image` and change them to your web address.

**Privacy:** the `Content-Security-Policy` line near the top of `index.html` stops the app from sending anything to other websites. Leave it in place.

Papers are kept by each browser for each web address. To move papers from one place to another, use Settings, Saving, and back up everything.

## Fonts

Paper and app text can use Arial or one of two fonts designed for readers with low vision:

| Font | Made by | License |
|---|---|---|
| [Atkinson Hyperlegible](https://github.com/googlefonts/atkinson-hyperlegible) | Copyright 2020 Braille Institute of America, Inc. | [SIL Open Font License 1.1](fonts/AtkinsonHyperlegible/OFL.txt) |
| [Luciole](https://luciole-vision.com/) | Copyright 2019 Laurent Bourcellier & Jonathan Perez | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ([full text](fonts/Luciole/CC-BY-4.0.txt)) |

Both are used unchanged. Details are in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## Paper files

Papers save in the **Open Adapted Paper Format (OAPF)**, as `.oapf` files. OAPF files open in this app: in the studios to change them, or in Print Studio to view and print them. Any program may read and write the format. Files ending in `.oapa`, the earlier name, still open.

For developers, the [open-adapted-paper-format](open-adapted-paper-format) folder has the [specification](open-adapted-paper-format/SPECIFICATION.md), a schema, a checker, a sample viewer, example files and test files. That folder is licensed under [CC BY 4.0](open-adapted-paper-format/LICENSE.txt). The credit is “Open Adapted Paper Format (OAPF) by ClearLine Paper Studio”.

## Windows desktop app

The desktop app is this same `index.html` in its own window, so both versions make the same files. It is built with Electron and needs no internet. Save, print and open use the normal Windows windows, and `.oapf` files can be opened with it. The desktop app and a browser each keep their own papers. To move papers between them, use Settings, Saving, Back Up Everything.

To build it, run `Build.cmd`. You need Windows, Python, and Electron installed with `npm install -g electron`. Close the app first. The `dist` folder then holds:

- `ClearLine Paper Studio`: the Windows app. Keep the folder together if you move it.
- `ClearLine Paper Studio (web).zip`: the web version, ready to upload.

Each build replaces the last one. The version number comes from `APP_VERSION` in `index.html`.

## License

The app is under the [MIT License](LICENSE). The fonts and the Open Adapted Paper Format folder have their own licenses, described above.
