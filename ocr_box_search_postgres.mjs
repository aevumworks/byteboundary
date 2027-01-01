// Replays an isolated synthetic PostgreSQL predicate, not the Immich server.
import {PGlite} from '@electric-sql/pglite';
import {pg_trgm} from '@electric-sql/pglite/contrib/pg_trgm';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const source=readFileSync(process.argv[2]);
const digest=createHash('sha1').update('blob '+source.length+'\0').update(source).digest('hex');
assert.equal(digest,'ac8a159a935aef40ee62e8830c6286d7af36d8b2');
const text=source.toString('utf8');
assert.equal(text.split('%>> f_unaccent(').length>=3,true);
const code=text.slice(text.indexOf('const isCJK ='),text.indexOf('// needed to properly type the return')).replaceAll(': number','').replaceAll(': boolean','').replaceAll(': string[]','').replaceAll(': string','').replace('export const','const');
const tokenize=new Function(code+'\nreturn tokenizeForSearch;')();
const db=new PGlite({extensions:{pg_trgm}});
try {
await db.exec('CREATE EXTENSION pg_trgm');
const {rows:[version]}=await db.query("select version(), current_setting('pg_trgm.strict_word_similarity_threshold') as threshold");
const phrases=['卡详情','银行卡','会员卡','卡','电子名片','中间','中央','图纸','建筑图纸','图','资料卡','㐀资料','资料㐀','中文图','图纸比对','カード','카드','card','ticket','卡 详情','中 文','无关',''];
let observations=[];
for(const query of ['卡','中','图','㐀','卡详情','カード','card']) {
  const single=/^[\u3400-\u4dbf\u4e00-\u9fff]$/u.test(query);
  for(const raw of phrases) {
    const indexed=tokenize(raw).join(' '), tok=tokenize(query).join(' ');
    const {rows:[r]}=await db.query('select strict_word_similarity($1,$2) as similarity,$2 %>> $1 as native, strpos($2,$1)>0 as literal',[tok,indexed]);
    const candidate=single?r.literal:r.native;
    const expected=[...raw].includes(query);
    if(single) assert.equal(candidate,expected);
    else assert.equal(candidate,r.native);
    observations.push({query,raw,indexed,...r,single,candidate,...(single?{expected}:{})});
  }
}
console.log(JSON.stringify({version,sourceBlob:digest,observations},null,2));
} finally {await db.close();}
