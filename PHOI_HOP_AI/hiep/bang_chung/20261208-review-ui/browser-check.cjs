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
 const shots=new Set(['assignment-1440','assignment-390','swap-partner-390','swap-decision-1440','review-queue-1440','review-training-1440','review-training-390']);
 const records=[];
 for(const [name,user,route]of (process.env.WORKFLOW_TRAINING_ONLY?input.cases.filter(c=>c[0]==='review-training'):input.cases))for(const width of [1440,768,390,320]){
  await role(user);await viewport(width);await navigate(route);
  assert.equal(await evaluate('document.documentElement.scrollWidth>innerWidth'),false,'Page overflow '+name+' '+width);
  assert(await evaluate('[...document.styleSheets].some(s=>s.href?.includes("workflows.css"))'),'Missing workflow stylesheet');
  if(width<=800){await evaluate('document.querySelector(".nav-toggle").click()');assert.equal(await evaluate('getComputedStyle(document.querySelector("#main-navigation")).display!=="none"'),true);await evaluate('document.body.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}))');assert.equal(await evaluate('document.querySelector(".nav-toggle").getAttribute("aria-expanded")'),'false')}
  if(name==='swap-decision')assert.equal(await evaluate('document.querySelector(".workflow-steps [aria-current=step] strong").textContent'),'Quản lý quyết định');
  if(name==='swap-partner')assert.equal(await evaluate('document.querySelector(".workflow-steps [aria-current=step] strong").textContent'),'Đồng nghiệp phản hồi');
  if(name==='review-training')assert(await evaluate('document.querySelector("[name=issuer_kind]") && document.querySelector("[name=participation_documented]")'),'Missing IfSG fields');
  assert(await evaluate('[...document.querySelectorAll(".workflow-jumps a, .page-heading a[href^=\\"#\\"]")].every(a=>document.getElementById(a.hash.slice(1)))'),'Broken section link '+name);
  if(shots.has(name+'-'+width))await screenshot(name+'-'+width,width);
  records.push({name,width,overflow:false});console.log('Verified '+name+' '+width);
 }
 const behaviors=[];
 if(!process.env.WORKFLOW_TRAINING_ONLY){
 await role('manager');await viewport(390);await navigate(input.assignmentPath);
 await evaluate('document.querySelector("#candidate-search").value="NV01";document.querySelector("#candidate-search").dispatchEvent(new Event("input",{bubbles:true}))');
 assert.equal(await evaluate('document.querySelectorAll("[data-candidate-name]:not([hidden])").length'),1);
 await evaluate('document.querySelector("#candidate-search").value="no-such-person";document.querySelector("#candidate-search").dispatchEvent(new Event("input",{bubbles:true}))');assert.equal(await evaluate('document.querySelector(".candidate-search-empty").hidden'),false);
 await evaluate('document.querySelector(".candidate-search-reset").click()');assert.equal(await evaluate('document.activeElement.id'),'candidate-search');behaviors.push('candidate search, empty state, reset and focus');
 for(const code of ['NV01','NV04']){await evaluate('document.querySelector("input[name=employee][value='+code+']").form.requestSubmit()');await waitFor('document.querySelector(".headcount")?.textContent.includes('+JSON.stringify(code==='NV01'?'1/2':'2/2')+')')}
 await evaluate('document.querySelector(".publication-form button").click()');await waitFor('!document.querySelector(".publication-form") && document.querySelector(".page-heading")?.textContent.includes("Đã công bố")');behaviors.push('two assignments and publication with CSRF');
 await role('employee');await navigate(input.selectPath);
 await evaluate('[...document.querySelectorAll("input[name=target]")].find(e=>e.value==='+JSON.stringify(input.targetCode)+').form.querySelector("button[value=review]").click()');await waitFor('!!document.querySelector("button[value=send]")');await screenshot('swap-preview-390',390);
 await evaluate('document.querySelector("button[value=send]").click()');await waitFor('location.pathname==='+JSON.stringify(input.waitingPath)+' && !!document.querySelector(".workflow-steps")');behaviors.push('swap preview and safe duplicate send');
 await role('partner');await navigate(input.waitingPath);await evaluate('document.querySelector("button[value=accept]").click()');await waitFor('document.querySelector(".workflow-steps [aria-current=step] strong")?.textContent==="Quản lý quyết định"');behaviors.push('partner consent');
 await role('manager');await navigate(input.pendingPath);await evaluate('document.querySelector("button[value=reject]").click()');await waitFor('!!document.querySelector(".message-error")');assert(await evaluate('document.activeElement.classList.contains("message-error")'),'Swap error not focused');assert.equal(await evaluate('document.querySelector(".message-error").getAttribute("role")'),'alert');await screenshot('swap-reject-error-390',390);behaviors.push('reject requires reason; alert and focus');
 await evaluate('document.querySelector("button[value=approve]").click()');await waitFor('!!document.querySelector(".workflow-result.result-success")');behaviors.push('manager approval exchanges both assignments');
 await navigate(input.waitingPath);await evaluate('document.querySelector("#swap-reason").value="Lịch vận hành chưa phù hợp";document.querySelector("button[value=reject]").click()');await waitFor('document.querySelector(".badge-danger")?.textContent.includes("Từ chối") && !document.querySelector("button[value=approve]")');behaviors.push('manager rejection stores reason and hides decided controls');
 await role('hr');await navigate(input.documentPath);await evaluate('document.querySelector("button[value=return]").click()');await waitFor('!!document.querySelector(".workflow-error-summary")');assert(await evaluate('document.activeElement.classList.contains("workflow-error-summary")'),'Evidence error not focused');assert(await evaluate('document.querySelector("#id_reason").getAttribute("aria-invalid")==="true"'));await screenshot('review-error-390',390);
 await evaluate('document.querySelector("#id_reason").value="Bổ sung ngày hiệu lực để đối chiếu";document.querySelector("button[value=return]").click()');await waitFor('!!document.querySelector("section.workflow-result")');assert(await evaluate('document.querySelector("section.workflow-result").textContent.includes("Bổ sung ngày hiệu lực")'));behaviors.push('return requires reason and persists final result');
 }
 await role('hr');await viewport(390);await navigate(input.trainingPath);await evaluate('document.querySelector("button[value=approve]").click()');await waitFor('!!document.querySelector(".workflow-error-summary")');assert(await evaluate('document.querySelector("[name=issuer_kind]") !== null && document.querySelector("[name=participation_documented]") !== null'));
 await evaluate('document.querySelector("[name=issuer_kind]").value="EMPLOYER";document.querySelector(".review-check-field label").click();document.querySelector("button[value=approve]").click()');await waitFor('!!document.querySelector("section.workflow-result.result-success")');assert.equal(await evaluate('document.querySelectorAll("button[name=action]").length'),0);await screenshot('review-approved-390',390);behaviors.push('IfSG validation, explicit issuer/participation and approval once');
 assert.equal(errors.length,0,JSON.stringify(errors));assert.deepEqual(httpErrors,[]);
 fs.writeFileSync(path.join(__dirname,process.env.WORKFLOW_TRAINING_ONLY?'review-check-results.json':'results.json'),JSON.stringify({pages:records,behaviors,javascriptErrors:errors,httpErrors},null,2));console.log('VERIFIED '+records.length+' layouts and '+behaviors.length+' interaction groups.');await call('Browser.close');
}catch(e){console.error(e.stack);process.exitCode=1;if(call)await call('Browser.close').catch(()=>{})}finally{if(ws)ws.close();child.unref()}})();
