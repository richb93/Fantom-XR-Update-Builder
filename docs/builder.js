"use strict";
const size = 11705607, flatSize = 9400692, packedSize = 0x450000;
const sourceHash = 'a7c684c8de7431155779356be9907b925992d133c798512e2f50b01d063402ef';
const patchHash = 'a2b7e9fa7ab95f366e64929f3d1fcfc1b80ef53d40f231c164e9764c75c64db3';
const resultHash = '60253975e8a2337bd24d7e4a6e564876d3e599339593c31105dfd7483c648cf7';
const hex = bytes => Array.from(bytes, b => b.toString(16).padStart(2,'0')).join('');
async function hash(bytes) {
  return hex(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)));
}
function check(ok, message = 'Verification failed. No update was created.') {
  if (!ok) throw new Error(message);
}
function sum16(bytes, step) {
  let sum = 0;
  for (let i=0; i<bytes.length-2; i+=step)
    sum += step===1 ? bytes[i] : bytes[i]*256 + bytes[i+1];
  return sum & 65535;
}
function checksum(bytes, step) {
  new DataView(bytes.buffer,bytes.byteOffset).setUint16(bytes.length-2,sum16(bytes,step));
}
// Replay the stock LZ98L016 tokens twice. On the second pass, retain a
// reference only if the patched window still produces the required bytes.
function replay(template, raw, forced) {
  const out = raw ? template.slice() : new Uint8Array(flatSize);
  let src=68, pos=0, dst=68, mask=0, flag;
  function emit(a, b) {
    if (!mask) {
      flag=dst++;
      out[flag]=0;
      mask=1;
    }
    out[dst++]=a;
    if (b===undefined) out[flag]|=mask;
    else out[dst++]=b;
    mask=(mask<<1)&255;
  }
  while (pos<flatSize) {
    const flags=template[src++];
    for (let bit=1; bit<=128 && pos<flatSize; bit<<=1) {
      const a=template[src++];
      if (flags & bit) {
        if (raw) emit(raw[pos]);
        else out[pos]=a;
        pos++;
        continue;
      }
      const b=template[src++], n=(b&15)+3;
      const distance=((pos-18-a-((b&240)<<4))&4095)||4096;
      let keep=true;
      for (let j=pos; j<pos+n; j++) {
        const prior=j<distance ? 0 : (raw || out)[j-distance];
        if (!raw) out[j]=prior;
        else if (raw[j]!==prior) keep=false;
      }
      if (raw) {
        if (keep && !forced.delete(pos)) emit(a,b);
        else for (let j=pos; j<pos+n; j++) emit(raw[j]);
      }
      pos+=n;
    }
  }
  check(pos===flatSize && src<=packedSize-16);
  if (raw) {
    check(!forced.size && dst<=packedSize-16);
    out.fill(255,dst,packedSize-16);
    checksum(out,2);
  }
  return out;
}
const wrongInput = 'This is not the correct Fantom-XR v2.02 update file.';

async function build(stock, patch, report=()=>{}) {
  check(stock.length===size && await hash(stock)===sourceHash, wrongInput);
  check(await hash(patch)===patchHash,'Patch verification failed. Reload the page.');
  report('Applying the 3.00 patch…');
  const view=new DataView(stock.buffer,stock.byteOffset,stock.length);
  let entry=48;
  while (entry<size-10) {
    const name=new TextDecoder().decode(stock.subarray(entry+16,entry+31));
    if (name==='ROLAND/FANX.PRG') break;
    entry+=272+view.getUint32(entry+12);
  }
  check(entry<size-10 && view.getUint32(entry+12)===packedSize);
  const offset=entry+272;
  const template=stock.subarray(offset,offset+packedSize);
  const raw=replay(template);
  const stream=new Blob([patch.subarray(144,-32)]).stream()
    .pipeThrough(new DecompressionStream('deflate'));
  const delta=new Uint8Array(await new Response(stream).arrayBuffer());
  const hints=new DataView(delta.buffer,flatSize);
  const forced=new Set();
  for (let i=0;i<hints.byteLength;i+=4) forced.add(hints.getUint32(i));
  for (let i=0;i<flatSize;i++) raw[i]^=delta[i];
  check(await hash(raw)===hex(patch.subarray(48,80)));
  report('Repacking and checking the update…');
  const packed=replay(template,raw,forced);
  check(await hash(packed)===hex(patch.subarray(80,112)));
  const result=stock.slice();
  result.set(packed,offset);
  result[2]=result[size-3]=0x52;
  checksum(result,1);
  check(await hash(result)===resultHash);
  const decoded=replay(result.subarray(offset,offset+packedSize));
  check(decoded.every((byte,i)=>byte===raw[i]));
  return {archive:result, program:result.subarray(offset,offset+packedSize)};
}
