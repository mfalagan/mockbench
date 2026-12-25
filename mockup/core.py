"""Prototype 9: scripts. Actions are calls, conditions are words. The prefix is the type. One limit word: within. Whatever is open-ended needs one, its own or one around it."""
import re,math,heapq,itertools
INF=math.inf
class Bad(Exception): pass
class Fail(Exception): pass
class Cut(Exception):                      # an enclosing limit or guard fired; only its owner may handle it
    def __init__(s,owner,why): s.owner,s.why=owner,why
KW=set("function let keep if else within unless attempt repeat each in until as finally return break wait press send serve push call read print check fail is has matches idle since and or not true false".split())
SIG={"%":"image","@":"moment","#":"number","~":"duration",":":"text","?":"truth"}; PRE={v:k for k,v in SIG.items()}
def kind(v): return "list:"+SIG[v[0]] if v[0]==v[1:2] else SIG[v[0]]
def bare(v): return v.lstrip("%@#~:?")
def say(k): return "list of "+say(k[5:]) if k.startswith("list:") else f"{k} ({PRE[k]})" if k in PRE else {"lines":"signal"}.get(k,"signal" if k.startswith("state") else k)
def an(k): return ("an " if say(k)[0] in "aeiou" else "a ")+say(k)
STATES={"rail":("low","high"),"link":("down","up"),"core":("absent","running","halted")}; LINES=("uart","loader"); CONST={}; PSCI={"SYSTEM_OFF":0x84000008,"SYSTEM_RESET":0x84000009}
LEX=re.compile(r'(?P<ws>\s+|//[^\n]*|/\*.*?\*/)|(?P<dur>\d+(?:\.\d+)?(?:ms|s|m|h)\b)|(?P<num>0x[0-9a-fA-F]+|\d+)|(?P<text>"(?:[^"\\\n]|\\.)*")|(?P<var>(?P<p>[%@#~:?])(?P=p)?[A-Za-z_][\w-]*|%[0-9a-f]{7}\b|@\d+(?:\.\d+)?)|(?P<name>[A-Za-z_]\w*)|(?P<op>==|!=|<=|>=|[-+*/%<>=(){}\[\],.;])',re.S)
def lex(s):
    out,i,ln=[],0,1
    while i<len(s):
        if s[i]=="/" and out and out[-1][:2]==("kw","matches"):
            m=re.compile(r"/((?:[^/\\\n]|\\.)+)/").match(s,i)
            if not m: raise Bad(f"line {ln}: unclosed pattern")
            try: out.append(("pattern",re.compile(m[1].replace("(?<","(?P<")),ln))
            except re.error as e: raise Bad(f"line {ln}: bad pattern: {e}")
            i=m.end(); continue
        m=LEX.match(s,i)
        if not m: raise Bad(f"line {ln}: "+("unclosed text" if s[i]=='"' else f"cannot read {s[i]!r}"))
        k=next(q for q in("ws","dur","num","text","var","name","op") if m[q] is not None); v=m[0]; i=m.end()
        if k=="dur": u=re.search("[a-z]+",v)[0]; out.append(("duration",float(v[:-len(u)])*{"ms":.001,"s":1,"m":60,"h":3600}[u],ln))
        elif k=="num": out.append(("number",int(v,0),ln))
        elif k=="text": out.append(("text",re.sub(r"\\(.)",r"\1",v[1:-1]),ln))
        elif k=="name": out.append(("kw" if v in KW else "name",v,ln))
        elif k in("op","var"): out.append((k,v,ln))
        ln+=v.count("\n")
    return out+[("eof","the end",ln)]
