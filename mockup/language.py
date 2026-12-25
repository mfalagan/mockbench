"""Prototype 12. A small core; everything else is a file on the bench, written in the language itself.
A file is the inside of a declaration. bench save is let, for the bench's own scope.
Where text is expected, words are text, up to the next keyword or comma; {name} puts a value in.  Everywhere else, a word is a name."""
import re,sys,difflib
from textwrap import dedent
import core as M
from core import Bad,Fail,World,Exec,Check,STATES,LINES,CONST,show
T={"i":"%","m":"@","n":"#","t":"~","s":":","b":"?"}; L2K={"i":"image","m":"moment","n":"number","t":"duration","s":"text","b":"truth"}; K2P={v:T[k] for k,v in L2K.items()}
NAME={"i":"image","m":"moment","n":"number","t":"time","s":"text","b":"yes/no"}; K2L={v:k for k,v in L2K.items()}
ID=r"[A-Za-z_][\w-]*"; DUR=re.compile(r"(\d+(?:\.\d+)?)(ms|s|m|h)$"); NUM=re.compile(r"(0x[0-9a-fA-F]+|\d+)$")
ACTIONS={"hold":"moment","release":"moment","send":"moment","serve":"moment","push":"image","call":"number","read":"number","print":"void","fail":"void","wait":"moment"}
GRAMMAR=set("let takes return if else repeat as each in break attempt within unless finally is has matches idle since and or not true false".split())
KEY=GRAMMAR|set(ACTIONS)|set(STATES)|set(LINES); OPW={"is","has","matches","idle","and","or","within","unless","since","+","-","*","/","%","<",">","<=",">="}
TAIL=("within","unless","and","or")
TOK=re.compile(r'"(?:[^"\\\n]|\\.)*"|<=|>=|[<>(){},\n]|[^\s<>(){},"]+')
def argv(a):
    """Words from a shell on the bench itself, put back into a line of text."""
    q=lambda w:'"'+w.replace('"','\\"')+'"'
    return " ".join(w if w and not re.search(r'[\s"]',w) else q(w[:-1])+"," if w[-1:]=="," else q(w) for w in a)      # a last comma joins, as it does over SSH
def plain(kind): return kind.replace("duration","time").replace("truth","yes/no")
def a(kind): k=plain(kind); return ("an " if k[0] in "aeiou" else "a ")+k if k!="text" else k
class Lib:
    """Saved names: values and functions."""
    def __init__(s): s.v={}; s.src={}; s.fn={}; s.open=[]; s.uses={}
    def copy(s): n=Lib(); n.v=dict(s.v); n.src=dict(s.src); return n
    def func(s,n):
        if n not in s.fn:
            if n in s.open: raise Bad(f"{n} uses itself; use repeat")
            s.open.append(n)
            try: p=P(s.src[n],s,n); f=p.file(); s.fn[n]=f; s.uses[n]=p.used
            finally: s.open.pop()
        return s.fn[n]
