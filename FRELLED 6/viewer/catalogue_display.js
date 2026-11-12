// Embedded in each standalone HTML snapshot after its source data is loaded.
const presentation=data.presentation,roleColumns=presentation.columns;
const skyChoice=byId('sky-frame'),formatChoice=byId('sky-format'),spectralChoice=byId('spectral-convention');
const restValue=byId('rest-frequency'),restUnit=byId('frequency-unit');
if(presentation.sky_axes&&!Array.from(skyChoice.options).some(o=>o.value==='AXES'))skyChoice.add(new Option(presentation.sky_axes.label,'AXES'));
if(presentation.spectral_axes&&!Array.from(spectralChoice.options).some(o=>o.value==='AXES'))spectralChoice.add(new Option(presentation.spectral_axes.label,'AXES'));
const saved=data.uiState||{};
skyChoice.value=saved.sky||presentation.defaults.sky;
formatChoice.value=saved.format||presentation.defaults.format;
spectralChoice.value=saved.spectral||presentation.defaults.spectral;
skyChoice.disabled=!presentation.sky;spectralChoice.disabled=!presentation.spectral;
const unitFactors={Hz:1,kHz:1e3,MHz:1e6,GHz:1e9};
restUnit.value=saved.restUnit||(presentation.rest&&unitFactors[presentation.rest.unit]?presentation.rest.unit:'Hz');
restValue.value=saved.restValue??(presentation.rest?presentation.rest.hz/unitFactors[restUnit.value]:'');
let previousRestUnit=restUnit.value;
restValue.disabled=restUnit.disabled=!presentation.spectral;
function restHz(){const value=Number(restValue.value)*unitFactors[restUnit.value];return Number.isFinite(value)&&value>0?value:null;}
function updateDisplayControls(){
 formatChoice.disabled=skyChoice.disabled||skyChoice.value==='SOURCE';
 const frequency=Array.from(spectralChoice.options).find(o=>o.value==='FREQ');frequency.disabled=!restHz();
 if(spectralChoice.value==='FREQ'&&frequency.disabled)spectralChoice.value='SOURCE';
 byId('coordinate-note').textContent=[presentation.reference_frame+'. Spectral conversions do not apply an observer-frame correction.',...presentation.notes].join(' ');
}
function skyEquatorial(){return skyChoice.value==='ICRS'||skyChoice.value==='AXES'&&presentation.sky_axes.equatorial;}
function convertedValue(row,index){
 if(skyChoice.value!=='SOURCE'&&(index===roleColumns.ra||index===roleColumns.dec)){
  const sky=row.converted.sky[skyChoice.value];return sky?sky[index===roleColumns.ra?0:1]:null;
 }
 if(spectralChoice.value!=='SOURCE'&&index===roleColumns.spectral){
  if(spectralChoice.value==='AXES')return row.converted.axes_spectral;
  const z=row.converted.z;if(!Number.isFinite(z))return null;
  let value;
  switch(spectralChoice.value){
   case 'REDSHIFT':value=z;break;
   case 'FELO':value=299792.458*z;break;
   case 'VELO':value=299792.458*z/(1+z);break;
   case 'RELATIVISTIC':value=299792.458*Math.tanh(Math.log1p(z));break;
   case 'FREQ':value=restHz()/(1+z)/unitFactors[restUnit.value];break;
  }
  return Number.isFinite(value)?value:null;
 }
 return row.values[index];
}
function sexagesimal(value,hours=false,latitude=false){
 if(!Number.isFinite(value))return '';
 const negative=value<0||Object.is(value,-0),scale=hours?15:1;
 let ticks=Math.round(Math.abs(value/scale)*3600*1000);
 if(!latitude)ticks%=Math.round((hours?24:360)*3600*1000);
 const degrees=Math.floor(ticks/3600000),minutes=Math.floor(ticks/60000)%60,seconds=(ticks%60000)/1000;
 return (latitude?(negative?'-':'+'):'')+String(degrees).padStart(hours||latitude?2:3,'0')+':'+String(minutes).padStart(2,'0')+':'+seconds.toFixed(3).padStart(6,'0');
}
function displayText(row,index){
 const value=convertedValue(row,index);if(value==null)return '';
 if(skyChoice.value!=='SOURCE'&&(index===roleColumns.ra||index===roleColumns.dec)){
  if(formatChoice.value==='SEXAGESIMAL')return sexagesimal(value,index===roleColumns.ra&&skyEquatorial(),index===roleColumns.dec);
  const rounded=Number(value).toFixed(8);
  return index===roleColumns.ra&&Number(rounded)===360?'0.00000000':rounded;
 }
 if(spectralChoice.value!=='SOURCE'&&index===roleColumns.spectral)return String(Number(Number(value).toPrecision(12)));
 return typeof value==='object'?JSON.stringify(value):String(value);
}
function columnDisplay(index){
 const column=data.columns[index];let name=column.name,unit=column.unit;
 if(skyChoice.value!=='SOURCE'&&(index===roleColumns.ra||index===roleColumns.dec)){
  const longitude=index===roleColumns.ra;
  name=skyChoice.value==='AXES'?presentation.sky_axes.titles[longitude?0:1]:skyChoice.value==='GALACTIC'?(longitude?'Galactic longitude':'Galactic latitude'):(longitude?'RA (ICRS)':'Dec (ICRS)');
  unit=formatChoice.value==='SEXAGESIMAL'?(longitude&&skyEquatorial()?'h:m:s':'d:m:s'):'deg';
 }
 if(spectralChoice.value!=='SOURCE'&&index===roleColumns.spectral){
  const mode=spectralChoice.value;
  if(mode==='AXES')return {name:presentation.spectral_axes.label.replace(/^FRELLED axes: /,''),unit:presentation.spectral_axes.unit,heading:presentation.spectral_axes.label.replace(/^FRELLED axes: /,'')};
  name={REDSHIFT:'Redshift',FELO:'FELO (optical velocity)',VELO:'VELO (radio velocity)',RELATIVISTIC:'Relativistic velocity',FREQ:'Frequency'}[mode];
  unit=mode==='REDSHIFT'?'':mode==='FREQ'?restUnit.value:'km/s';
 }
 return {name,unit,heading:name+(unit?' ['+unit+']':'')};
}
function selectedRows(){
 const query=byId('search').value.toLowerCase();
 let rows=data.rows.filter(row=>row.values.some((value,index)=>displayText(row,index).toLowerCase().includes(query)));
 const index=Number(sort.value);rows.sort((a,b)=>{
  const x=convertedValue(a,index),y=convertedValue(b,index);
  if(x==null&&y==null)return 0;if(x==null)return 1;if(y==null)return -1;
  const difference=typeof x==='number'&&typeof y==='number'?x-y:String(x).localeCompare(String(y),undefined,{numeric:true});
  return ascending?difference:-difference;
 });return rows;
}
function csvCell(value){return '"'+String(value).replaceAll('"','""')+'"';}
byId('save-display-csv').onclick=()=>{
 const selected=cols.filter(c=>c.checked).map(c=>Number(c.value));
 const lines=[selected.map(i=>csvCell(columnDisplay(i).heading)).join(','),...selectedRows().map(row=>selected.map(i=>csvCell(displayText(row,i))).join(','))];
 download(new Blob(['\ufeff'+lines.join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}),'FRELLED-displayed.csv');
};
[skyChoice,formatChoice,spectralChoice].forEach(control=>control.onchange=()=>{updateDisplayControls();page=0;render();});
restUnit.onchange=()=>{
 if(restValue.value!=='')restValue.value=String(Number(restValue.value)*unitFactors[previousRestUnit]/unitFactors[restUnit.value]);
 previousRestUnit=restUnit.value;updateDisplayControls();page=0;render();
};
restValue.oninput=()=>{updateDisplayControls();page=0;render();};
updateDisplayControls();
