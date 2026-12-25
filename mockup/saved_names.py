from language import *; import os; D=os.path.dirname(os.path.realpath(__file__))+"/saved/"
def LIB(): l=Lib(); l.src={n:open(D+n).read() for n in os.listdir(D)}; l.v={"stable":("image","good"),"candidate":("image","panic"),"crash":("moment",0.),"SYSTEM_OFF":("number",0x84000008),"SYSTEM_RESET":("number",0x84000009)}; return l