OPS=[("or",),("and",),("==","!=","<",">","<=",">=","is","has","matches","idle"),("+","-"),("*","/","%")]
class Parse:
    def __init__(s,src): s.t=lex(src); s.i=0; s.fn={}
    @property
    def k(s): return s.t[s.i]
    def err(s,m,ln=None): raise Bad(f"line {ln or s.k[2]}: {m}")
    def at(s,*v): return s.k[0] in("kw","op") and s.k[1] in v
    def eat(s,*v):
        if s.at(*v): s.i+=1; return s.t[s.i-1][1]
    def need(s,v):
        if not s.eat(v): s.err(f"missing {v!r}",s.t[s.i-1][2] if v==";" else None)
    def name(s):
        if s.k[0]!="name": s.err(f"expected a name, got {s.k[1]!r}")
        s.i+=1; return s.t[s.i-1][1]
    def var(s):
        if s.k[0]!="var" or s.k[1][1].isdigit(): s.err(f"expected a variable such as %image, @moment, #number, ~duration, :text or ?truth; got {s.k[1]!r}")
        s.i+=1; return s.t[s.i-1][1]
    def program(s):
        b=[]
        while s.k[0]!="eof":
            if s.eat("function"):
                ln=s.k[2]; n=s.name(); s.need("("); ps=[]
                while not s.at(")"):
                    p=s.var(); d=s.expr() if s.eat("=") else None; cap=s.expr() if s.eat("within") else None; ps.append((kind(p),p,d,cap))
                    if not s.eat(","): break
                s.need(")"); n in s.fn and s.err(f"{n} already exists"); s.fn[n]=(ln,None,ps,s.block())
            else: b.append(s.stmt())
        return b
    def block(s):
        s.need("{"); b=[]
        while not s.at("}"):
            if s.k[0]=="eof": s.err("missing '}'")
            b.append(s.stmt())
        s.i+=1; return b
    def tail(s):
        w=u=None
        while s.at("within","unless"):
            if s.eat("within"): w=s.expr(3)
            else: s.i+=1; u=s.expr()
        return w,u
    def stmt(s):
        ln=s.k[2]
        if s.at("attempt","within","unless"):
            n=None
            if s.eat("attempt"): n=1 if s.at("{","within","unless") else s.expr()
            w,u=s.tail(); b=s.block(); o=f=y=None
            if s.eat("else"): y=s.var() if s.eat("as") else None; o=s.block()
            if s.eat("finally"): f=s.block()
            return "guard",ln,n,w,u,b,y,o,f
        if s.eat("if"):
            c=s.expr(); b=s.block(); o=[]
            if s.eat("else"): o=[s.stmt()] if s.at("if") else s.block()
            return "if",ln,c,b,o
        if s.eat("repeat"):
            n=c=v=None
            if s.eat("until"): c=s.expr()
            elif not s.at("{","within"): n=s.expr()
            if s.eat("as"): v=s.var()
            w,u=s.tail(); return "repeat",ln,n,c,v,w,u,s.block()
        if s.eat("each"): v=s.var(); s.need("in"); x=s.expr(3); w,u=s.tail(); return "each",ln,v,x,w,u,s.block()
        if s.at("let","keep"):
            w=s.eat("let","keep"); n=s.var()
            if not s.eat("="): s.err(f"{n} needs a first value")
            x=w,ln,n,s.expr()
        elif s.eat("return"): x="return",ln,None if s.at(";") else s.expr()
        elif s.eat("break"): x="break",ln
        elif s.k[0]=="var" and s.t[s.i+1][:2]==("op","="): n=s.var(); s.i+=1; x="set",ln,n,s.expr()
        else:
            e=s.expr()
            if e[0] not in("verb","wait","call"): s.err("this value is not used",ln)
            x="do",ln,e
        s.need(";"); return x
    def expr(s,l=0):
        if l==5: return s.unary()
        a=s.expr(l+1)
        while s.at(*OPS[l]): ln=s.k[2]; o=s.t[s.i][1]; s.i+=1; a=("bin",ln,o,a,s.expr(l+1))
        return a
    def unary(s):
        ln=s.k[2]
        if s.eat("not"): return "not",ln,s.expr(2)
        if s.eat("wait"): c=s.expr(); w,u=s.tail(); return "wait",ln,c,w,u
        if s.eat("check"): return "verb",ln,"check",[s.expr()],None
        if s.at("press","send","serve","push","call","read","print","fail"):
            v=s.t[s.i][1]; s.i+=1; a=[]
            if not s.eat("("): s.err(f"{v} is an action; write {v}(...)",ln)
            while not s.at(")"):
                a.append(s.expr())
                if not s.eat(","): break
            s.need(")"); h=None
            if v=="press" and s.eat("until"): c=s.expr(); h=(c,*s.tail()); a and s.err("press takes a time or until, not both",ln)
            return "verb",ln,v,a,h
        a=s.prim()
        while True:
            if s.eat("."): 
                f=s.t[s.i]; s.i+=1; a=("part",ln,a,("text",f[1]))
            elif s.eat("["): i=s.expr(); s.need("]"); a=("part",ln,a,i)
            elif s.eat("since"): a=("since",ln,a,s.unary())
            else: return a
    def prim(s):
        k,v,ln=s.k; s.i+=1
        if k in("number","duration","pattern"): return "lit",ln,k,v
        if k=="text":
            ps=re.split(r"\{([^{}]+)\}",v)
            if len(ps)==1: return "lit",ln,"text",v
            def sub(p): q=Parse(p); q.t=[(a,b,ln) for a,b,_ in q.t]; return q.expr()
            return "join",ln,[("lit",ln,"text",p) if i%2==0 else sub(p) for i,p in enumerate(ps)]
        if k=="var": return "var",ln,v
        if k=="kw" and v in("true","false"): return "lit",ln,"truth",v=="true"
        if k=="name":
            if s.eat("("):
                a=[]
                while not s.at(")"):
                    a.append(s.expr())
                    if not s.eat(","): break
                s.need(")"); return "call",ln,v,a
            return "var",ln,v
        if (k,v)==("op","("): e=s.expr(); s.need(")"); return e
        if (k,v)==("op","["):
            a=[]
            while not s.at("]"):
                a.append(s.expr())
                if not s.eat(","): break
            s.need("]"); return "list",ln,a
        s.i-=1; s.err(f"expected a value, got {v!r}")
