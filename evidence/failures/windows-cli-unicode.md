# Windows qualification — legacy stdout encoding

Observed on revision e1229d76724ba1345b9ce14663117b891b4309a7, workflow 47361261620, both Windows jobs 145139088956 and 145139089199. All scientific tests and fresh-wheel installation passed before the CLI experiment printed a JSON payload containing the Unicode path Ω orbit. CP1252 redirected stdout raised UnicodeEncodeError at cli.emit; the valid bundle could already exist despite the command failing.

Root cause: JSON serialization used ensure_ascii=False even when the stream could not encode the path. Earliest invalidated phase: public CLI boundary implementation (A3/F4/F5).

Repair: lossless ASCII-escaped JSON on stdout (JSON parsers recover original Unicode); diagnostic stderr uses backslash replacement only for characters not representable in its encoding. Filesystem paths and scientific data serialization are unchanged. Add subprocess regressions for strict CP1252 and ASCII output/error streams, preserving the original Unicode/space-path wheel smoke and complete matrix. No CI gate weakened.

Pre-repair evidence: both Ubuntu lanes, scoped 91-test suite and measured workloads job succeeded; Windows release qualification failed. Do not mark the repaired head green until its own tests complete.
