const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const cp = require('node:child_process');

function browserCandidates(platform = process.platform, home = os.homedir()) {
  if (platform === 'darwin') return ['Google Chrome', 'Microsoft Edge'].flatMap(name =>
    ['/Applications', path.join(home, 'Applications')].map(root => path.join(root, `${name}.app`, 'Contents', 'MacOS', name)));
  if (platform === 'win32') return [
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    path.join(home, 'AppData/Local/Google/Chrome/Application/chrome.exe')];
  return [];
}
function findBrowser() { return browserCandidates().find(fs.existsSync); }
function openBrowser(url) {
  if (process.platform === 'darwin') {
    cp.execFileSync('/usr/bin/open', [url], {stdio: 'ignore'});
    return 'Default browser';
  }
  if (process.platform !== 'win32') throw Error('This launcher supports Windows and macOS.');
  const browser = findBrowser();
  if (!browser) throw Error('Microsoft Edge or Google Chrome is required to open Logo Tool');
  const ps = "$shell=New-Object -ComObject Shell.Application; $shell.ShellExecute($env:LOGO_TOOL_BROWSER,'--new-window '+$env:LOGO_TOOL_URL,'','open',1)";
  cp.execFileSync('powershell.exe', ['-NoProfile','-NonInteractive','-Command',ps],
    {windowsHide:true,stdio:'ignore',env:{...process.env,LOGO_TOOL_BROWSER:browser,LOGO_TOOL_URL:url}});
  return path.basename(browser);
}
function pickerCommand(platform = process.platform) {
  if (platform === 'darwin') return ['/usr/bin/osascript', ['-e',
    'try\nreturn POSIX path of (choose folder with prompt "Choose logo project folder")\non error number -128\nreturn ""\nend try']];
  if (platform === 'win32') return ['powershell.exe', ['-NoProfile','-STA','-Command',
    'Add-Type -AssemblyName System.Windows.Forms; $d=New-Object System.Windows.Forms.FolderBrowserDialog; $d.Description="Choose logo project folder"; if($d.ShowDialog() -eq "OK"){[Console]::Write($d.SelectedPath)}']];
  throw Error('Folder chooser supports Windows and macOS.');
}
async function pickFolder() {
  const [command, args] = pickerCommand();
  const folder = await new Promise((resolve,reject) => cp.execFile(command,args,{windowsHide:true},
    (error,out) => error ? reject(error) : resolve(out.replace(/[\r\n]+$/, ''))));
  return folder ? fs.realpathSync(folder) : '';
}
module.exports = {browserCandidates,findBrowser,openBrowser,pickerCommand,pickFolder};