OPEN=lambda ln:f"line {ln}: this limit is not known in advance: put 'within' around it"
class Check:
    """Every expression has a kind and, for numbers, durations and lists, a known maximum (or none).
    Every statement has t (longest time) and g (longest cleanup still owed if cut off part-way)."""
    ACT={"hold":([],"moment"),"release":([],"moment"),"send":(["text"],"moment"),"serve":(["image"],"moment"),"push":(["text"],"image"),"call":(["number"],"number"),"read":(["number"],"number"),"fail":(["text"],"void")}
    def __init__(s,fn,store=()): s.fn=fn; s.store=store; s.stack=[]; s.memo={}; s.kinds={}
    def err(s,ln,m): raise Bad(f"line {ln}: {m}")
    def run(s,b):
        for n in s.fn:
            if "__" not in n: s.func(n,s.fn[n][0])
        t,g,why=s.block(b,[{}],None,0); 
        if t==INF: raise Bad(why)
        return t
    def func(s,n,ln,given=None,outer=None):
        """Checked once on its own, at its declared limits, and again for each distinct set of known arguments."""
        if n in s.stack: s.err(ln,f"{n} calls itself; use repeat")
        key=(n,None if given is None else tuple(given))
        if key not in s.memo or outer is not None:          # a function inside another sees the names around it
            l,ret,ps,b=s.fn[n]; s.stack.append(n); sc={}
            for k,p,d,cap in ps:
                m=None
                if cap: ck,cm=s.ex(cap,[{}],[])[:2]; ck==k and cm is not None or s.err(l,f"{p}: its limit must be {an(k)} written out"); m=cm
                if d: 
                    dk,dm=s.ex(d,[{}],[])[:2]; dk==k or s.err(l,f"{p} is a {k}, but its default is a {dk}")
                    if m is not None and dm is not None and dm>m: s.err(l,f"{p}: the default is over its limit")
                i=len(sc); a=None if given is None else given[i] if i<len(given) else dm if d else None
                sc[p]=(k,m if a is None else a)
            rk=[None]; r=s.block(b,(outer or [])+[sc],rk,0); s.stack.pop(); ret=rk[0] or "void"; s.kinds[n]=ret
            if r[0]==INF and "__" not in n and " (in " not in r[2]: r=(r[0],r[1],r[2]+f" (in {n})")      # open-ended here; whoever uses it must give the limit
            if ret!="void" and not s.ends(b): s.err(l,f"{n} can finish without returning {an(ret)}")
            s.memo[key]=r
        return s.memo[key]
    def ends(s,b):
        for x in b:
            if x[0]=="return" or x[0]=="do" and x[2][:1]==("verb",) and x[2][2]=="fail": return True
            if x[0]=="if" and s.ends(x[3]) and s.ends(x[4]): return True
            if x[0]=="guard" and s.ends(x[5]) and(x[7] is None or s.ends(x[7])): return True
    def block(s,b,sc,ret,loop,new=None):
        sc=sc+[dict(new or {})]; T=G=0; why=None
        for x in b: t,g,w=s.st(x,sc,ret,loop); T+=t; G=max(G,g); why=why or w
        return T,G,why
    def find(s,n,sc): return next((c for c in reversed(sc) if n in c),None)
    def limit(s,ln,w,sc,c):
        k,m=s.ex(w,sc,c)[:2]
        if k not in("duration","number"): s.err(ln,f"within needs a time or a count, got {an(k)}")
        return k,INF if m is None else m              # not known here: whoever uses this must give the limit
    def st(s,x,sc,ret,loop):
        t,ln=x[:2]; c=[]
        def out(T=0,G=0,why=None):
            T+=sum(q[0] for q in c); return T,max([G]+[q[1] for q in c]),why or next((q[2] for q in c if q[2]),None)
        if t in("let","keep"):
            v=x[2]; o=next((w for q in sc for w in q if bare(w)==bare(v)),None)
            if o: s.err(ln,f"{o} already exists")
            if t=="keep" and kind(v) not in("image","moment"): s.err(ln,"only images (%) and moments (@) can be kept")
            k,m=s.ex(x[3],sc,c); s.same(ln,v,k); sc[-1][v]=(k,m); return out()
        if t=="set":
            d=s.find(x[2],sc) or s.err(ln,f"{x[2]} does not exist; declare it with let"); k,_=s.ex(x[3],sc,c); s.same(ln,x[2],k); d[x[2]]=(k,None); return out()
        if t=="do": s.ex(x[2],sc,c); return out()
        if t=="fun": s.func(x[2],ln,None,[dict(q) for q in sc]); return out()
        if t=="return":
            k=s.ex(x[2],sc,c)[0] if x[2] else "void"
            if ret is None: s.err(ln,"return outside a function")
            if ret[0] not in(None,k): s.err(ln,f"this function returns {an(ret[0])} elsewhere, not {an(k)}")
            ret[0]=k
            return out()
        if t=="break": loop or s.err(ln,"break outside a loop"); return out()
        if t=="if": s.want(ln,x[2],"truth",sc,c); a,b=s.block(x[3],sc,ret,loop),s.block(x[4],sc,ret,loop); return out(max(a[0],b[0]),max(a[1],b[1]),a[2] or b[2])
        if t=="guard":
            _,_,n,w,u,b,y,o,f=x; N=1
            if n not in(None,1): k,N=s.limit(ln,n,sc,c); k=="number" or s.err(ln,"attempt needs a count"); N=N if N<INF else None
            if u: s.want(ln,u,"truth",sc,c)
            tb,gb,why=s.block(b,sc,ret,0)
            if w:
                k,L=s.limit(ln,w,sc,c); k=="duration" or s.err(ln,"a block's limit is a time"); tb=min(L,tb)+gb; why=None if tb<INF else OPEN(ln) if L==INF else why
            if N is None: tb=INF; why=why or OPEN(ln); N=1
            tb=N*tb if N else 0; to=go=tf=gf=0; wo=wf=None
            if o: to,go,wo=s.block(o,sc,ret,loop,{y:("text",None)} if y and (kind(y)=="text" or s.err(ln,f"a reason is text; name it :{bare(y)}")) else None)
            if f:
                tf,gf,wf=s.block(f,sc,None,0)
                if tf==INF: wf+=" (cleanup needs its own limits)"
            return out(tb+to+tf,max(gb,go)+tf+gf,wf or why or wo)
        if t in("repeat","each"):
            if t=="repeat": _,_,n,cd,v,w,u,b=x; xs=None
            else: _,_,v,xs,w,u,b=x; n=cd=None
            m=None; new={}
            if n: k,m=s.ex(n,sc,c); k=="number" or s.err(ln,f"repeat needs a count, got {an(k)}")
            if xs:
                k,m=s.ex(xs,sc,c); k.startswith("list:") or s.err(ln,f"each needs a list, got {an(k)}"); s.same(ln,v,k[5:])
            if cd: s.want(ln,cd,"truth",sc,c)
            if u: s.want(ln,u,"truth",sc,c)
            if v: xs or s.same(ln,v,"number"); ms=[s.ex(y,sc,[])[1] for y in xs[2]] if xs and xs[0]=="list" and kind(v) in("number","duration") else [None]; new[v]=(kind(v),m if not xs else None if None in ms else max(ms))
            saved=[dict(q) for q in sc]; tb,gb,why=s.block(b,sc,ret,1,new); 
            for q,z in zip(sc,saved):                       # changed inside the loop: check again without its old maximum
                if any(q[i]!=z.get(i) for i in q if i in z): tb,gb,why=s.block(b,sc,ret,1,new); break
            K=L=None
            if w: K,L=s.limit(ln,w,sc,c)
            rounds=L if K=="number" else m
            T=INF if rounds is None or tb==INF else rounds*(tb+.001)
            if K=="duration": T=min(L,T)+gb; why=None
            return out(T,gb,(why or f"line {ln}: this {t} needs a limit: put 'within' around it") if T==INF else None)
    def same(s,ln,v,k):
        if kind(v)!=k and not(k=="seen" and kind(v)=="truth"): s.err(ln,"this gives no value" if k=="void" else f"{v} holds {an(kind(v))}, not {an(k)}")
    def want(s,ln,x,k,sc,c):
        g=s.ex(x,sc,c)[0]
        if g!=k and g!="seen" and not(k=="moment" and g=="seen"): s.err(ln,f"expected {an(k)}, got {an(g)}")
    def ex(s,x,sc,c):
        t,ln=x[:2]
        if t=="bootno": return "moment",None
        if t=="lit": return x[2],x[3] if x[2] in("number","duration") else None
        if t=="var":
            d=s.find(x[2],sc)
            if d: return d[x[2]]
            if x[2][0] in SIG:
                if x[2] in s.store: return kind(x[2]),None
                o=next((w for q in sc for w in q if bare(w)==bare(x[2])),None)
                s.err(ln,f"no {x[2]} here"+(f"; did you mean {o}?" if o else " or kept on the bench" if x[2][0] in"%@" else ""))
            if x[2] in STATES: return "state:"+x[2],None
            if x[2] in LINES: return "lines",None
            if x[2] in CONST: return "number",CONST[x[2]]
            if x[2] in s.fn: s.err(ln,f"to run {x[2]}, write {x[2]}()")
            s.err(ln,f"unknown name {x[2]!r}")
        if t=="join": [s.ex(y,sc,c) for y in x[2]]; return "text",None
        if t=="list":
            k={s.ex(y,sc,c)[0] for y in x[2]}; len(k)==1 and next(iter(k)) in PRE or s.err(ln,"a list holds one type of value, and at least one"); return "list:"+k.pop(),len(x[2])
        if t=="not": s.want(ln,x[2],"truth",sc,c); return "truth",None
        if t=="part":
            k=s.ex(x[2],sc,c)[0]
            if k.startswith("list:"): s.want(ln,x[3],"number",sc,c); return k[5:],None
            k=="moment" or s.err(ln,f"{an(k)} has no parts"); return {"uart":"lines","image":"image"}.get(x[3][1],"text"),None
        if t=="since":
            k=s.ex(x[2],sc,c)[0]; k=="lines" or k.startswith("state") or s.err(ln,"since follows a signal"); p=s.ex(x[3],sc,c)[0]; p in("moment","duration") or s.err(ln,f"since needs a moment (@), got {an(p)}"); return k,None
        if t=="call":
            if x[2] not in s.fn: s.err(ln,f"unknown function {x[2]!r}")
            _,_,ps,_=s.fn[x[2]]
            if len(x[3])>len(ps): s.err(ln,f"{x[2]} takes {len(ps)} value(s)")
            loc=sc if "__" in x[2] else None; loc is None and s.func(x[2],ln); top=[]
            for i,(k,p,d,cap) in enumerate(ps):
                if i>=len(x[3]): d or s.err(ln,f"{x[2]} needs {p}"); continue
                g,m=s.ex(x[3][i],sc,c); top.append(m)
                if g!=k and not(g=="seen" and k=="truth"): s.err(ln,f"{x[2]}: {p} holds {an(k)}, not {an(g)}")
                if cap and m is not None and m>s.ex(cap,[{}],[])[1]: s.err(ln,f"{x[2]}: {p} is over its limit")
            c.append(s.func(x[2],ln,top,loc)); return s.kinds[x[2]],None
        if t=="wait":
            k,m=s.ex(x[2],sc,c)
            if k=="duration":
                if x[3] or x[4]: s.err(ln,"a plain pause takes no limit")
                c.append((m,0,None) if m is not None else (INF,0,f"line {ln}: the length of this pause is not known in advance: put 'within' around it")); return "moment",None
            s.want(ln,x[2],"truth",sc,c); s.lasting(ln,"wait",x[3],x[4],sc,c); return "moment",None
        if t=="verb":
            v,a,h=x[2:5]
            if v=="print": [s.ex(y,sc,c) for y in a]; return "void",None
            ks,r=s.ACT[v]
            if len(a)>len(ks): s.err(ln,f"{v}: too many values")
            if not a and v not in("hold","release","serve","fail"): s.err(ln,f"{v} needs a {ks[0]}")
            for y,k in zip(a,ks): s.want(ln,y,k,sc,c)
            if v in("call","read"): c.append((1,0,None))
            return r,None
        o=x[2]; A,ma=s.ex(x[3],sc,c)
        if o in("is","has") and A.startswith("state:"):
            w=x[4]; g=A[6:]
            if w[0]!="var" or w[2] not in STATES[g]: s.err(ln,f"{g} can be {' or '.join(STATES[g])}")
            return "truth",None
        B,mb=s.ex(x[4],sc,c)
        if o in("and","or"): s.want(ln,x[3],"truth",sc,c); s.want(ln,x[4],"truth",sc,c); return "truth",None
        if o in("has","matches"):
            A in("lines","text") or s.err(ln,f"{o} needs a signal or text, got {an(A)}"); w={"has":"text","matches":"pattern"}[o]
            B==w or s.err(ln,f"{o} needs {'text' if w=='text' else 'a /pattern/'}, got {an(B)}"); return "seen",None
        if o=="idle": (A=="lines" or A.startswith("state")) and B=="duration" or s.err(ln,"write: <signal> idle <time>"); return "truth",None
        if o=="is": s.err(ln,f"'is' works on {', '.join(STATES)}; use has")
        if o in("==","!="): A==B or s.err(ln,f"cannot compare {an(A)} with {an(B)}"); return "truth",None
        if o in OPS[2]: A==B and A in("number","duration","moment") or s.err(ln,f"cannot compare {an(A)} with {an(B)}"); return "truth",None
        P=lambda k:k=="moment"; D="duration"; N="number"
        k=D if o=="-" and P(A) and P(B) else A if A==B and A in(D,N) and o in"+-" else N if A==B==N or(A==B==D and o=="/") else D if(A,B)in((D,N),)and o in"*/" or(A,B)==(N,D)and o=="*" else None
        if not k: s.err(ln,f"cannot do {say(A)} {o} {say(B)}")
        m=None
        if None not in(ma,mb) and o in"+*": m=ma+mb if o=="+" else ma*mb
        return k,m
    def lasting(s,ln,what,w,u,sc,c):
        if u: s.want(ln,u,"truth",sc,c)
        if w: k,m=s.limit(ln,w,sc,c); k=="duration" or s.err(ln,f"{what} needs a time after within"); c.append((m,0,None if m<INF else OPEN(ln)))
        else: c.append((INF,0,f"line {ln}: this {what} needs a limit: add 'within', here or around it"))
