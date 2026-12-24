// ClearLine Paper Studio for Windows: the same app as the website, in its own window, with everything built in.
const { app, BrowserWindow, Menu, dialog, ipcMain, net, protocol, screen, session, shell } = require('electron');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const HOME = 'app://clearline/';
const ROOT = path.join(__dirname, 'web');
protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true } }]);
app.setAppUserModelId('ClearLine.PaperStudio');

let win = null, ready = false, waiting = [], lastFolder = '';

const isPaper = f => /\.(oapf|oapa)$/i.test(f);
function openFiles(args) {
  for (const f of args.filter(isPaper)) {
    try {
      if (fs.statSync(f).size > 200e6) throw new Error('too large');
      waiting.push({ name: path.basename(f), text: fs.readFileSync(f, 'utf8') });
    } catch (_) { dialog.showErrorBox('ClearLine Paper Studio', `“${path.basename(f)}” could not be opened.`); }
  }
  if (ready && waiting.length && win) win.webContents.send('open-files', waiting.splice(0));
}

const stateFile = () => path.join(app.getPath('userData'), 'window.json');
function savedWindow() {
  try {
    const s = JSON.parse(fs.readFileSync(stateFile(), 'utf8')), a = screen.getDisplayMatching(s).workArea;
    if ([s.x, s.y, s.width, s.height].every(Number.isFinite) && s.x < a.x + a.width - 80 && s.x + s.width > a.x + 80 && s.y >= a.y - 10 && s.y < a.y + a.height - 80) return s;
  } catch (_) { /* first time */ }
  return { width: 1360, height: 900 };
}

function createWindow() {
  const s = savedWindow();
  win = new BrowserWindow({
    ...s, minWidth: 360, minHeight: 420, show: false, title: 'ClearLine Paper Studio', backgroundColor: '#ffffff', autoHideMenuBar: true,
    icon: path.join(ROOT, 'favicon.ico'),
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, sandbox: true, nodeIntegration: false, spellcheck: false }
  });
  if (s.maximized) win.maximize();
  win.once('ready-to-show', () => win.show());
  win.on('close', () => { try { fs.writeFileSync(stateFile(), JSON.stringify({ ...win.getNormalBounds(), maximized: win.isMaximized() })); } catch (_) { /* not important */ } });
  win.on('closed', () => { win = null; ready = false; });

  const wc = win.webContents;
  // Links to websites open in the normal browser. This window never leaves the app.
  const outside = url => { if (/^https:\/\//.test(url)) shell.openExternal(url); };
  wc.setWindowOpenHandler(({ url }) => { outside(url); return { action: 'deny' }; });
  wc.on('will-navigate', (e, url) => { if (!url.startsWith(HOME)) { e.preventDefault(); outside(url); } });
  wc.on('did-start-loading', () => { ready = false; });
  wc.on('context-menu', (_e, p) => {
    if (!p.isEditable && !p.selectionText) return;
    Menu.buildFromTemplate(p.isEditable ? [{ role: 'cut' }, { role: 'copy' }, { role: 'paste' }, { type: 'separator' }, { role: 'selectAll' }] : [{ role: 'copy' }]).popup();
  });
  wc.on('render-process-gone', (_e, d) => { if (d.reason !== 'clean-exit' && win) win.reload(); });
  win.loadURL(HOME);
}

function wireSession() {
  const s = session.defaultSession;
  // The app's own files, and nothing else
  protocol.handle('app', req => {
    const u = new URL(req.url), file = path.normalize(path.join(ROOT, decodeURIComponent(u.pathname) === '/' ? 'index.html' : decodeURIComponent(u.pathname)));
    if (u.host !== 'clearline' || !file.startsWith(ROOT + path.sep) || !fs.existsSync(file)) return new Response('Not found', { status: 404 });
    return net.fetch(pathToFileURL(file).href);
  });
  s.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*', 'ws://*/*', 'wss://*/*'] }, (_d, done) => done({ cancel: true }));
  const allowed = new Set(['fileSystem', 'clipboard-sanitized-write', 'persistent-storage', 'fullscreen']);
  s.setPermissionRequestHandler((_wc, what, done) => done(allowed.has(what)));
  s.setPermissionCheckHandler((_wc, what) => allowed.has(what));
  s.on('will-download', (_e, item) => {
    const name = item.getFilename(), ext = path.extname(name).slice(1).toLowerCase();
    const kinds = { pdf: 'PDF document', odt: 'ODF text document', oapf: 'Open Adapted Paper Format', json: 'ClearLine backup', svg: 'Picture', png: 'Picture' };
    item.setSaveDialogOptions({ title: 'Save', defaultPath: path.join(lastFolder || app.getPath('documents'), name), filters: [{ name: kinds[ext] || 'File', extensions: [ext || '*'] }, { name: 'All files', extensions: ['*'] }] });
    item.once('done', (_e2, state) => {
      if (state === 'completed') lastFolder = path.dirname(item.getSavePath());
      if (win) win.webContents.send('save-done', state === 'completed' ? 'saved' : state === 'cancelled' ? 'cancelled' : 'failed');
    });
  });
}

ipcMain.on('ready-for-files', () => { ready = true; openFiles([]); });
// Prints at true size, with the paper color, on a sheet of the paper's own size
ipcMain.handle('print', (e, size) => new Promise(done => {
  const [w, h] = [size.width, size.height].map(v => Math.round(v * 1000));
  if (!(w > 10000 && h > 10000 && w < 3e6 && h < 3e6)) return done('This paper size cannot be printed.');
  e.sender.print({ silent: false, printBackground: true, margins: { marginType: 'none' }, scaleFactor: 100, landscape: w > h, pageSize: { width: Math.min(w, h), height: Math.max(w, h) } },
    (ok, why) => done(ok || /cancel/i.test(why || '') ? '' : 'Windows could not print this. Check that a printer is set up, or save a PDF instead.'));
}));

const zoom = by => { if (win) win.webContents.setZoomLevel(by ? Math.max(-3, Math.min(7, win.webContents.getZoomLevel() + by)) : 0); };
const MENU = [
  { label: '&File', submenu: [{ label: 'Close', role: 'quit' }] },
  { label: '&View', submenu: [
    { label: 'Zoom in', accelerator: 'Ctrl+Plus', click: () => zoom(0.5) }, { label: 'Zoom in', accelerator: 'Ctrl+=', visible: false, click: () => zoom(0.5) }, { label: 'Zoom in', accelerator: 'Ctrl+numadd', visible: false, click: () => zoom(0.5) },
    { label: 'Zoom out', accelerator: 'Ctrl+-', click: () => zoom(-0.5) }, { label: 'Zoom out', accelerator: 'Ctrl+numsub', visible: false, click: () => zoom(-0.5) },
    { label: 'Normal size', accelerator: 'Ctrl+0', click: () => zoom(0) }, { type: 'separator' }, { label: 'Full screen', role: 'togglefullscreen' }] }
];

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', (_e, argv) => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } openFiles(argv.slice(1)); });
  app.whenReady().then(() => { Menu.setApplicationMenu(Menu.buildFromTemplate(MENU)); wireSession(); createWindow(); openFiles(process.argv.slice(1)); });
  app.on('window-all-closed', () => app.quit());
}
