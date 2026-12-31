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
    check(file.size===size,'Wrong file size. Select the unzipped XR 2.02 fanx2.bin (11,705,607 bytes).');
    report('Checking the original update…');
    const patch=Uint8Array.from(atob(patch64),c=>c.charCodeAt(0));
    const result=await build(new Uint8Array(await file.arrayBuffer()),patch,report);
    save.href=URL.createObjectURL(new Blob([result],{type:'application/octet-stream'}));
    get('digest').textContent=resultHash;
    get('ready').hidden=false;
    report('Update built successfully. SHA-256 verified.');
  } catch (error) {
    report(error.message);
  } finally {
    input.disabled=false;
  }
};
