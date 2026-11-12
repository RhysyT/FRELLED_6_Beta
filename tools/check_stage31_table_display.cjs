/* Headless offline browser checks. Uses an installed Playwright and Edge. */
const {chromium}=require('playwright');
const fs=require('node:fs/promises'),path=require('node:path'),{pathToFileURL}=require('node:url');
(async()=>{
 const directory=process.argv[2];if(!directory)throw Error('Pass the generated fixture directory.');
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try{
  const page=await browser.newPage({viewport:{width:1500,height:1050},acceptDownloads:true});
  const errors=[];page.on('pageerror',error=>errors.push(String(error)));
  let checks=[];function check(name,value){if(!value)throw Error(name);checks.push(name);}
  await page.goto(pathToFileURL(path.join(directory,'html/results.html')).href);
  await page.locator('#results tbody tr').first().waitFor();
  const cell=(row,column)=>page.locator('#results tbody tr').filter({has:page.locator('td:first-child',{hasText:new RegExp('^'+(row+1)+'$')})}).locator('td').nth(column).innerText();
  check('Defaults match axes equatorial sexagesimal FELO',await page.locator('#sky-frame').inputValue()==='ICRS'&&await page.locator('#spectral-convention').inputValue()==='AXES'&&(await cell(0,2)).startsWith('01:33:'));
  check('FELO uses km/s rather than raw z',Math.abs(Number(await cell(0,4))-299792.458*(-.000598))<1e-8);
  await page.selectOption('#sky-format','DECIMAL');
  check('Decimal RA and degree heading',Math.abs(Number(await cell(0,2))-23.462069)<1e-8&&(await page.locator('#results th').nth(2).innerText()).includes('[deg]'));
  check('Rounded decimal longitude wraps at 360',await cell(2,2)==='0.00000000');
  await page.selectOption('#sky-frame','GALACTIC');
  check('Galactic coordinates and labels switch',Math.abs(Number(await cell(1,2)))<.001&&(await page.locator('#results th').nth(2).innerText()).includes('Galactic longitude'));
  await page.selectOption('#sky-format','SEXAGESIMAL');
  check('Galactic sexagesimal uses degrees',!(await cell(0,2)).startsWith('01:33:'));
  await page.selectOption('#sky-frame','ICRS');
  check('Sexagesimal carries wrap cleanly and retains negative sign',(await cell(2,2))==='00:00:00.000'&&(await cell(2,3))==='-00:00:00.000');
  for(const [mode,expected] of [['REDSHIFT',-.000598],['FELO',299792.458*(-.000598)],['VELO',299792.458*(-.000598)/(1-.000598)],['RELATIVISTIC',299792.458*Math.tanh(Math.log1p(-.000598))],['FREQ',1430/(1-.000598)]]){
   await page.selectOption('#spectral-convention',mode);check(mode+' browser conversion agrees',Math.abs(Number(await cell(0,4))-expected)<Math.max(1e-9,Math.abs(expected)*1e-10));
  }
  await page.fill('#rest-frequency','1400');
  check('Frequency uses editable rest value and explicit MHz unit',Math.abs(Number(await cell(0,4))-1400/(1-.000598))<1e-8&&(await page.locator('#results th').nth(4).innerText()).includes('MHz'));
  await page.selectOption('#frequency-unit','GHz');
  check('Frequency unit switch preserves the physical rest value',Math.abs(Number(await page.locator('#rest-frequency').inputValue())-1.4)<1e-12&&Math.abs(Number(await cell(0,4))-1.4/(1-.000598))<1e-11);
  await page.selectOption('#spectral-convention','SOURCE');await page.selectOption('#sky-frame','SOURCE');
  check('Source cells and long IDs remain recoverable',Math.abs(Number(await cell(0,2))-23.462069/15)<1e-12&&(await cell(0,5))==='9223372036854770001');
  await page.selectOption('#sky-frame','ICRS');await page.selectOption('#spectral-convention','FELO');await page.selectOption('#sky-format','DECIMAL');
  await page.fill('#search','M33');
  const csvDownload=page.waitForEvent('download');await page.click('#save-display-csv');const csv=await csvDownload;const csvPath=path.join(directory,'display.csv');await csv.saveAs(csvPath);const csvText=await fs.readFile(csvPath,'utf8');
  check('Displayed CSV follows conversions, headings and browser search',csvText.includes('RA (ICRS) [deg]')&&csvText.includes('23.46206900')&&csvText.includes('FELO (optical velocity) [km/s]')&&!csvText.includes('Galactic centre'));
  // The file chooser is supplied locally so saved-page reload needs no user input.
  await page.evaluate(()=>{window.showSaveFilePicker=undefined;});
  const htmlDownload=page.waitForEvent('download');await page.click('#save-html');const html=await htmlDownload;const saved=path.join(directory,'saved-display.html');await html.saveAs(saved);
  await page.goto(pathToFileURL(saved).href);await page.locator('#results tbody tr').first().waitFor();
  check('Saved HTML retains display choices and search',await page.locator('#sky-format').inputValue()==='DECIMAL'&&await page.locator('#spectral-convention').inputValue()==='FELO'&&await page.locator('#search').inputValue()==='M33'&&await page.locator('#results tbody tr').count()===1);
  check('Saved HTML does not duplicate axes choices',await page.locator('#spectral-convention option[value="AXES"]').count()===1);
  await page.fill('#search','');await page.selectOption('#sort','1');
  check('Coordinate sorting uses converted numeric values',await page.locator('#results tbody tr').first().locator('td').nth(1).innerText()==='Zero'&&await page.locator('#results tbody tr').last().locator('td').nth(1).innerText()==='Missing');
  await page.screenshot({path:path.join(directory,'html-display.png'),fullPage:true});
  await page.goto(pathToFileURL(path.join(directory,'empty/results.html')).href);
  check('Empty table displays without failure',(await page.locator('#count').innerText()).startsWith('0 rows'));
  await page.goto(pathToFileURL(path.join(directory,'unmapped/results.html')).href);
  check('Unmapped table disables conversion controls',await page.locator('#sky-frame').isDisabled()&&await page.locator('#spectral-convention').isDisabled());
  await page.goto(pathToFileURL(path.join(directory,'native/results.html')).href);
  check('Native axes frame and equinox remain labelled',await page.locator('#sky-frame').inputValue()==='AXES'&&(await page.locator('#results th').nth(2).innerText()).includes('J2000'));
  await page.evaluate(()=>{window.showSaveFilePicker=undefined;});
  const nativeDownload=page.waitForEvent('download');await page.click('#save-html');const native=await nativeDownload;const nativePath=path.join(directory,'native-saved.html');await native.saveAs(nativePath);
  await page.goto(pathToFileURL(nativePath).href);
  check('Native axes choices survive saved-page reload without duplication',await page.locator('#sky-frame').inputValue()==='AXES'&&await page.locator('#sky-frame option[value="AXES"]').count()===1);
  check('No browser JavaScript errors',errors.length===0);
  await fs.writeFile(path.join(directory,'browser-checks.json'),JSON.stringify({count:checks.length,checks,errors},null,2));
  console.log('TABLE DISPLAY BROWSER PASSED',checks.length,directory);
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
