import sys,random,time,subprocess
from language import *; from saved_names import LIB
n=bad=0
def t(name,got,want=True):
    global n,bad; n+=1; ok=got==want; bad+=not ok; print("PASS" if ok else "FAIL",name,"" if ok else f"\n   got  {got}\n   want {want}")
def go(s,w=None,l=None,data=b"good"): c,m,e=run(s,l or LIB(),w or World(),lambda:data); return c,(m if c else e.out)
seed=int(sys.argv[1]); r=random.Random(seed)
w=World(); t("on, off",[go(x,w)[0] for x in("on","on","off","off\n")]+[w.up],[0]*4+[False])
w=World("hung",False); t("off falls back to J2",(go("on\noff",w)[0],w.up),(0,False))
t("measure",go("measure stable 3"),(0,["1.00s"]))
w=World("panic"); t("guard over a block",go("on\nwithin 30s unless uart has PANIC {\n wait uart has up\n wait uart has passed\n} else as why {\n print stopped: {why}\n}",w),(0,["stopped: 'unless' came true"]))
w=World("hung"); t("inner attempt cannot swallow outer limit",go("on, let k = 0\nwithin 5s { attempt 100 within 2s { k = k + 1, wait uart has x } else { print wrong } } else { print outer {k} }",w),(0,["outer 3"]))
w=World("hung"); t("cleanup runs when cut from outside",(go("on\nwithin 2s { attempt { wait uart has x } finally { off } }",w)[0],w.up),(1,False))
t("text: quotes only group; braces insert",go('let k = 3\nprint "a, b" within {k}s, print {{k}} 100% it\'s "c"d'),(0,["a, b within 3s","{k} 100% it's cd"]))
t("a saved name never changes text",(lambda l:(l.v.__setitem__("up",("number",5)),go("on, wait uart has up within 5s, print up {up}",l=l))[1])(LIB()),(0,["up 5"]))
t("shadowing by scope",go("let stable = 5\nlet x = 1\nif rail is low { let x = 2s, print {x} }\nprint {x} {stable}"),(0,["2.00s 1".split()[0],"1 5"]))
t("value later, on every path",go("let x:t\nwithin 5s { x = 3s } else { x = 1s }\nprint {x}"),(0,["3.00s"]))
t("functions",go("let twice takes x:n { return x * 2 }\nprint {{}}, let y = (twice 4) + 1\ncheck y is 9\nlet hi { return 7 }\nlet z = hi\nprint {y} {z}"),(0,["{}","9 7"]))
t("a text value runs to the end of the line",go("let say takes n:n what:s { print {n}: {what} }\nsay 2 hello there, say 3 bye"),(0,["2: hello there","3: bye"]))
t("parts of a match",go("on, wait core is running within 5s, send buffer at 0x1000\nlet buf = wait uart matches at (?<addr>0x[0-9a-f]{1,8}) within 1s\ncheck buf.addr is 0x1000\nprint {buf.addr} {buf.1}"),(0,["0x1000 0x1000"]))
t("each, repeat as, break",go("each s:s in idle \"two words\" { print {s} }\neach k in stable candidate { serve k }\nrepeat 3 as i { if i is 2 { break }, print {i} }"),(0,["idle","two words","1"]))
t("lines may continue after an operator, or inside ( )",go("let x = 1 +\n 2\nlet y = (x\n * 2)\nprint {x} {y} // note\n// another"),(0,["3 6"]))
t("else on the next line",go("within 12h { press }\nelse { off }\nfinally { off }"),(0,[]))
t("push twice is the same image",go("let a = push, let b = push, serve a, boot b 30s"),(0,["mockernel up"])); t("push with nothing sent",go("push",data=b""),(2,"push needs an image on standard input"))
NR="needs a limit: put 'within' around it"
NL="needs a limit: add 'within', here or around it"
for s,e in [("wait uart has x","line 1: this wait "+NL),("within 9s { repeat { press } }",None),("repeat { press }","line 1: this repeat "+NR),("let f { f }","line 1: no f here"),("let f = { press }","line 1: expected a value, got {"),("let f:t { press }","line 1: what a function returns is worked out, not written"),("let x:t\nlet set { x = 3s }\nprint {x}","line 3: x may not have a value yet"),("let n = 2\nlet grow { n = 100 }\nrepeat 3 { repeat n { wait 1ms }, grow }","line 3: this repeat "+NR),("let f { let g { serve nope } }","line 1: no nope here"),("let f takes n:n { repeat n { press } }",None),("let f takes n:n { repeat n { press } }\nf 3",None),("let f takes n:n { repeat n { press } }\nlet k = 1, k = 2, f k","line 1: this repeat "+NR),("let f { wait uart has x }\nwithin 5s { f }",None),("let k = 1s, k = 2s, press k","line 3: the length of this pause is not known in advance: put 'within' around it (in press)"),("let x","line 1: x needs a value or a type, such as x:t"),
 ("let x:n = 5s","line 1: x holds a number, not a time"),("let x:t\nif rail is low { x = 1s }\nprint {x}","line 3: x may not have a value yet"),("let x:t\nrepeat 3 { x = 1s }\nprint {x}","line 3: x may not have a value yet"),("let x:t\nif rail is low { x = 1s } else { fail no }\nprint {x}",None),
 ("let x = 1, let x = 2","line 1: x already exists here"),("x = 5","line 1: x does not exist; create it with let x = ..."),("stable = push","line 1: stable is saved on the bench; only bench save changes it"),("let slowest = 1s\nprint {slowst}","line 2: no slowst here; did you mean slowest? For the braces themselves, write {{slowst}}"),
 ("boot stabel","line 1: no stabel here; did you mean stable?"),("boot stable 9m","line 1: boot: limit is over its limit"),("boot stable 5","line 1: boot: limit holds a time, not a number"),("boot 5s","line 1: boot: kernel holds an image, not a time"),("boot stable 5s 6s","line 1: did not expect 6s; end the line or write a comma before it"),
 ("let a = hold, let b = hold, check b-a < 1s","line 1: b-a is one word; write spaces around the -"),("wiat 5s","line 1: no wiat here; did you mean wait?"),("let f takes d:t { wait uart has x within d }\nf 3s",None),("let f takes d:t { within d { wait uart has x } }\nlet d = 1s, d = 2s, f d","line 1: this limit is not known in advance: put 'within' around it"),("let f takes d:t { wait uart has x within d }\nlet d = 1s, d = 2s, within 9s { f d }",None),("let n = 1, n = 2, attempt n { press }","line 1: this limit is not known in advance: put 'within' around it"),("repeat 3 as i { repeat i { press } }",None),("each d in 1s 2s { press d }",None),("repeat 3 as i { i = i * 9, repeat i { press } }","line 1: this repeat "+NR),("on,","line 1: a comma joins two actions; nothing follows this one"),("within 5s { press","line 1: missing }"),("let wait = 1","line 1: wait is a word of the language"),
 ("check rail is running","line 1: rail can be low or high"),("let f takes s:s n:n { press }","line 1: text runs to the end of the line, so it must be the last value (in None)"),('print "abc',"line 1: unclosed text"),("press; press","line 1: no ; is needed: a line ends by itself"),("within 9s { attempt { press } finally { wait uart has x } }","line 1: this wait needs a limit: add 'within', here or around it (cleanup needs its own limits)"),("let f takes d:t { attempt { press } finally { wait uart has x within d } }\nf 3s",None)]:
    try: compile_(s,LIB()); g=None
    except Bad as z: g=speak(str(z))
    t(f"{s!r} -> {e or 'accepted'}",g,e.replace(" (in None)","") if e else e) if "in None" not in (e or "") else t(f"{s!r} -> {e[:70]}",(g or "").split(" (in")[0],e.split(" (in")[0])
