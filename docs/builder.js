"use strict";
// Verify the complete r2 release before applying shared edits.
const size = 11705607, flatSize = 9400692, packedSize = 0x450000;
const sourceHash = 'a7c684c8de7431155779356be9907b925992d133c798512e2f50b01d063402ef';
const patchHash = 'fd427e36034cd8c61d97076b5138d676bbe525438450de43d3bcdf21683a3642';
const resultHash = '80ea91b8b147e0f1573f86f48480ef2719067e5a98233272fe41a0cdc9bcd13f';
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

function applyEdits(raw, rows) {
  check(Array.isArray(rows), 'Expected an array in patches.json.');
  const changes = rows.map((row,index) => {
    const label = 'Shared edit ' + (index+1);
    check(Array.isArray(row) && row.length===3, label+' requires an offset and two byte strings.');
    const [offset,before,after] = row;
    check(Number.isSafeInteger(offset) ||
      (typeof offset==='string' && /^0x[0-9a-f]+$/i.test(offset)), label+' has an invalid offset.');
    const at = Number(offset);
    function bytes(value) {
      check(typeof value==='string' && /^(?:[ \t\r\n\f\v]*[0-9a-f]{2})+[ \t\r\n\f\v]*$/i.test(value),
        label+' contains invalid hex bytes.');
      return Uint8Array.from(value.match(/[0-9a-f]{2}/gi), pair=>parseInt(pair,16));
    }
    const old = bytes(before), replacement = bytes(after);
    check(old.length===replacement.length, label+' changes length.');
    check(at>=0 && at+old.length<=raw.length, label+' is outside the application.');
    check(old.every((byte,i)=>raw[at+i]===byte), label+' does not match the expected bytes.');
    return {at,replacement};
  }).sort((a,b)=>a.at-b.at);
  let end=0;
  for (const {at,replacement} of changes) {
    check(at>=end, 'Shared edits overlap.');
    end=at+replacement.length;
  }
  for (const {at,replacement} of changes) raw.set(replacement,at);
  return changes.length;
}

async function build(stock, patch, rows, report=()=>{}) {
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
  if (applyEdits(raw,rows)) {
    report('Applying shared edits and checking the final update…');
    const edited=replay(packed,raw,new Set());
    result.set(edited,offset);
    checksum(result,1);
    // The published digest covers the base only. Verify the edited program
    // by decoding it again from the actual output and comparing every byte.
    const decoded=replay(result.subarray(offset,offset+packedSize));
    check(decoded.every((byte,i)=>byte===raw[i]));
    const archive=new DataView(result.buffer);
    check(sum16(result.subarray(offset,offset+packedSize),2)===archive.getUint16(offset+packedSize-2));
    check(sum16(result,1)===archive.getUint16(size-2));
  }
  return result;
}
