"use strict";
const get = id => document.getElementById(id);
const input=get('file'), save=get('save'), program=get('program');
const report = message => { get('status').textContent=message; };
input.value='';
input.onchange=async () => {
  const file=input.files[0];
  get('ready').hidden=true;
  for (const link of [save,program]) {
    if (link.href) URL.revokeObjectURL(link.href);
    link.removeAttribute('href');
  }
  input.value='';
  if (!file) return report('Waiting for the original update.');
  input.disabled=true;
  try {
    check(globalThis.crypto?.subtle && globalThis.DecompressionStream,
      'Please use a current browser or the Python builder.');
    check(file.size===size,wrongInput);
    report('Checking the original update…');
    const patch=Uint8Array.from(atob(patch64),c=>c.charCodeAt(0));
    const result=await build(new Uint8Array(await file.arrayBuffer()),patch,report);
    const downloadURL=bytes=>URL.createObjectURL(new Blob([bytes],{type:'application/octet-stream'}));
    save.href=downloadURL(result.archive);
    program.href=downloadURL(result.program);
    get('ready').hidden=false;
    report('Update built successfully.');
  } catch (error) {
    report(error.message);
  } finally {
    input.disabled=false;
  }
};
