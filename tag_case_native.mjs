// Replays only the pinned, ordinary string conversion from Linkwarden.
// No AI provider, server, database, browser, or account is invoked.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {receipt} from './tag_case_receipt.mjs';
const [utils,worker]=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
function hash(s){return createHash('sha256').update(s).digest('hex');}
if(hash(utils)!=='3507a3cc725b351d4bb9f8ac3f339d6bfad912ad11401b664f1bdf0210ec22fd'||
hash(worker)!=='44bc4a0f12d7ff32401c51e9807270e3cfca61e6a1ad985a26dc5bffd81c8241')throw Error('source pin mismatch');
const body=utils.match(/export function titleCase\(str: string\) \{([\s\S]*?)\n\}/)[1];
if(!worker.includes('tag.length > 3 ? titleCase(tag.toLowerCase()) : tag')) throw Error('mapping changed');
const titleCase=new Function('str',body);
const native=tag=>tag.length>3?titleCase(tag.toLowerCase()):tag;
const approved=['REST API','Rest Api','AWS Lambda','Aws Lambda','HTML','Html','PostgreSQL','Postgresql','AI Agents','Ai Agents','SQL','AI','iOS','iOS App','IoS App','机器学习','ÅPI Tools','Åpi Tools','𠀀','A  B','A  b','emoji 🌙','v2 API','V2 Api'];
const delivered=approved.map(native);
const report=receipt(approved,delivered);
console.log(JSON.stringify({approved,delivered,report,unchanged:receipt(approved,approved)},null,2));