class P:
    n=0
    def __init__(s,src,lib,me=None): s.src=src; s.p=0; s.lib=lib; s.me=me; s.sc=[{}]; s.par=0; s.fns=lib.__dict__.setdefault("inner",{}); s.rets=[None]; s.used=set(); s.unset=set(); s.push=False
    @property
    def ln(s): return s.src.count("\n",0,s.p)+1
    def err(s,m,ln=None): raise Bad(f"line {ln or s.ln}: {m}"+(f" (in {s.me})" if s.me else ""))
    # reading words
    def skip(s,nl=False):
        while s.p<len(s.src):
            c=s.src[s.p]
            if c in" \t\r" or c=="\n" and(nl or s.par): s.p+=1
            elif s.src.startswith("//",s.p): s.p=(s.src.find("\n",s.p)+len(s.src)+1)%(len(s.src)+1) if "\n" in s.src[s.p:] else len(s.src)
            else: break
    def look(s,k=0):
        s.skip(); p=s.p; w=None
        for _ in range(k+1):
            s.skip(); m=TOK.match(s.src,s.p)
            if not m:
                if s.p<len(s.src): s.err("unclosed text")
                w=None; break
            w=m[0]; s.last=m.end(); s.p=m.end()
        s.p=p; return w
    def at(s,*v): return s.look() in v
    def eat(s,*v):
        w=s.look()
        if w in v and w is not None: s.p=s.last; return w
    def end(s): return s.look() in(None,"\n",",","}",")")
    def got(s): w=s.look(); return "the end" if w is None else "the end of the line" if w=="\n" else w
    def take(s,what):
        if s.end(): s.err(f"expected {what}, got {s.got()}")
        w=s.look()
        if w.endswith(';'): s.err('no ; is needed: a line ends by itself')
        s.p=s.last; return w
    def need(s,v):
        if not s.eat(v): s.err(f"expected {v}, got {s.got()}")
    # names
    def find(s,n): return next((c[n] for c in reversed(s.sc) if n in c),None)
    def new(s,kind=None,what="a name"):
        """name or name:type; returns the name and the kind if it is written"""
        ln=s.ln; w=s.take(what); m=re.fullmatch(f"({ID})(?::([a-z]+))?",w)
        if not m: s.err(f"{w} is not a name",ln)
        if m[1] in KEY: s.err(f"{m[1]} is a word of the language",ln)
        if m[2] and m[2] not in L2K: s.err(f"{m[2]} is not a type; they are "+", ".join(f"{k} ({v})" for k,v in NAME.items()),ln)
        k=L2K[m[2]] if m[2] else kind
        if kind and k!=kind: s.err(f"{m[1]} is {a(kind)} here",ln)
        return m[1],k
    def own(s,n,k):
        if n in s.sc[-1]: s.err(f"{n} already exists here")
        P.n+=1; v=f"{K2P[k]}{n}__{P.n}"; s.sc[-1][n]=v; return v
    def missing(s,n,ln,brace=False):
        z=difflib.get_close_matches(n,[x for c in s.sc for x in c]+[*s.lib.v,*s.lib.src,*ACTIONS],1,.6)
        if "-" in n and all(s.find(x) or not re.match("[A-Za-z]",x) for x in n.split("-")): s.err(f"{n} is one word; write spaces around the -",ln)
        s.err(f"no {n} here"+(f"; did you mean {z[0]}?" if z else "")+("." if brace and not z else "")+(f" For the braces themselves, write {{{{{n}}}}}" if brace else ""),ln)
    def value(s,w,ln,brace=False):
        m=re.fullmatch(f"({ID})(?:\\.(\\w+))?",w)
        if not m: s.err(f"expected a value, got {w}",ln)
        v=s.find(m[1])
        if v is None and m[1] in s.lib.v:
            s.used.add(m[1]); k,x=s.lib.v[m[1]]; v=("var",ln,K2P[k]+m[1]) if k in("image","moment") else ("lit",ln,k,x)
        elif v and v[0]!="=": v=("var",ln,v)
        if v is None or v[0]=="=":
            if v or m[1] in s.lib.src: 
                if brace: s.err(f"{m[1]} is a function; give its result a name first",ln)
                return s.call(m[1],ln)
            if m[1] in KEY: s.err(f"expected a value, got {w}",ln)
            s.missing(m[1],ln,brace)
        return ("part",ln,v,("text",m[2])) if m[2] else v
    def kind(s,x):
        t=x[0]
        if t=="lit": return x[2]
        if t=="bootno": return "moment"
        if t=="var": return "number" if x[2] in CONST else M.SIG[x[2][0]]
        if t in("join","text"): return "text"
        if t=="part": return "image" if x[3][1]=="image" else "text"
        if t=="not": return "truth"
        if t=="wait": return "moment"
        if t=="verb": return ACTIONS[x[2]]
        if t=="call": return s.ret(x[2])
        if t=="bin":
            if x[2] not in "+-*/%": return "truth"
            l,r=s.kind(x[3]),s.kind(x[4])
            if x[2]=="-" and l==r=="moment" or x[2]=="/" and l==r=="duration": return "duration" if x[2]=="-" else "number"
            return "duration" if "duration" in(l,r) and "moment" not in(l,r) else l
        return "truth"
    def ret(s,i): return (s.fns.get(i) or s.lib.func(i))[4]
    # text
    def chunk(s):
        """one run of non-blank characters, or a quoted piece; None at the end of the line"""
        while s.p<len(s.src) and(s.src[s.p] in" \t\r" or s.par and s.src[s.p]=="\n"): s.p+=1
        r=s.src[s.p:]
        if not r or r[0] in"\n," or r.startswith("//") : return None
        if r[0]=='"':
            m=re.match(r'"((?:[^"\\\n]|\\.)*)"',r)
            if not m: s.err("unclosed text")
            return m[1].replace('\\"','"'),True,s.p+m.end()
        w=re.match(r"[^\s]+",r)[0]
        if s.par and w.count(")")>w.count("("): w=w[:w.rindex(")")]
        if w!="," and w.endswith(","): w=w[:-1]
        return (w,False,s.p+len(w)) if w else None
    def words(s,stops,what):
        out=[]; ln=s.ln
        while c:=s.chunk():
            if not c[1] and(c[0]=="}" or c[0] in stops): break
            glue=bool(out) and s.src[s.p-1] not in" \t\r\n"; out.append((" " if out and not glue else "")+c[0]); s.p=c[2]
        out or s.err(f"expected {what}, got {s.got()}",ln); return "".join(out)
    def text(s,stops=()):
        ln=s.ln; w=s.words(stops,"text"); ps=[]; i=0; lit=""
        for m in re.finditer(r"\{\{|\}\}|\{("+ID+r"(?:\.\w+)?)\}",w):
            lit+=w[i:m.start()]; i=m.end()
            if not m[1]: lit+=m[0][0]; continue
            if lit: ps.append(("lit",ln,"text",lit)); lit=""
            ps.append(s.value(m[1],ln,True))
        lit+=w[i:]
        if lit or not ps: ps.append(("lit",ln,"text",lit))
        return ps[0] if len(ps)==1 and ps[0][0]=="lit" else ("join",ln,ps)
    def pattern(s):
        ln=s.ln; w=s.words(TAIL+("{",),"a pattern")
        try: return "lit",ln,"pattern",re.compile(w.replace("(?<","(?P<"))
        except re.error as e: s.err(f"bad pattern: {e}",ln)
    # structure
    def seps(s):
        while s.p<len(s.src):
            s.skip()
            if s.src[s.p:s.p+1]=="\n": s.p+=1
            else: break
    def lines(s,close):
        b=[]; s.seps()
        while True:
            if s.look() is None:
                if close: s.err("missing }")
                return b
            if s.at("}"):
                if not close: s.err("} without {")
                s.eat("}"); return b
            x=s.stmt(); x and b.append(x)
            if s.at("\n"): s.seps()
            elif s.eat(","):
                s.seps()
                if s.look() in(None,"}"): s.err("a comma joins two actions; nothing follows this one")
            elif s.look() not in(None,"}"): s.err(f"did not expect {s.look()}; end the line or write a comma before it")
    def block(s,new=()):
        s.need("{"); s.sc.append(dict(new)); b=s.lines(True); s.sc.pop(); return b
    def after(s,w):
        p=s.p; s.skip(True)
        if s.eat(w): return True
        s.p=p
    def bind(s,n,k): s.sc.append({}); v=s.own(n,k); return v,s.sc.pop()
    def tail(s):
        w=u=None
        while s.at("within","unless"):
            if s.eat("within"): w=s.sum()
            else: s.eat("unless"); u=s.cond()
        return w,u
    def params(s):
        ps=[]
        if s.eat("takes"):
            while s.look() not in("{","\n",None):
                if ps and ps[-1][0]=="text": s.err("text runs to the end of the line, so it must be the last value")
                l2=s.ln; n,k=s.new(None,"a name"); d=s.atom(k) if s.eat("=") else None; cap=s.atom(k) if s.eat("within") else None
                k=k or(d and s.kind(d)) or s.err(f"{n} needs a type: "+", ".join(f"{n}:{x} ({y})" for x,y in NAME.items()),l2); ps.append((k,s.own(n,k),d,cap))
            ps or s.err("takes needs at least one name")
        return ps
    def function(s,ln):
        """takes ... { ... }: the names around it stay visible inside, as in any block"""
        s.sc.append({}); hold,s.rets=s.rets,[None]; ps=s.params(); b=s.block(); f=(ln,None,ps,b,s.rets[0] or "void"); s.sc.pop(); s.rets=hold; return f
    def file(s):
        """A saved file is the inside of its declaration: a takes line if it needs values, then its lines."""
        s.seps(); ln=s.ln; ps=s.params(); s.at("{") and s.err("in a file, takes ends with its line; the rest of the file is the function")
        s.rets=[None]; b=s.lines(False); s.flow(b,set()); return ln,None,ps,b,s.rets[0] or "void"
    def stmt(s):
        ln=s.ln
        if s.at("attempt","within","unless"):
            n=None
            if s.eat("attempt"): n=1 if s.at("{","within","unless") else s.sum()
            w,u=s.tail(); b=s.block(); o=f=y=None
            if s.after("else"):
                new={}
                if s.eat("as"): y,new=s.bind(s.new("text")[0],"text")
                o=s.block(new)
            if s.after("finally"): f=s.block()
            return "guard",ln,n,w,u,b,y,o,f
        if s.eat("if"):
            c=s.cond(); b=s.block(); o=[]
            if s.after("else"): o=[s.stmt()] if s.at("if") else s.block()
            return "if",ln,c,b,o
        if s.eat("repeat"):
            n=v=None; new={}
            if not s.at("{","as"): n=s.sum()
            if s.eat("as"): v,new=s.bind(s.new("number")[0],"number")
            return "repeat",ln,n,None,v,None,None,s.block(new)
        if s.eat("each"):
            n,k=s.new(); s.need("in"); xs=[]
            while not s.at("{"):
                if k=="text": c=s.chunk() or s.err("expected {"); s.p=c[2]; xs.append(("lit",ln,"text",c[0]))
                else: xs.append(s.atom(k)); k=k or s.kind(xs[0])
            xs or s.err("each needs something to go through",ln)
            v,new=s.bind(n,k); return "each",ln,v,("list",ln,xs),None,None,s.block(new)
        if s.eat("let"):
            n,k=s.new()
            if s.at("takes","{"):
                k and s.err("what a function returns is worked out, not written",ln)
                if n in s.sc[-1]: s.err(f"{n} already exists here",ln)
                f=s.function(ln); P.n+=1; i=f"{n}__{P.n}"; s.fns[i]=f; s.sc[-1][n]="="+i; return "fun",ln,i
            if not s.eat("="):
                k or s.err(f"{n} needs a value or a type, such as {n}:t",ln); v=s.own(n,k); s.unset.add(v); return "let",ln,v,("lit",ln,k,{"image":"","text":""}.get(k,0))
            s.skip(True)
            x=s.right(k); k=k or s.kind(x)
            if k=="void": s.err("this gives no value",ln)
            return "let",ln,s.own(n,k),x
        if s.eat("return"):
            x=None if s.end() else s.right(None); k=s.kind(x) if x else "void"; s.rets[0]=s.rets[0] or k; return "return",ln,x
        if s.eat("break"): return "break",ln
        if s.look(1)=="=":
            n=s.take("a name"); v=s.find(n)
            if not v: s.err(f"{n} is saved on the bench; only bench save changes it" if n in s.lib.v or n in s.lib.src else f"{n} does not exist; create it with let {n} = ...",ln)
            if v[0]=="=": s.err(f"{n} is a function; it cannot change",ln)
            s.eat("="); s.skip(True); return "set",ln,v,s.right(M.SIG[v[0]])
        return "do",ln,s.action()
    def right(s,k):
        if k=="text": return s.text()
        if k=="moment" and NUM.match(s.look() or ""): return s.atom(k)
        w=s.look()
        if w in ACTIONS: return s.action()
        return s.cond()
    def action(s):
        ln=s.ln; c=s.take("an action")
        if c in ACTIONS:
            if c=="wait":
                w=s.look() or ""
                if DUR.match(w) or (s.find(w) or " ")[0]=="~" or s.lib.v.get(w,[0])[0]=="duration": return "wait",ln,s.sum(),*s.tail()
                x=s.cond(); return "wait",ln,x,*s.tail()
            if c in("hold","release"): return "verb",ln,c,[],None
            if c in("print","send"): return "verb",ln,c,[s.text()],None
            if c=="fail": return "verb",ln,c,[] if s.end() else [s.text()],None
            if c=="push": s.push=True; s.lib.__dict__["push"]=True; return "verb",ln,c,[("lit",ln,"text",PUSH)],None
            if c=="serve": return "verb",ln,c,[s.atom("image")],None
            return "verb",ln,c,[s.atom("number")],None
        if re.fullmatch(ID,c) and((s.find(c) or "")[:1]=="=" or c in s.lib.src and not s.find(c)): return s.call(c,ln)
        if c in GRAMMAR or not re.fullmatch(ID,c): s.err(f"expected an action, got {c}",ln)
        if s.find(c) or c in s.lib.v: s.err(f"{c} is a value, not an action; to change it, write {c} = ...",ln)
        s.missing(c,ln)
    def call(s,n,ln):
        i=(s.find(n) or "")[1:]
        if not i: i=n; s.used.add(n); f=s.lib.func(n)
        else: f=s.fns[i]
        xs=[]
        for k,p,d,cap in f[2]:
            if s.end() or s.look() in OPW|{"{"}: break
            xs.append(s.text() if k=="text" else s.cond() if k=="truth" else s.atom(k))
        return "call",ln,i,xs
    # values
    def cond(s):
        x=s.both()
        while s.at("or"): ln=s.ln; s.eat("or"); s.skip(True); x=("bin",ln,"or",x,s.both())
        return x
    def both(s):
        x=s.test()
        while s.at("and"): ln=s.ln; s.eat("and"); s.skip(True); x=("bin",ln,"and",x,s.test())
        return x
    def test(s):
        ln=s.ln
        if s.eat("not"): return "not",ln,s.test()
        w=s.look() or ""; sig=None
        if w in STATES or w in LINES: s.take(""); sig=("var",ln,w)
        elif re.fullmatch(ID+r"\.uart",w): s.take(""); sig=s.value(w,ln)
        if sig:
            if s.eat("since"): sig=("since",ln,sig,s.atom("moment"))
            o=s.eat("is","has","matches","idle") or s.err(f"after {w}, expected is, has, matches or idle; got {s.got()}")
            if o=="idle": return "bin",ln,o,sig,s.sum()
            if o=="matches": return "bin",ln,o,sig,s.pattern()
            if o=="is": no=s.eat("not"); e=("bin",ln,"is",sig,("var",ln,s.take("a state"))); return ("not",ln,e) if no else e
            return "bin",ln,"has",sig,("var",ln,s.take("a state")) if w in STATES else s.text(TAIL+("{",))
        x=s.sum(); t=s.kind(x)=="text"
        if o:=s.eat("<",">","<=",">="): return "bin",ln,o,x,s.sum()
        if s.eat("is"): o="!=" if s.eat("not") else "=="; return "bin",ln,o,x,s.text(TAIL+("{",)) if t else s.sum()
        if s.eat("has"): return "bin",ln,"has",x,s.text(TAIL+("{",))
        if s.eat("matches"): return "bin",ln,"matches",x,s.pattern()
        return x
    def sum(s):
        x=s.prod()
        while s.at("+","-"): ln=s.ln; o=s.eat("+","-"); s.skip(True); x=("bin",ln,o,x,s.prod())
        return x
    def prod(s):
        x=s.atom()
        while s.at("*","/","%"): ln=s.ln; o=s.eat("*","/","%"); s.skip(True); x=("bin",ln,o,x,s.atom())
        return x
    def atom(s,want=None):
        ln=s.ln
        if s.at("("):
            s.par+=1; s.eat("("); x=s.right(want); s.need(")"); s.par-=1; return x
        w=s.take(a(want) if want else "a value")
        if w[0]=='"': return "lit",ln,"text",w[1:-1].replace('\\"','"')
        if d:=DUR.match(w): return "lit",ln,"duration",float(d[1])*{"ms":.001,"s":1,"m":60,"h":3600}[d[2]]
        if m:=re.fullmatch(r"(\d+)\.image",w): return "part",ln,("bootno",ln,int(m[1])),("text","image")
        if want=="moment" and NUM.match(w): return "bootno",ln,int(w)
        if NUM.match(w): return "lit",ln,"number",int(w,0)
        if w in("true","false"): return "lit",ln,"truth",w=="true"
        if w in CONST: return "var",ln,w
        return s.value(w,ln)
    # a name with a type and no value may be read only where it surely has one
    def flow(s,b,have):
        def uses(x):
            nonlocal have
            if isinstance(x,(tuple,list)):
                if len(x)==4 and x[0]=="call" and x[2] in s.fns:
                    uses(x[3]); b=s.fns[x[2]][3]; z=s.flow(b,have)
                    if z is not None and "'return'" not in repr(b): have=z
                    return
                if len(x)==3 and x[0]=="var" and x[2] in s.unset and have is not None and x[2] not in have: s.err(f"{x[2][1:].split('__')[0]} may not have a value yet",x[1])
                for y in x: uses(y)
        both=lambda p,q:q if p is None else p if q is None else p&q
        for x in b:
            t=x[0]
            if t=="fun": continue
            if t in("let","set"):
                uses(x[3])
                if have is not None and not(t=="let" and x[2] in s.unset): have=have|{x[2]}
            elif t=="if": uses(x[2]); have=both(s.flow(x[3],have),s.flow(x[4],have))
            elif t=="guard":
                uses(x[2:5]); e=s.flow(x[5],have); e=both(e,s.flow(x[7],have)) if x[7] is not None else e
                if x[8] is not None: z=s.flow(x[8],have); e=None if e is None else e|(z or set())
                have=e
            elif t in("repeat","each"): uses(x[2:-1]); s.flow(x[-1],have)
            else:
                uses(x)
                if t in("return","break") or t=="do" and x[2][0]=="verb" and x[2][2]=="fail": have=None
        return have
