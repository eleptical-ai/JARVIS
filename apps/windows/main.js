const { app, BrowserWindow, shell } = require('electron');

const JARVIS_URL = 'https://jarvis-zv7efv.v2.appdeploy.ai/';

function openExternalHttps(rawUrl) {
  try {
    const target = new URL(rawUrl);
    if (target.protocol === 'https:' && !target.username && !target.password) {
      shell.openExternal(target.toString());
    }
  } catch (_) {
    // Ignore malformed or non-HTTPS external destinations.
  }
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1280,
    height: 850,
    minWidth: 760,
    minHeight: 600,
    title: 'JARVIS',
    backgroundColor: '#0b1020',
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  });

  win.webContents.on('will-navigate', (event, url) => {
    try {
      const target = new URL(url);
      // Preserve HTTPS identity-provider redirects; block unsafe schemes and credential URLs.
      if (target.protocol !== 'https:' || target.username || target.password) event.preventDefault();
    } catch (_) {
      event.preventDefault();
    }
  });
  win.webContents.setWindowOpenHandler(({ url }) => {
    openExternalHttps(url);
    return { action: 'deny' };
  });
  win.loadURL(JARVIS_URL);
}

app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
