// The only things the page may ask Windows to do
const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('clearlineDesktop', {
  print: size => ipcRenderer.invoke('print', { width: Number(size.width), height: Number(size.height) }),
  onSaved: run => { ipcRenderer.on('save-done', (_e, result) => run(result)); },
  onOpen: run => { ipcRenderer.on('open-files', (_e, files) => run(files)); ipcRenderer.send('ready-for-files'); }
});
