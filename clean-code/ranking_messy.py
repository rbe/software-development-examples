from math import log
from index import lookup
from model import Hit
from text import split


def rank(n, ix, w, flag=True):
    # get the names
    l = lookup(ix, w)
    if len(l) > 0:
        res = []
        for x in l:
            # split the text
            t = split(n[x])
            s = 0
            for y in w:
                c = 0
                for z in t:
                    if z == y:
                        c = c + 1
                s = s + c / len(t) * log(len(n) / len(ix[y]))
            res.append((-s, x, n[x].strip().split("\n")[0]))
        # newest first
        res.sort()
        res2 = []
        for r in res:
            if flag == True:
                res2.append(Hit(r[1], -r[0], r[2]))
            else:
                res2.append(Hit(r[1], -r[0], ""))
        return res2
    else:
        return []


def correct(ix, w):
    w2 = []
    m = []
    for x in w:
        if x not in ix:
            # old version, maybe we need it again
            # c = [k for k in ix if k.startswith(x[:3])]
            c = []
            for k in ix:
                if len(k) - len(x) <= 1 and len(x) - len(k) <= 1:
                    d = list(range(len(k) + 1))
                    for i in range(len(x)):
                        d2 = [i + 1]
                        for j in range(len(k)):
                            if x[i] == k[j]:
                                d2.append(min(d[j], d[j + 1] + 1, d2[j] + 1))
                            else:
                                d2.append(min(d[j] + 1, d[j + 1] + 1, d2[j] + 1))
                        d = d2
                    if d[len(k)] == 1:
                        c.append(k)
            c.sort()
            if len(c) == 1:
                # tell the user
                m.append(f'No note has "{x}". Searching for "{c[0]}".')
                w2.append(c[0])
            else:
                if len(c) > 1:
                    m.append(f'No note has "{x}". Similar words: {", ".join(c)}')
                w2.append(x)
        else:
            w2.append(x)
    return w2, m