PUSH="\0push"
def speak(m):
    m=re.sub(r"__\d+","",m); m=re.sub(r" \((%|@|#|~|:|\?)\)","",m); m=re.sub(r"no [%@]([\w.-]+) here or kept on the bench",r"no \1 here",m); m=re.sub(r"(?<![\w:\"])[%@#~:?](?=[A-Za-z_0-9])","",m)
    return plain(re.sub(r"\ba text\b","text",m.replace("a duration","a time")))
def prepare(lib,p,b):
    fn={**lib.fn,**lib.__dict__.get("inner",{})}; store={K2P[k]+n for n,(k,_) in lib.v.items() if k in("image","moment")}|set(lib.__dict__.get("ids",()))
    c=Check({n:f[:4] for n,f in fn.items()},store); return c.fn,c
def compile_(src,lib):
    p=P(src,lib); b=p.lines(False); p.flow(b,set()); fn,c=prepare(lib,p,b); t=c.run(b); return b,fn,t,c
def run(src,lib,w=None,stdin=None):
    """stdin() gives the bytes sent with the command, read only if the script says push"""
    import hashlib
    w=w or World(); lib.fn={}; lib.__dict__["push"]=False
    try:
        b,fn,t,c=compile_(src,lib)
        if lib.__dict__["push"]:
            d=stdin() if stdin else b""
            if not d: raise Bad("push needs an image on standard input")
            h=hashlib.sha1(d).hexdigest()[:7]; w.store["%"+h]=w.pushed="%"+h; w.__dict__.setdefault("data",{})["%"+h]=d
    except Bad as e: return 2,speak(str(e)),None
    for n,(k,x) in lib.v.items(): w.store[K2P[k]+n]=x
    e=Run(w,fn); e.bound=t; sc=[{}]
    try:
        for x in b:                                             # the result of an unused action at the top level is printed
            e.tick(); y=x[2] if x[0]=="do" else None
            if y and (y[0]=="call" and c.kinds[y[2]]!="void" or y[0]=="verb" and y[2]=="read"): e.out.append(show(e.ex(y,sc)).lstrip("%"))
            else: e.st(x,sc)
        return 0,"",e
    except Fail as z: return 1,speak(str(z)),e
