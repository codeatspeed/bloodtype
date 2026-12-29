"""Writes the list of key prefixes, assembler/secrets.txt, from the rules of two scanners: Betterleaks (MIT), https://github.com/betterleaks/betterleaks,
and the own rules of Kingfisher (Apache-2.0), https://github.com/mongodb/kingfisher.

    python scripts/secret_prefixes.py betterleaks/config/betterleaks.toml kingfisher/crates/kingfisher-rules/generated/rules/kingfisher.yml

It takes the rules that begin with fixed text, `ghp_` or `sk-ant-api03-`, and what may follow. The other rules look for the name of a
service beside the key, such as `abuseipdb`. Their names go into the list too, as lines that begin with `=`.
"""
import pathlib
import re
import sys
import tomllib
from re import _parser,_constants as op
def norm(p):
    p=p.replace("(?-i:","(?:").replace("[[:alnum:]]","[A-Za-z0-9]").replace("\\z","\\Z")
    p=re.sub(r"\(\?P<\w+>","(?:",p) if p.count("(?P<")>3 else p
    fold="(?i)" in p or "(?i:" in p
    p=re.sub(r"(?<!\\)\(\?i\)","",p); p=re.sub(r"\(\?i:","(?:",p)
    p=re.sub(r"\(\?s\)|\(\?x\)","",p)
    return p,fold
def chars(k,v):
    if k is op.LITERAL: return {chr(v)}
    if k is op.IN:
        out=set(); neg=False
        for kk,vv in v:
            if kk is op.NEGATE: neg=True
            elif kk is op.LITERAL: out.add(chr(vv))
            elif kk is op.RANGE: out|={chr(c) for c in range(vv[0],min(vv[1],255)+1)}
            elif kk is op.CATEGORY:
                n=str(vv); out|=set("0123456789") if n.endswith("CATEGORY_DIGIT") else set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_") if n.endswith("CATEGORY_WORD") else set(" ") if n.endswith("CATEGORY_SPACE") else set(map(chr,range(33,127)))
        return ({chr(c) for c in range(33,127)}-out) if neg else out
    if k is op.ANY: return {chr(c) for c in range(33,127)}
    if k is op.NOT_LITERAL: return {chr(c) for c in range(33,127)}-{chr(v)}
def seqs(tree):
    """All ways through, as lists of (charset, least, most); branches expanded, capped."""
    ways=[[]]
    for k,v in tree:
        if k in (op.LITERAL,op.IN,op.ANY,op.NOT_LITERAL): add=[[(frozenset(chars(k,v)),1,1)]]
        elif k is op.SUBPATTERN: add=seqs(v[-1])
        elif k is op.BRANCH: add=[w for b in v[1] for w in seqs(b)]
        elif k in (op.MAX_REPEAT,op.MIN_REPEAT):
            lo,hi,sub=v; inner=seqs(sub)
            if len(sub)==1 and sub[0][0] in (op.LITERAL,op.IN,op.ANY,op.NOT_LITERAL): add=[[(inner[0][0][0],lo,hi if hi is not op.MAXREPEAT else 9999)]]
            else: add=[w*max(lo,0) for w in inner] if lo else [[]]+inner
        else: add=[[]]
        ways=[a+b for a in ways for b in add][:64]
    return ways
def groups(tree,out):
    for k,v in tree:
        if k is op.SUBPATTERN:
            if v[0]: out.append(v[-1])
            groups(v[-1],out)
        elif k is op.BRANCH: [groups(b,out) for b in v[1]]
        elif k in (op.MAX_REPEAT,op.MIN_REPEAT): groups(v[2],out)
    return out
def split(way):
    pre=""; i=0
    for cs,lo,hi in way:
        if lo==hi and len(cs)==1: pre+=next(iter(cs))*lo; i+=1
        else: break
    rest=way[i:]; cs=set().union(*(c for c,_,_ in rest)) if rest else set()
    return pre,cs,sum(lo for _,lo,_ in rest)