class World:
    """Simulated Pi 5 in simulated time."""
    def __init__(s,kernel="good",swd=True): s.now=0.; s.act=0.; s.boots=[]; s.serving=None; s.q=[]; s.n=itertools.count(); s.log=[(0,"rail","low"),(0,"core","absent"),(0,"link","down")]; s.kernel=kernel; s.swd=swd; s.up=False; s.gen=0; s.down=None; s.presses=0; s.mem={0x1000:42}; s.store={}
    def at(s,dt,f): heapq.heappush(s.q,(s.now+dt,next(s.n),f))
    def add(s,g,x): s.log.append((s.now,g,x))
    def last(s,g): return next((e for e in reversed(s.log) if e[1]==g),None)
    def step(s,to):
        if s.q and s.q[0][0]<=to: t,_,f=heapq.heappop(s.q); s.now=max(s.now,t); f()
        else: s.now=to
    def power(s,up):
        s.gen+=1; s.up=up; s.add("rail","high" if up else "low"); s.add("core","absent")
        if up: s.boot()
    def boot(s):
        g=s.gen; s.boots.append((s.now,s.serving))
        for d,k,x in [(.5,"loader","start"),(1,"loader","kernel_2712.img"),(1.2,"core","running"),*{"good":[(1.5,"uart","mockernel up"),(2.5,"uart","tests passed")],"panic":[(1.5,"uart","mockernel up"),(1.8,"uart","PANIC at 0x80000")]}.get(s.kernel,[])]:
            s.at(d,lambda k=k,x=x:s.gen==g and s.add(k,x))
    def button(s,d):
        if d:
            s.presses+=1; z=s.down=object(); f=s.up
            if not s.up: s.power(True)
            else: s.at(5,lambda:s.down is z and s.up and s.power(False))
        else: s.down=None
    def call(s,n):
        if not(s.swd and s.up and s.last("core")[2]=="running"): return False
        if n==PSCI["SYSTEM_OFF"]: s.power(False)
        elif n==PSCI["SYSTEM_RESET"]: s.gen+=1; s.add("core","absent"); s.boot()
        return True