class Run(Exec):
    def ex(s,x,sc):
        if x[0]=="verb" and x[2]=="push": return s.w.pushed
        if x[0]=="verb" and x[2] in("hold","send","serve","call"): s.w.now+=1e-6
        if x[0]=="bootno":
            if not 0<x[2]<=len(s.w.boots): raise Fail(f"boot {x[2]} is not in the record")
            return s.w.boots[x[2]-1][0]
        if x[0]=="part" and x[3]==("text","image"):
            v=s.ex(x[2],sc); v=v["at"] if isinstance(v,dict) else v; z=[i for t,i in s.w.boots if t<=v+1e-9]
            if not z or z[-1] is None: raise Fail("nothing was served for that boot")
            return z[-1]
        if x[0]=="verb" and x[2]=="serve": v=s.ex(x[3][0],sc); s.w.act=s.w.now; s.w.serving=v; s.w.kernel=KERNEL(s.w,v); return s.w.now
        return super().ex(x,sc)
def KERNEL(w,v):
    d=getattr(w,"data",{}).get(v); return v if d is None else next((k for k in("panic","hung") if k.encode() in d),"good")
def save(lib,line,read,w):
    """What follows bench save is what follows let. With only a name, the inside comes from the editor or standard input."""
    p=P(line,lib); n,k=p.new(); new=lib.copy(); old=broken(lib,n)
    if p.look() is None or p.at("takes","{"):
        k and p.err("what a function returns is worked out, not written"); new.v.pop(n,None)
        if p.look() is None: new.src[n]=read()
        else:
            p.p=p.p; at=p.p; p.function(1); whole=line[at:p.p].strip(); p.seps(); p.look() is None or p.err(f"did not expect {p.look()}")
            q=P(whole,lib); q.params(); head=whole[:q.p].strip(); body=whole[q.p:].strip()[1:-1].strip("\n").rstrip(); new.src[n]=(head+"\n" if head else "")+dedent(body).strip()+"\n"
        b=longest(new,n)
    else:
        p.need("="); c,m,e=run("let it"+(":"+K2L[k] if k else "")+" = "+line[p.p:]+"\nprint .",lib,w,read)
        if c: raise Bad(m) if c==2 else Fail(m)
        v,x=next((v,x) for v,x in e.top.items() if v[1:].startswith("it__")); new.src.pop(n,None); new.v[n]=(M.SIG[v[0]],x); b=None
    return new,b,[x for x in broken(new,n) if x[0] not in [o[0] for o in old]]
def longest(lib,n):
    try: lib.func(n); fn,c=prepare(lib,None,None); return c.func(n,1)[0::2]
    except Bad as e: raise Bad(speak(str(e)).replace(f" (in {n})",""))
def broken(lib,n):
    """Saved functions that do not work, other than n itself."""
    out=[]
    for f in lib.src:
        l=lib.copy()
        try: f==n or longest(l,f)
        except Bad as e: out.append((f,str(e)))
    return out
_ex=Run.__init__
def _init(s,w,fn): _ex(s,w,fn); s.top={}
Run.__init__=_init
_st=Exec.st
def st(s,x,sc):
    _st(s,x,sc)
    if len(sc)==1: s.top=sc[0]
Run.st=st