def rules(path,key="regex"):
    for r in tomllib.load(open(path,"rb"))["rules"]:
        if key not in r: continue
        p,fold=norm(r[key])
        try: tree=_parser.parse(p)
        except Exception as e: yield r["id"],None,str(e),fold,r; continue
        g=groups(tree,[]); yield r["id"],[split(w) for w in seqs(g[-1] if g else tree)],g and True,fold,r
# Not secret, or found in another way: ids, addresses of servers, and what begins with a URL.
SKIP = {"aikido-client-id", "canva-client-id", "intra42-client-id", "lark-app-id", "ramp-client-id", "supabase-project-url", "upstash-redis-rest-url.1", "upstash-vector-rest-url.1", "zoho-client-id.1",
        "generic-credential-uri", "mongodb-connection-string", "slack-webhook-url", "private-key", "mongodb-atlas-service-account-id", "lob-api-key", "freemius-secret-key", "slack-legacy-token",
        "slack-legacy-workspace-token", "slack-user-token", "slack-config-access-token", "slack-config-refresh-token", "aws-amazon-bedrock-api-key-short-lived"}
# Words that are no name of a service, or that assembler/keys.py has already.
PLAIN = set("access accesskey accesstoken account accountid accountkey accountname atlasv1 auth client contentfulspaceid credential curl email fbid incomingwebhook login passw password secret storage tenant token user xapikey".split())
ALNUM = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
def own(path):
    """Kingfisher's rules: `id:` and an indented `pattern: |`, which is all that is needed of the YAML."""
    for name, block in re.findall(r"^  id: (\S+)\n  pattern: \|-?\n((?:    .*\n|\n)+)", pathlib.Path(path).read_text(encoding="utf-8"), re.M):
        pattern, fold = norm(re.sub(r"\(\?x?i?x?\)", lambda m: "(?i)" if "i" in m[0] else "", block))
        try:
            found = groups(_parser.parse(pattern, re.X), [])
        except re.error:
            continue
        best = max(([split(way) for way in seqs(g)] for g in found), key=lambda ways: min(len(p) for p, _, _ in ways), default=[])
        if not re.search(r"\.(api-)?url$|endpoint|api-host|resource|connection-string|client-id", name):
            yield name, best, True, fold, {"keywords": []}


if __name__ == "__main__":
    found, services = {}, set()
    for name, ways, _, fold, rule in [*rules(sys.argv[1]), *own(sys.argv[2])]:
        if ways and min(len(p) for p, _, _ in ways) < 3:
            services |= {re.sub(r"[ _-]", "", k) for k in rule["keywords"] if re.fullmatch(r"[a-z][a-z0-9 _-]{3,}", k)} - PLAIN
        if name in SKIP or not ways or min(len(p) for p, _, _ in ways) < 3:
            continue
        for prefix, after, least in ways:
            if least < 8 or " " in prefix:
                continue
            kind = "hex" if after & ALNUM <= set("0123456789abcdefABCDEF") else "any"
            row = found.setdefault(prefix, [least, kind, set(), name.split(".")[0]])
            row[0], row[2] = min(row[0], least), row[2] | (after & set("-_.+/=%~:"))
            row[1] = "any" if kind == "any" else row[1]
    out = pathlib.Path(__file__).resolve().parent.parent / "assembler/secrets.txt"
    text = ["# How keys begin: prefix, how many characters follow at least, which (any letter or digit, or hex), and which others, and whose it is.",
            "# Made by scripts/secret_prefixes.py from the rules of Betterleaks (MIT License, Copyright (c) 2026 Zachary Rice, https://github.com/betterleaks/betterleaks)",
            "# and Kingfisher (Apache License 2.0, Copyright 2025-2026 MongoDB, Inc., https://github.com/mongodb/kingfisher). The licences are in LICENSES-secrets.txt."]
    text += [f"{p}\t{n}\t{kind}\t{''.join(sorted(more)) or '-none-'}\t{name}" for p, (n, kind, more, name) in sorted(found.items())]
    text += [f"={name}" for name in sorted(services)]
    out.write_text("\n".join(text) + "\n", encoding="utf-8")
    print(len(found), "prefixes,", len(services), "names")
