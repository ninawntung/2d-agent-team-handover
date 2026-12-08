const test=require('node:test'), assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
function platformModule(platform, output='/Users/Test User/測試/\n') {
  const calls=[]; const context={module:{exports:{}},process:{platform,env:{}},require(name){
    if(name==='node:child_process') return {
      execFileSync:(...args)=>calls.push(args),
      execFile:(command,args,options,callback)=>{calls.push([command,args,options]);callback(null,output);}};
    if(name==='node:fs') return {existsSync:()=>true,realpathSync:p=>p};
    if(name==='node:os') return {homedir:()=>'/Users/Test User'};
    if(name==='node:path') return platform==='darwin'?path.posix:path.win32;
    return require(name);
  }};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'logo-platform.cjs'),'utf8'),context);
  return {api:context.module.exports,calls};
}
test('macOS default-browser URL passed as one literal argument',()=>{
  const {api,calls}=platformModule('darwin');api.openBrowser('http://127.0.0.1:18765/#test');
  assert.equal(calls[0][0],'/usr/bin/open');assert.equal(calls[0][1].length,1);
  assert.equal(calls[0][1][0],'http://127.0.0.1:18765/#test');
});
test('macOS browser discovery includes system and user installations',()=>{
  const {api}=platformModule('darwin');const paths=api.browserCandidates();
  assert(paths.includes('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'));
  assert(paths.includes('/Users/Test User/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'));
});
test('macOS native folder picker retains spaces and Unicode',async()=>{
  const {api,calls}=platformModule('darwin');assert.equal(await api.pickFolder(),'/Users/Test User/測試/');
  assert.equal(calls[0][0],'/usr/bin/osascript');assert(calls[0][1][1].includes('on error number -128'));
});
test('cancelled folder picker does not authorize a folder',async()=>{
  assert.equal(await platformModule('darwin','\n').api.pickFolder(),'');
});
test('Windows keeps shell browser launch and native folder picker',async()=>{
  const {api,calls}=platformModule('win32','C:\\Test User\\logos\r\n');
  api.openBrowser('http://127.0.0.1:18765/#test');assert.equal(calls[0][0],'powershell.exe');
  assert.equal(calls[0][2].env.LOGO_TOOL_URL,'http://127.0.0.1:18765/#test');
  assert.equal(await api.pickFolder(),'C:\\Test User\\logos');assert.equal(calls[1][0],'powershell.exe');
});
test('unsupported platforms fail explicitly',()=>{
  assert.throws(()=>platformModule('linux').api.pickerCommand(),/Windows and macOS/);
});