class Ret(Exception): pass
class Brk(Exception): pass
class Exec:
    def __init__(s,w,fn): s.w,s.fn,s.out,s.guards,s.img=w,fn,[],[],None
    def tick(s,c=None):
        """Fire the outermost limit or guard that is due."""
        for g in s.guards:
            if g[1] is not None and s.w.now>=g[1]-1e-9: raise Cut(g,"time ran out")
            if g[2] and s.ex(g[2],g[3]): raise Cut(g,"'unless' came true")
    def pause(s,until,done=lambda:False):
        while True:
            r=done()
            if r: return r
            s.tick()
            if s.w.now>=until-1e-9: return None
            s.w.step(min([until,s.w.now+.05]+[g[1] for g in s.guards if g[1] is not None and g[1]>s.w.now]))
    def block(s,b,sc,new=None):
        sc=sc+[dict(new or {})]
        for x in b: s.tick(); s.st(x,sc)
    def guarded(s,w,u,sc,f):
        """Run f under a limit and a guard; turn only our own cut-off into an ordinary failure."""
        g=[None,s.w.now+w if w is not None else None,u,sc]; s.guards.append(g); n=len(s.guards)
        try: return f()
        except Cut as z:
            if z.owner is not g: raise
            raise Fail(z.why)
        finally: del s.guards[n-1:]
    def st(s,x,sc):
        t,ln=x[:2]
        if t in("let","keep"):
            sc[-1][x[2]]=v=s.ex(x[3],sc)
            if t=="keep": s.w.store[x[2]]=v
        elif t=="set": next(c for c in reversed(sc) if x[2] in c)[x[2]]=s.ex(x[3],sc)
        elif t=="do": s.ex(x[2],sc)
        elif t=="if": s.block(x[3] if s.ex(x[2],sc) else x[4],sc)
        elif t=="return": z=Ret(); z.v=s.ex(x[2],sc) if x[2] else None; raise z
        elif t=="break": raise Brk()
        elif t=="fun": pass
        elif t=="guard":
            _,_,n,w,u,b,y,o,f=x; n=1 if n in(None,1) else s.ex(n,sc); lim=s.ex(w,sc) if w else None
            try:
                for i in range(n):
                    try: s.guarded(lim,u,sc,lambda:s.block(b,sc)); break
                    except Fail as z:
                        if i<n-1: continue
                        if o is None: raise
                        why=str(z)
                    s.block(o,sc,{y:why} if y else None)
            finally:
                if f:
                    held,s.guards=s.guards,[]            # cleanup is never cut short from outside
                    try: s.block(f,sc)
                    finally: s.guards=held
        else:
            if t=="repeat": _,_,n,cd,v,w,u,b=x; xs=range(1,s.ex(n,sc)+1) if n else itertools.count(1)
            else: _,_,v,xs,w,u,b=x; xs=s.ex(xs,sc); cd=None; n=1
            L=s.ex(w,sc) if w else None; cap=L if isinstance(L,int) else INF
            if n and len(xs)>cap: raise Fail(f"line {ln}: {len(xs)} rounds is over the limit of {cap}")
            def go():
                r=0
                for v_ in xs:
                    if cd and s.ex(cd,sc): return
                    if r>=cap: raise Fail(f"line {ln}: not done after {cap} rounds")
                    r+=1; s.pause(s.w.now+.001)
                    try: s.block(b,sc,{v:v_} if v else None)
                    except Brk: return
            s.guarded(L if isinstance(L,float) else None,u,sc,go)
    def lasting(s,ln,cond,w,u,sc):
        end=s.w.now+(s.ex(w,sc) if w else INF)
        def go():
            r=s.pause(end,lambda:s.ex(cond,sc))
            if not r: raise Fail(f"line {ln}: not seen in time")
            return r if isinstance(r,dict) else s.w.now
        return s.guarded(None,u,sc,go) if u else go()
    def ex(s,x,sc):
        t,ln=x[:2]; w=s.w
        if t=="lit": return x[3]
        if t=="var":
            c=next((c for c in reversed(sc) if x[2] in c),None)
            if c is None and x[2] in s.w.store: return s.w.store[x[2]]
            return c[x[2]] if c else CONST[x[2]] if x[2] in CONST else (x[2],None)
        if t=="join": return "".join(show(s.ex(y,sc)) for y in x[2])
        if t=="list": return [s.ex(y,sc) for y in x[2]]
        if t=="not": return not s.ex(x[2],sc)
        if t=="since": g=s.ex(x[2],sc)[0]; p=s.ex(x[3],sc); return g,p["at"] if isinstance(p,dict) else w.now-p if s.isdur(x[3],sc) else p
        if t=="part":
            a=s.ex(x[2],sc); f=x[3][1] if x[3][0]=="text" else s.ex(x[3],sc)
            if f=="uart" and not isinstance(a,list): return "uart",0
            try: return a[f-1] if isinstance(a,list) else a[int(f) if str(f).isdigit() else f]
            except(KeyError,IndexError,TypeError): raise Fail(f"line {ln}: no part {f}")
        if t=="call":
            _,_,ps,b=s.fn[x[2]]; l={}
            for i,(k,p,d,cap) in enumerate(ps):
                l[p]=s.ex(x[3][i],sc) if i<len(x[3]) else s.ex(d,[{}])
                if cap and l[p]>s.ex(cap,[{}]): raise Fail(f"line {ln}: {p} is over its limit")
            try: s.block(b,(sc if "__" in x[2] else [])+[l])
            except Ret as r: return r.v
            return None
        if t=="wait":
            if s.ispause(x[2],sc): s.pause(w.now+s.ex(x[2],sc)); return w.now
            return s.lasting(ln,x[2],x[3],x[4],sc)
        if t=="verb":
            v,a,h=x[2:5]; a=[s.ex(y,sc) for y in a]
            if v in("hold","send","serve","call"): w.act=w.now
            p=w.now
            if v=="hold": w.down or w.button(True)
            elif v=="release": w.button(False)
            elif v=="call":
                if not w.call(a[0]): raise Fail(f"line {ln}: SWD does not answer")
                return 0
            elif v=="send":
                if not w.up: raise Fail(f"line {ln}: the board is off")
                w.add("uart",a[0])
            elif v=="push": s.img=a[0]; return a[0]
            elif v=="serve": w.kernel=a[0] if a else s.img
            elif v=="read": return w.mem.get(a[0],0)
            elif v=="print": s.out.append(" ".join(map(show,a)))
            elif v=="fail": raise Fail(a[0] if a else "failed")
            return p
        o=x[2]; a=s.ex(x[3],sc)
        if o=="matches": o="has"
        if o=="and": return a and s.ex(x[4],sc)
        if o=="or": return a or s.ex(x[4],sc)
        if o in("is","has") and isinstance(a,tuple) and a[0] in STATES:
            v=x[4][2]; return w.last(a[0])[2]==v if o=="is" else any(e[1]==a[0] and e[2]==v and e[0]>=(w.act if a[1] is None else a[1]) for e in w.log)
        b=s.ex(x[4],sc)
        if o=="has":
            pat=b if isinstance(b,re.Pattern) else re.compile(re.escape(b)); t0=w.act if not isinstance(a,str) and a[1] is None else None if isinstance(a,str) else a[1]
            for at,tx in ([(0,a)] if isinstance(a,str) else [(e[0],e[2]) for e in w.log if e[1]==a[0] and e[0]>=t0]):
                if q:=pat.search(tx): return {"at":at+1e-6,"line":tx,**dict(enumerate(q.groups(),1)),**q.groupdict()}
            return False
        if o=="idle": q=w.last(a[0]); return w.now-max(a[1] if a[1] is not None else w.act,q[0] if q else 0)>=b
        T=lambda v:v["at"] if isinstance(v,dict) else v
        if o in"/%" and T(b)==0: raise Fail(f"line {ln}: division by zero")
        import operator as O
        r={"==":O.eq,"!=":O.ne,"<":O.lt,">":O.gt,"<=":O.le,">=":O.ge,"+":O.add,"-":O.sub,"*":O.mul,"/":O.truediv,"%":O.mod}[o](T(a),T(b))
        return int(r) if o=="/" and isinstance(a,int) and isinstance(b,int) else r
    kinds=None
    def isdur(s,x,sc): return x[0]=="lit" or x[0]=="var" and x[2][0]=="~"
    def ispause(s,x,sc): return x[0]=="lit" and x[2]=="duration" or x[0]=="var" and x[2][0]=="~" or x[0]=="bin" and x[2] in"+-*/%"
def show(v): return v["line"] if isinstance(v,dict) else str(v).lower() if isinstance(v,bool) else (f"{v*1000:.0f}ms" if v<1 else f"{v:.2f}s") if isinstance(v,float) else str(v)
def load(src,lib="",store=()):
    p=Parse(lib); p.program(); q=Parse(src); b=q.program(); fn={**p.fn,**q.fn}; return b,fn,Check(fn,store).run(b)
def run(src,w=None,lib=""):
    w=w or World()
    try: b,fn,t=load(src,lib,w.store)
    except Bad as e: return 2,str(e),None
    e=Exec(w,fn); e.bound=t
    try: e.block(b,[{}]); return 0,"",e
    except Fail as z: return 1,str(z),e
