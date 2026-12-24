// Valid UTF-16LE fixtures: distinguish joined-string and per-emission contracts.
import {StringDecoder} from 'node:string_decoder';
import {pathToFileURL} from 'node:url';

const fixtures = [['mixed','A🦤B'], ['single-astral','🦤'],
  ['two-astral','🦤🦜'], ['bmp','中文'], ['literal-bom','\ufeff🦤B']];

function* partitions(bytes) {
  for (let mask=0; mask < 2**(bytes.length-1); mask++) {
    const chunks=[]; let start=0;
    for(let i=1;i<bytes.length;i++) if(mask & (1<<(i-1))) {
      chunks.push(bytes.subarray(start,i)); start=i;
    }
    chunks.push(bytes.subarray(start));
    yield chunks;
  }
}

const transcode = emissions => Buffer.concat(emissions.map(part=>Buffer.from(part,'utf8')));

function compare(chunks, expected) {
  const a=new StringDecoder('utf16le');
  const legacy=[...chunks.map(chunk=>a.write(chunk)), a.end()];
  const b=new TextDecoder('utf-16le',{fatal:true,ignoreBOM:true});
  const scalar=[...chunks.map(chunk=>b.decode(chunk,{stream:true})), b.decode()];
  const utf8=Buffer.from(expected,'utf8');
  return {legacy, scalar,
    joinedMismatch: legacy.join('')!==expected,
    joinedTranscodeMismatch: !Buffer.from(legacy.join(''),'utf8').equals(utf8),
    emissionMismatch: !transcode(legacy).equals(utf8),
    unpairedEmission: legacy.some(part=>!part.isWellFormed()),
    textDecoderJoinedMismatch: scalar.join('')!==expected,
    textDecoderEmissionMismatch: !transcode(scalar).equals(utf8)};
}

export function replay() {
  const rows=[];
  for(const [name,expected] of fixtures) {
    const bytes=Buffer.from(expected,'utf16le');
    const row={name,partitions:0,joinedMismatch:0,joinedTranscodeMismatch:0,
      emissionMismatch:0,unpairedEmission:0,textDecoderJoinedMismatch:0,textDecoderEmissionMismatch:0};
    for(const chunks of partitions(bytes)) {
      const result=compare(chunks,expected); row.partitions++;
      for(const key of Object.keys(row)) if(key!=='name'&&key!=='partitions') row[key]+=Number(result[key]);
    }
    rows.push(row);
  }
  const bytes=Buffer.from('A🦤B','utf16le'); const witness=compare([bytes.subarray(0,5),bytes.subarray(5)],'A🦤B');
  return {runtime:{node:process.version,icu:process.versions.icu},rows,witness:{chunkSizes:[5,3],
    stringDecoderEmissions:witness.legacy, textDecoderEmissions:witness.scalar,
    stringDecoderTranscoded:transcode(witness.legacy).toString('utf8')}};
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  console.log(JSON.stringify(replay(),null,2));
}
