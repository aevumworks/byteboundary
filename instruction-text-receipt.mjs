import {createHash} from 'node:crypto';
import {openSync,closeSync,readSync,fstatSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const MAX_BYTES=8*1024*1024;
export const sha256=(value)=>createHash('sha256').update(value).digest('hex');

function encodingOf(bytes){
    const hex=bytes.subarray(0,4).toString('hex');
    for(const [prefix,name] of [['fffe0000','utf32le'],['0000feff','utf32be'],['efbbbf','utf8'],['fffe','utf16le'],['feff','utf16be']])
        if(hex.startsWith(prefix)) return {encoding:name,bomBytes:prefix.length/2};
    return {encoding:'utf8',bomBytes:0};
}

export function decodeInstruction(bytes){
    if(!Buffer.isBuffer(bytes)||bytes.length>MAX_BYTES)throw new TypeError('bounded Buffer required');
    const {encoding,bomBytes}=encodingOf(bytes);
    const data=bytes.subarray(bomBytes);
    let text;
    if(encoding.startsWith('utf32')){
        if(data.length%4)throw new Error('partial UTF-32 unit');
        const parts=[];
        for(let i=0;i<data.length;i+=4){
            const cp=encoding==='utf32le'?data.readUInt32LE(i):data.readUInt32BE(i);
            if(cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))throw new Error('invalid UTF-32 scalar');
            parts.push(String.fromCodePoint(cp));
        }
        text=parts.join('');
    }else{
        const label={utf8:'utf-8',utf16le:'utf-16le',utf16be:'utf-16be'}[encoding];
        // Strip exactly the explicit first BOM, not a subsequent literal FEFF.
        text=new TextDecoder(label,{fatal:true,ignoreBOM:true}).decode(data);
    }
    if(text.includes('\u0000'))throw new Error('NUL is forbidden in this instruction text policy');
    return {text,receipt:{encoding,bomBytes,rawBytes:bytes.length,rawSha256:sha256(bytes),
        textUtf8Bytes:Buffer.byteLength(text,'utf8'),textSha256:sha256(Buffer.from(text,'utf8'))}};
}

export function readInstruction(path,rawPin,textPin){
    const fd=openSync(path,'r');
    try{
        const a=fstatSync(fd);
        if(!a.isFile()||a.size>MAX_BYTES)throw new Error('bounded ordinary file required');
        const buffer=Buffer.alloc(MAX_BYTES+1);
        let total=0;
        while(total<buffer.length){
            const n=readSync(fd,buffer,total,buffer.length-total,null);
            if(!n)break;
            total+=n;
        }
        const b=fstatSync(fd);
        if(total>MAX_BYTES||a.size!==total||a.size!==b.size||a.mtimeMs!==b.mtimeMs)
            throw new Error('size budget or file changed');
        const {receipt}=decodeInstruction(buffer.subarray(0,total));
        if(rawPin!==undefined&&receipt.rawSha256!==rawPin)throw new Error('raw digest mismatch');
        if(textPin!==undefined&&receipt.textSha256!==textPin)throw new Error('decoded text digest mismatch');
        return receipt;
    }finally{closeSync(fd);}
}

if(import.meta.url===pathToFileURL(process.argv[1]??'').href){
    try{
        const [path,...args]=process.argv.slice(2);
        if(!path||args.length%2)throw new Error('usage: node instruction-text-receipt.mjs FILE [--require-raw-sha256 HEX] [--require-text-sha256 HEX]');
        const options=new Map();
        for(let i=0;i<args.length;i+=2){
            if(!['--require-raw-sha256','--require-text-sha256'].includes(args[i])||options.has(args[i])||!(/^[a-f0-9]{64}$/.test(args[i+1])))
                throw new Error('invalid or duplicate digest option');
            options.set(args[i],args[i+1]);
        }
        console.log(JSON.stringify(readInstruction(path,options.get('--require-raw-sha256'),options.get('--require-text-sha256'))));
    }catch(error){console.error('Instruction text unavailable: '+error.message);process.exitCode=2;}
}