# the scope rule, helpers, files
t("a helper sees and changes the names around it",go("let k = 1\nlet x:t\nlet add takes n:n { k = k + n, x = 2s }\nadd 4, add 5\nprint {k} {x}"),(0,["10 2.00s"]))
t("helpers within helpers, shadowing",go("let k = 1\nlet a { let k = 5\nlet b { k = k * 2 }\nb, return k }\nlet y = a\nprint {y} {k}"),(0,["10 1"]))
t("a function sees where it was written, not who calls it",go("let k = 1\nlet f { print {k} }\nif rail is low { let k = 9, f }"),(0,["1"]))
def sv(l,line,text=""):
    try: n_,b,br=save(l,line,lambda:text,World()); return n_,[f for f,_ in br]
    except Bad as z: return l,speak(str(z))
SEEN="// slowest\ntakes kernel:i rounds:n within 20\nlet slowest:t = 0s\nlet once {\n    let ready:m = boot kernel 5s\n    let done:m = wait uart since ready has \"tests passed\" within 5s\n    if done - ready > slowest { slowest = done - ready }\n}\nrepeat rounds { once }\nreturn slowest\n"
l,e1=sv(LIB(),"slow",SEEN); t("a file with a helper",(e1,go("slow stable 3",l=l)),([],(0,["1.00s"])))
l,e1=sv(LIB(),"twice takes x:n { return x * 2 }"); t("bench save takes what let takes",(e1,l.src["twice"],go("let y = twice 4\nprint {y}",l=l)),([],"takes x:n\nreturn x * 2\n",(0,["8"])))
l,e1=sv(LIB(),"loop","loop"); l,e2=sv(l,"wait","press"); l,e3=sv(l,"boot","reset"); l,e4=sv(l,"tries = 3"); t("saving: itself, words of the language, and what it breaks",(e1,e2,e3,e4,go("measure stable",l=l)[1]),("loop uses itself; use repeat","line 1: wait is a word of the language",["measure"],[],"line 5: boot stable".split(" ")[0]+" "+go("measure stable",l=l)[1].split(" ",1)[1]))
w=World(); go("on, hold",w); t("a button left held stays held",bool(w.down)); go("release",w); t("...until released",bool(w.down),False)
w=World(); L=LIB(); go("let mine = 5, boot candidate, hold",w,L); t("a script's names end with it; what it did to the target stays",(go("print {mine}",w,L),w.up,bool(w.down),w.kernel),((2,"line 1: no mine here. For the braces themselves, write {{mine}}"),True,True,"panic"))
w=World(); L=LIB(); go("boot stable, off, boot candidate",w,L); n_=len(w.boots); a_=save(L,"crash = wait uart since "+str(n_)+" has PANIC within 2s",None,w)[0]; b_=save(a_,"bad = "+str(n_)+".image",None,w)[0]; c_=save(b_,"last:m = "+str(n_),None,w)[0]; t("saving from the record: a moment, a boot, its image",(a_.v["crash"][0],b_.v["bad"],c_.v["last"][0],go("serve bad, let k = last.image, serve k",w,c_)[0],go("wait uart since 99 has x within 1s",w,L)),("moment",("image","panic"),"moment",0,(1,"boot 99 is not in the record")))
t("no bench names at all: the core and what you write yourself",run("let press { hold, wait 200ms, release }\nif rail is low { press }\nwait uart has tests passed within 9s\nprint ok",Lib(),World())[2].out,["ok"])
# one language: what four shells and SSH deliver means the same as the line itself
def norm(x):
    if isinstance(x,re.Pattern): return x.pattern
    if isinstance(x,str): return re.sub(r"__\d+","",x)
    if isinstance(x,(list,tuple)):
        x=list(x)
        if len(x)>1 and isinstance(x[0],str) and isinstance(x[1],int): x[1]=0
        return [norm(y) for y in x]
    return x
