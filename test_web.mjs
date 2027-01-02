import {readFileSync as read} from 'node:fs';
import assert from 'node:assert/strict';
import vm from 'node:vm';
const {build,patch}=vm.runInThisContext(read('docs/patch.js','utf8')+'\n'+
  read('docs/builder.js','utf8')+'\n;({build,patch:Uint8Array.from(atob(patch64),c=>c.charCodeAt(0))})');
assert.deepEqual(patch,new Uint8Array(read('v300.patch')));
const stock=new Uint8Array(read(process.argv[2]));
const output=await build(stock,patch,console.log);
const reference=new Uint8Array(read(process.argv[3]));
assert.deepEqual(output.archive,reference);
assert.deepEqual(output.program,reference.subarray(0x6D9CFD,-10));
if (process.argv[4]) assert.deepEqual(output.program,new Uint8Array(read(process.argv[4])));
assert.deepEqual(stock,new Uint8Array(read(process.argv[2])));
patch[200]^=1;
await assert.rejects(build(stock,patch),/Patch verification/);
stock[0]^=1;
await assert.rejects(build(stock,patch),/not the correct Fantom-XR v2.02/);
console.log('Byte comparison and rejection tests passed.');
