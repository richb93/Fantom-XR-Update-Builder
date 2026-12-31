import {readFileSync as read} from 'node:fs';
import assert from 'node:assert/strict';
import vm from 'node:vm';
const {build,applyEdits,patch}=vm.runInThisContext(read('docs/patch.js','utf8')+'\n'+
  read('docs/builder.js','utf8')+'\n;({build,applyEdits,patch:Uint8Array.from(atob(patch64),c=>c.charCodeAt(0))})');
assert.deepEqual(patch,new Uint8Array(read('v300.patch')));
const stock=new Uint8Array(read(process.argv[2]));
const rows=JSON.parse(read('docs/patches.json','utf8').replace(/^\uFEFF/,''));
const output=await build(stock,patch,rows,console.log);
assert.deepEqual(output,new Uint8Array(read(process.argv[3])));
assert.deepEqual(stock,new Uint8Array(read(process.argv[2])));
if (process.argv[4]) {
  const edited=await build(stock,patch,[['0x64CE98','4d 37 38','54 37 38']]);
  assert.deepEqual(edited,new Uint8Array(read(process.argv[4])));
}
for (const bad of [null,{},[[]],[[0,'00','01'],[0,'00','01']],[[0,'ab','00']],
                   [[-1,'00','01']],[[0,'00','0000']],[[0,'0','11']],[[0,'00','xx']]]) {
  const original=new Uint8Array(1);
  assert.throws(()=>applyEdits(original,bad));
  assert.equal(original[0],0);
}
patch[200]^=1;
await assert.rejects(build(stock,patch),/Patch verification/);
stock[0]^=1;
await assert.rejects(build(stock,patch),/not the correct Fantom-XR v2.02/);
console.log('Byte comparison and rejection tests passed.');
