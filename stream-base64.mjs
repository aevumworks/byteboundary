// Strict padded RFC-style standard-alphabet Base64 over arbitrary ASCII chunks.
// Returned prefixes are provisional until finish() succeeds.
export class Base64DecodeStream {
  #carry="";
  #terminal=false;
  #closed=false;
  #highWater=0;
  get pendingHighWater(){ return this.#highWater; }
  #fail(message){
    this.#closed=true; this.#carry="";
    throw new Error(message);
  }
  write(chunk){
    if(this.#closed) throw new Error("stream is closed");
    if(typeof chunk!=="string" || chunk.length>65536 || /[^A-Za-z0-9+/=]/.test(chunk))
      return this.#fail("expected bounded standard Base64 ASCII");
    if(this.#terminal && chunk.length) return this.#fail("data after terminal padding");
    const source=this.#carry+chunk;
    const eq=source.indexOf("=");
    const limit=eq<0 ? Math.floor(source.length/4)*4 : Math.floor(eq/4)*4;
    const prefix=source.slice(0,limit);
    let tail=source.slice(limit), final=Buffer.alloc(0);
    if(eq>=0){
      if(tail.length>4 || !/^(?:[A-Za-z0-9+/]{2}={1,2}|[A-Za-z0-9+/]{3}=)$/.test(tail))
        return this.#fail("invalid padding");
      if(tail.length===4){
        final=Buffer.from(tail,"base64");
        if(final.toString("base64")!==tail) return this.#fail("noncanonical padding bits");
        this.#terminal=true; tail="";
      }
    }
    this.#carry=tail; this.#highWater=Math.max(this.#highWater,tail.length);
    return Buffer.concat([Buffer.from(prefix,"base64"),final]);
  }
  finish(){
    if(this.#closed) throw new Error("stream is closed");
    if(this.#carry.length) return this.#fail("incomplete terminal quantum");
    this.#closed=true;
    return Buffer.alloc(0);
  }
}
