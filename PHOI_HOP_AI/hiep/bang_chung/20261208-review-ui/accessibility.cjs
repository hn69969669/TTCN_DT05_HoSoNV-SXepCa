const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),proc=require('node:child_process'),assert=require('node:assert/strict');
const input=JSON.parse(fs.readFileSync(path.join(__dirname,'browser-input.json'),'utf8'));
const output=path.join(__dirname,'screenshots');fs.mkdirSync(output,{recursive:true});
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'dt05-flow-'));
const child=proc.spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',['--headless=new','--disable-gpu','--disable-extensions','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
const delay=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{let ws,call;try{
 let port;for(let i=0;i<80;i++){try{port=fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split('\n')[0];break}catch{}await delay(150)}assert(port,'Edge startup failed');
 const tabs=await(await fetch('http://127.0.0.1:'+port+'/json')).json();ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let serial=0;
 call=(method,params={})=>new Promise((resolve,reject)=>{const id=++serial;const timer=setTimeout(()=>{ws.removeEventListener('message',receive);reject(Error('CDP timeout '+method))},25000);const receive=e=>{const m=JSON.parse(e.data);if(m.id===id){clearTimeout(timer);ws.removeEventListener('message',receive);m.error?reject(Error(m.error.message)):resolve(m.result)}};ws.addEventListener('message',receive);ws.send(JSON.stringify({id,method,params}));});
 const evaluate=async expression=>{const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value};
 await call('Network.enable');await call('Runtime.enable');const errors=[],httpErrors=[];
 ws.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails);if(m.method==='Network.responseReceived'&&m.params.response.status>=400&&!m.params.response.url.endsWith('favicon.ico'))httpErrors.push({url:m.params.response.url,status:m.params.response.status})});
 async function waitFor(expression){for(let i=0;i<180;i++){await delay(75);try{if(await evaluate(expression))return}catch{}}throw Error('Condition not reached: '+expression)}
 async function navigate(route){const url=input.base+route;await call('Page.navigate',{url});await waitFor('location.href==='+JSON.stringify(url)+' && document.readyState==="complete"');await evaluate('document.fonts.ready.then(()=>true)');assert(await evaluate('!!document.querySelector("#main-content")'),'Missing page '+route)}
 async function role(name){await call('Network.clearBrowserCookies');await call('Network.setCookie',{name:input.cookieName,value:input.cookies[name],url:input.base,httpOnly:true,sameSite:'Lax'})}
 async function viewport(width){await call('Emulation.setDeviceMetricsOverride',{width,height:950,deviceScaleFactor:1,mobile:false})}
 async function screenshot(name,width){const m=await call('Page.getLayoutMetrics');const r=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:Math.min(Math.ceil(m.cssContentSize.height),4000),scale:1}});fs.writeFileSync(path.join(output,name+'.png'),Buffer.from(r.data,'base64'))}

 const records=[];
 await role('manager'); await viewport(1440); await navigate('/ca/tao/?day=2026-11-24');
 await call('Accessibility.enable');
 const ax=await call('Accessibility.getFullAXTree');
 assert(ax.nodes.some(n=>n.role?.value==='heading' && n.name?.value==='Tạo ca nháp'));
 assert(ax.nodes.some(n=>!n.ignored && n.name?.value?.includes('Giờ vào')));
 await evaluate('document.activeElement.blur()');
 await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
 await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
 assert(await evaluate('document.activeElement.classList.contains("skip-link")'));
 await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
 await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
 assert.equal(await evaluate('document.activeElement.id'),'main-content');
 records.push('keyboard Tab and skip link; accessible heading and input names');
 for(const width of [1440,720,390,320]){
  await viewport(width); await navigate('/ca/tao/?day=2026-11-24');
  assert.equal(await evaluate('document.documentElement.scrollWidth>innerWidth'),false);
 }
 records.push('form reflow at 1440, 720, 390 and 320 CSS pixels');
 await viewport(1440); await evaluate('document.body.style.zoom="2"');
 assert.equal(await evaluate('document.documentElement.scrollWidth>innerWidth'),false);
 await screenshot('create-css-zoom-200',1440);
 records.push('CSS zoom 200 percent without page overflow; browser zoom and screenreader not tested');
 await evaluate('document.body.style.zoom="1"');
 await call('Emulation.setScriptExecutionDisabled',{value:true});
 await navigate('/ca/tao/?day=2026-11-24');
 assert(await evaluate('!!document.querySelector("button[value=add_break]") && !document.querySelector("button[value=add_break]").disabled'));
 assert(await evaluate('document.querySelector("nav").getBoundingClientRect().height>0'));
 records.push('no JavaScript: navigation and server add-break control available');
 await call('Emulation.setScriptExecutionDisabled',{value:false});
 assert.equal(errors.length,0,JSON.stringify(errors)); assert.deepEqual(httpErrors,[]);
 fs.writeFileSync(path.join(__dirname,'accessibility-results.json'),JSON.stringify({checks:records,javascriptErrors:errors,httpErrors,screenreader:'not tested',physicalPhone:'not tested',browserZoom:'not tested; CSS zoom checked'},null,2));
 console.log('VERIFIED '+records.join('; ')); await call('Browser.close');
}catch(e){console.error(e.stack);process.exitCode=1;if(call)await call('Browser.close').catch(()=>{})}finally{if(ws)ws.close();child.unref()}})();
