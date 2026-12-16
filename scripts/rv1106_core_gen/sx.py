import re
def split_top(t):
    """return list of (start,end) of top-level children of the root form"""
    i=t.index("(");d=0;out=[];st=None;k=i;instr=False
    n=len(t)
    while k<n:
        c=t[k]
        if instr:
            if c=="\\": k+=1
            elif c=='"': instr=False
        else:
            if c=='"': instr=True
            elif c=="(":
                d+=1
                if d==2: st=k
            elif c==")":
                if d==2: out.append((st,k+1))
                d-=1
        k+=1
    return out
