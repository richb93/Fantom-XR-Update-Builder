"use strict";
const get = id => document.getElementById(id);
const input=get('file'), save=get('save');
const report = message => { get('status').textContent=message; };
input.value='';
input.onchange=async () => {
  const file=input.files[0];
  get('ready').hidden=true;
  if (save.href) URL.revokeObjectURL(save.href);
  save.removeAttribute('href');
  input.value='';
  if (!file) return report('Waiting for the original update.');
  input.disabled=true;
  try {
    check(globalThis.crypto?.subtle && globalThis.DecompressionStream,
      'Please use a current browser or the Python builder.');
    check(file.size===size,wrongInput);
    report('Checking the original update…');
    const patch=Uint8Array.from(atob(patch64),c=>c.charCodeAt(0));
    const response=await fetch('./patches.json',{cache:'no-store',mode:'same-origin'});
    check(response.ok,'Could not load patches.json. Reload the page and try again.');
    const data=await response.arrayBuffer();
    check(data.byteLength<=2097152,'The shared patch list is too large.');
    const rows=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(data));
    const result=await build(new Uint8Array(await file.arrayBuffer()),patch,rows,report);
    save.href=URL.createObjectURL(new Blob([result],{type:'application/octet-stream'}));
    get('ready').hidden=false;
    report('Update built successfully.');
  } catch (error) {
    report(error.message);
  } finally {
    input.disabled=false;
  }
};