def tree(s): b,_,_,_=compile_(s,LIB()); return norm(b)
def cmd():
    sig=lambda:r.choice(["uart has tests passed",'uart has "tests passed"',"uart has PANIC","rail is low","core is not halted","uart idle 700ms","uart matches \"a(b|c)+ \\w*\"","loader has start","not rail is high","link is up and rail is high"])
    tm=lambda:r.choice(["200ms","5s","1.5s","2m","1h"]); vs=[]; out=[]
    for i in range(r.randint(1,4)):
        im=lambda:r.choice(["stable","candidate"]+[v for v,k in vs if k=="i"]); mo=[v for v,k in vs if k=="m"]; ts=[v for v,k in vs if k=="t"]
        since=f" since {r.choice(mo)}" if mo and r.random()<.6 else ""; k=r.randint(0,10); v=f"v{i}"
        if k<8: out.append(["press",f"press {r.choice([tm()]+ts)}",f"hold, wait {sig()} within {tm()}, release",f"wait {sig()} within {r.choice([tm()]+ts)}"+r.choice([""," unless uart has PANIC"]),f"wait uart{since} has {r.choice(['up','high','5s','a-b=c'])} within {tm()}",f"boot {im()} {r.choice(['','30s'])}".strip(),f"send {r.choice(['reboot','echo a+b=c @x','42 within limits','root=/dev/ram0 a,b'])}",f"check {sig()}"][k])
        elif k==8: out.append(f"let {v} = push"); vs.append((v,"i"))
        elif k==9: out.append(f"let {v} = {r.choice(['hold','boot stable 5s','wait rail is high within 1s'])}"); vs.append((v,"m"))
        elif len(mo)>0: out.append(f"let {v} = {r.choice(mo)} - {r.choice(mo)}"); out.append("print took: {"+v+"}")
        else: out.append(f"let {v}:t = {tm()}"); vs.append((v,"t"))
    return ", ".join(out)
