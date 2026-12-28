def overview(n):
    d = {}
    for k in n:
        if len(k) > 7 and k[4] == "-" and k[7] == "-" and k[0:4].isdigit() and k[5:7].isdigit():
            m = k[0:7]
        else:
            m = "no date"
        if m in d:
            d[m] = d[m] + 1
        else:
            d[m] = 1
    # find max
    b = 0
    for m in d:
        if m != "no date":
            if d[m] > b:
                b = d[m]
    r = []
    for m in sorted(d):
        if d[m] == b and m != "no date":
            r.append(f"{m}: {d[m]} *")
        else:
            r.append(f"{m}: {d[m]}")
    return r
