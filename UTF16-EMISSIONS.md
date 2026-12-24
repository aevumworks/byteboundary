# UTF-16LE: joining decoded text is a different contract from transcoding each emission

A decoder can return pieces whose combined JavaScript string is correct,
while converting each piece separately to UTF-8 changes the final text.
This experiment uses only five short, **valid** UTF-16LE strings, all
partitions of each byte sequence, and actual native APIs. No external
services or malformed inputs are used.

```sh
node node-utf16-emissions.mjs
node --test node-utf16-emissions.test.mjs
```

Observed independently on Linux Node 22.24.0 and 24.24.0 (both ICU 78.3):

| Fixture | Partitions | StringDecoder joined mismatch | StringDecoder independently UTF-8-encoded emissions mismatch | TextDecoder independently encoded emissions mismatch |
| --- | ---: | ---: | ---: | ---: |
| A + dodo emoji + B | 128 | 0 | 64 | 0 |
| Dodo emoji | 8 | 0 | 4 | 0 |
| Two bird emoji | 128 | 0 | 96 | 0 |
| Two Chinese BMP characters | 8 | 0 | 0 | 0 |
| Literal BOM + dodo emoji + B | 128 | 0 | 64 | 0 |
| Total | 400 | 0 | 228 | 0 |

For the first fixture, cutting after 5 bytes produced the JavaScript
emissions `"A\ud83e"`, `"\udda4B"`, and an empty final emission.
Joining first recovered `A🦤B`; independently converting and concatenating
the UTF-8 bytes yielded `A��B`. All 228 mismatching partitions contained at
least one non-well-formed JavaScript emission. Encoding after joining
preserved all 400 references. The streaming `TextDecoder('utf-16le',
{fatal:true,ignoreBOM:true})` preserved all 400 under both contracts.
The BOM option explicitly retains the literal U+FEFF in this fixture.

The [Node StringDecoder documentation](https://nodejs.org/api/string_decoder.html)
and [TextDecoder streaming API](https://nodejs.org/api/util.html#textdecoderdecodeinput-options)
are the starting references. If each output chunk must independently
be a well-formed Unicode string or independently transcoded, test that
contract as well as concatenation. These observations do not mean all
StringDecoder uses corrupt text, do not measure a field failure rate
or prove other runtimes behave the same, and are not a security report.
No library is patched or upstream issue posted by this experiment.