L=[cmd() for _ in range(400)]; S={"bash":["bash"],"zsh":["zsh","-f"],"fish":["fish","--no-config"],"dash":["dash"]}
for k,v in S.items():          # argv from a shell on the bench, and the words SSH joins with spaces
    p=subprocess.run(v+["-c","\n".join("/usr/bin/printf '%s\\0' "+l+"; /usr/bin/printf '\\n\\0'" for l in L)],capture_output=True,stdin=subprocess.DEVNULL); A=[x.split("\0")[:-1] for x in p.stdout.decode().split("\n\0")[:-1]]; same=ssh=0
    for l,av in zip(L,A):
        try: want=tree(l); same+=tree(argv(av))==want; ssh+=tree(" ".join(av))==want
        except Bad as z: print("refused",l,"|",z)
    t(f"{k}: 400 commands mean the same typed on the bench, sent over SSH, and as a script",(len(A),same,ssh),(400,400,400))
ins=0
for l in L: fn=compile_("let zz {\n"+l+"\n}",LIB())[1]; ins+=norm(fn[[k for k in fn if k.startswith("zz__")][-1]][3])==tree(l)
t("all 400 also fit unchanged inside a function",ins,400)
# the guarantee
def cond(): return r.choice(['uart has tests passed','uart has never','rail is low','rail is high','core is running','uart idle 700ms','loader has start','not rail is low'])
def prog(d,lim):
    out=[]
    for _ in range(r.randint(1,3)):
        Q=f"{r.choice([50,200,900,2500])}ms"; k=r.randint(0,13 if d else 5); own="" if lim and r.random()<.5 else f" within {Q}"
        out.append(["press",f"wait {Q}",f"wait {cond()}{own}",f"attempt {{ hold, wait {cond()}{own} }} finally {{ release }}",r.choice(["call SYSTEM_RESET","call SYSTEM_OFF","check rail is low","fail x"]),f"wait {cond()} unless {cond()}{own}"][k] if k<6 else
         f"if {cond()} {{ {prog(d-1,lim)} }} else {{ {prog(d-1,lim)} }}" if k==6 else f"repeat {r.randint(0,4)} {{ {prog(d-1,lim)} }}" if k==7 else r.choice([f"within {Q} {{ repeat {{ if {cond()} {{ break }}, {prog(d-1,True)} }} }}","grow","repeat k { "+prog(d-1,lim)+" }"]) if k==8 else f"repeat {{ {prog(d-1,True)} }}" if k==9 and lim else guard(d,lim,Q))
    return r.choice(["\n",", "]).join(out)
def guard(d,lim,Q):
    x_=r.random()<.4; w=r.random()<.6 or not x_
    x=(f"attempt {r.randint(1,3)} " if x_ else"")+(f"within {Q} " if w else"")+(f"unless {cond()} " if r.random()<.3 else"")+f"{{ {prog(d-1,lim or w)} }}"
    if r.random()<.6: x+=f" else {{ {prog(d-1,lim)} }}"
    if r.random()<.4: x+=f" finally {{ {prog(d-1,False)} }}"
    return x
L0=LIB(); other=0; ran=ref=over=0; tight=0; stop=time.time()+34
while ran<1500 and time.time()<stop:
    s="let k = 2\nlet grow { k = k + 1 }\nlet f takes d:t n:n {\n"+prog(2,False).replace("within 200ms","within d").replace("wait 200ms","wait d").replace("repeat 3 ","repeat n ")+"\n}\n"+prog(2,False)+f"\nf {r.choice([50,400,3000])}ms {r.randint(0,4)}\nrepeat {r.randint(0,3)} as i {{ f 1s i }}"
    try: b,fn,bound,_=compile_(s,L0)
    except Bad as z:
        if 'needs a limit' in str(z) and 'repeat k' in s: ref+=1
        else: other+=1; other<3 and print(z,s)
        continue
    w=World(r.choice(["good","panic","hung"]),r.random()<.7); w.store.update({K2P[k_]+n_:x_ for n_,(k_,x_) in L0.v.items()}); e=Run(w,fn)
    try: e.block(b,[{}])
    except Fail: pass
    ran+=1; tight=max(tight,w.now/bound if bound else 0); over+=w.now>bound+.011
print(f"random programs: {ran} run, {ref} refused as unbounded, {over} over their limit; closest reached {tight:.0%}"); t("no program exceeds its limit",over+other,0)
print(f"{n-bad}/{n} passed"); sys.exit(bad>0)
