/** Actual pinned Gemini file decoder helpers; invented bytes and no model. */
import {readFileSync,writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {readFile} from "node:fs/promises";
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {spawnSync} from 'node:child_process';
import {decodeInstruction,sha256} from './instruction-text-receipt.mjs';
const dir=process.argv[2];
if(!dir)throw new Error('provide pinned source directory');
const pins={
 'fileUtils.ts':'c65f862822101c44b99aa364b64c50b4793e581a626d582338ce1f20f9bc7f3b',
 'memoryDiscovery.ts':'f7c1123381d9326a7ce04ce54f3e0980140e791ba2fe5c2f22602a8f67ef23a5',
 'memoryImportProcessor.ts':'27d10c72f71f22beff20c6886fcc75943f01ac5808920095488f3a6d5247f525'
};
const sources=Object.fromEntries(Object.entries(pins).map(([name,pin])=>{
    const raw=readFileSync(join(dir,name));if(sha256(raw)!==pin)throw new Error('source pin mismatch');
    return [name,raw.toString('utf8')];
}));
const sites=[
    "fs.readFile(filePath, 'utf-8')",
    "fs.readFile(fullPath, 'utf-8')",
    "fs.readFile(fullPath, 'utf-8')"
];
if(!sources['memoryDiscovery.ts'].includes(sites[0])||
    sources['memoryImportProcessor.ts'].split(sites[1]).length!==3)throw new Error('read sites mismatch');
const source=sources['fileUtils.ts'],start=source.indexOf("type UnicodeEncoding ="),end=source.indexOf("/**\n * Looks up the specific MIME type",start);
if(start<0||end<=start)throw new Error('missing helper boundaries');
const code="import fs from 'node:fs';\n"+source.slice(start,end);
const d=mkdtempSync(join(tmpdir(),'instruction-encoding-'));
try{
    const module=join(d,'actual.mts');writeFileSync(module,code);
    const {readFileWithEncoding}=await import(pathToFileURL(module));
    const u8=s=>Buffer.from(s,'utf8'), u16=s=>Buffer.from(s,'utf16le');
    const bom=(hex,data)=>Buffer.concat([Buffer.from(hex,'hex'),data]);
    const u32=(s,le)=>{const out=Buffer.alloc([...s].length*4);[...s].forEach((ch,i)=>le?out.writeUInt32LE(ch.codePointAt(0),i*4):out.writeUInt32BE(ch.codePointAt(0),i*4));return out;};
    const text='中文\r\n😀 café\uFEFF\uFFFD';
    const cases=[
        ['utf8',u8(text),text],['utf8-bom',bom('efbbbf',u8(text)),text],
        ['utf16le-bom',bom('fffe',u16(text)),text],['utf16be-bom',bom('feff',Buffer.from(u16(text)).swap16()),text],
        ['utf32le-bom',bom('fffe0000',u32(text,true)),text],['utf32be-bom',bom('0000feff',u32(text,false)),text],
        ['literal-replacement',u8('valid \uFFFD'), 'valid \uFFFD'],['double-bom',bom('efbbbf',u8('\uFEFFx')),'\uFEFFx'],
        ['empty',Buffer.alloc(0),''],['bom-only',Buffer.from('efbbbf','hex'),''],
        ['invalid-utf8',Buffer.from('e228a1','hex'),null],
        ['truncated-utf16le',Buffer.from('fffe4100ff','hex'),null],
        ['truncated-utf16be',Buffer.from('feff0041ff','hex'),null],
        ['lone-utf16-surrogate',Buffer.from('fffe00d8','hex'),null],
        ['invalid-utf32',Buffer.from('fffe000000001100','hex'),null],
        ['partial-utf32',Buffer.from('0000feff00000041ff','hex'),null],
        ['bomless-utf16-nul',u16('ABC'),null],['latin1-invalid-utf8',Buffer.from('e9','hex'),null],
        ['literal-nul',u8('A\u0000B'),null]
    ];
    const rows=[];
    for(const [name,bytes,expected] of cases){
        const path=join(d,name+'.md');writeFileSync(path,bytes);
        // The three pinned memory read sites use precisely this Node UTF-8 call.
        const plain=await readFile(path,'utf-8');
        const helper=await readFileWithEncoding(path);
        let strict=null,error=false;
        try{strict=decodeInstruction(bytes);}catch{error=true;}
        const expectedAccept=expected!==null;
        const actualMatch=expectedAccept?strict?.text===expected:error;
        if(!actualMatch)throw new Error('strict policy oracle mismatch: '+name);
        const cli=spawnSync(process.execPath,['instruction-text-receipt.mjs',path],{encoding:'utf8'});
        if(cli.status!==(error?2:0))throw new Error('CLI mismatch');
        if(!error&&JSON.parse(cli.stdout).textSha256!==strict.receipt.textSha256)throw new Error('CLI digest mismatch');
        rows.push({case:name,expected_accept:expectedAccept,plain_matches:expectedAccept?plain===expected:null,
            helper_matches:expectedAccept?helper===expected:null,helper_well_formed:helper.isWellFormed(),
            helper_contains_nul:helper.includes('\u0000'),strict_accept:!error,cli_exit:cli.status,
            raw_sha256:sha256(bytes),text_sha256:strict?.receipt.textSha256??null});
    }
    console.log(JSON.stringify({source_commit:'65067659da4db7a7f354379b7aa118b3cf2b749a',pins,verified_plain_read_sites:3,
        scope:'native helper and read sites, invented files, not full Gemini execution',rows},null,2));
}finally{rmSync(d,{recursive:true,force:true});}
