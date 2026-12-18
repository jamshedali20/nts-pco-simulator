"""Generate calculation MCQs whose answers are computed, not typed.
Output: sources/authored/computed.txt in the pipe format
  @ subject|topic|difficulty
  stem | correct | wrong | wrong | wrong | explanation
"""
import random, statistics, ipaddress, os, sys

R = random.Random(2026)
OUT = os.path.join(os.path.dirname(__file__), "..", "sources", "authored", "computed.txt")
lines = []

def emit(header, items):
    lines.append("@ " + header)
    for it in items:
        assert len(set(it[1:5])) == 4, it
        lines.append(" | ".join(str(x) for x in it))

def okip(c):
    return not (isinstance(c, str) and c.count(".") == 3 and int(c.split(".")[-1]) > 255)

def wrongs(correct, cands):
    cands = [c for c in cands if okip(c)]
    out = []
    for c in cands:
        if c != correct and c not in out:
            out.append(c)
        if len(out) == 3:
            return out
    raise ValueError((correct, cands))

# ---------- IT: number systems ----------
items = []
used = set()
for n in R.sample(range(9, 250), 34):
    b = bin(n)[2:]
    if R.random() < 0.5:
        w = wrongs(b, [bin(n + d)[2:] for d in (1, -1, 2, -2, 4, 8)])
        items.append((f"Decimal {n} in binary is:", b, *w, f"{n} = {' + '.join(str(1 << i) for i in range(len(b)) [::-1] if b[len(b)-1-i] == '1')} -> {b}."))
    else:
        w = wrongs(str(n), [str(n + d) for d in (1, -1, 2, -2, 4, -4)])
        items.append((f"Binary {b} equals decimal:", n, *w, f"Add the place values of the 1-bits: {' + '.join(str(1 << i) for i in range(len(b))[::-1] if b[len(b)-1-i] == '1')} = {n}."))
for n in R.sample(range(17, 255), 16):
    h = format(n, "X")
    if R.random() < 0.5:
        w = wrongs(str(n), [str(n + d) for d in (16, -16, 1, -1, 10)])
        items.append((f"Hexadecimal {h} equals decimal:", n, *w, f"{h[0]} x 16 + {int(h[1],16)} = {n}."))
    else:
        w = wrongs(h, [format(n + d, "X") for d in (16, -16, 1, -1, 2)])
        items.append((f"Decimal {n} in hexadecimal is:", h, *w, f"{n} / 16 = {n//16} remainder {n%16} -> {h}."))
for n in R.sample(range(9, 63), 10):
    o = format(n, "o")
    w = wrongs(str(n), [str(n + d) for d in (8, -8, 1, -1, 2)])
    items.append((f"Octal {o} equals decimal:", n, *w, f"{o[0]} x 8 + {o[1]} = {n}."))
for n in R.sample(range(5, 15), 6):
    b = format(n, "04b"); h = format(n, "X")
    w = wrongs(h, [format(x, "X") for x in (n + 1, n - 1, n + 2, n - 2) if 0 <= x < 16])
    items.append((f"Binary {b} equals hexadecimal:", h, *w, f"{b} = {n} = {h} in hex (one hex digit = 4 bits)."))
emit("it|Number systems & logic|medium", items)

# ---------- IT: subnetting ----------
items = []
for p in range(17, 31):
    hosts = 2 ** (32 - p) - 2
    w = wrongs(str(hosts), [str(2 ** (32 - p)), str(hosts // 2), str(hosts * 2 + 2), str(hosts - 2)])
    items.append((f"Number of usable host addresses in a /{p} subnet:", hosts, *w, f"2^{32-p} - 2 = {hosts} (network and broadcast addresses are not usable)."))
for p in (8, 16, 20, 22, 23, 25, 27, 28, 29, 30):
    mask = str(ipaddress.IPv4Network(f"0.0.0.0/{p}").netmask)
    others = [str(ipaddress.IPv4Network(f"0.0.0.0/{q}").netmask) for q in (p + 1, p - 1, p + 2, p - 2) if 1 <= q <= 32]
    w = wrongs(mask, others)
    items.append((f"Subnet mask for the CIDR prefix /{p} is:", mask, *w, f"/{p} means {p} network bits set to 1."))
for _ in range(14):
    p = R.choice([24, 25, 26, 27, 28])
    o3 = R.randint(0, 50); size = 2 ** (32 - p)
    start = R.randrange(0, 256, size); host = start + R.randint(1, size - 2)
    net = ipaddress.IPv4Network(f"192.168.{o3}.{start}/{p}")
    if R.random() < 0.5:
        ans = str(net.broadcast_address)
        w = wrongs(ans, [f"192.168.{o3}.{start + size}", f"192.168.{o3}.255" if ans != f"192.168.{o3}.255" else f"192.168.{o3}.254", f"192.168.{o3}.{start}", f"192.168.{o3}.{start + size - 2}", f"192.168.{o3 + 1}.{start}"])
        items.append((f"Broadcast address of the subnet containing 192.168.{o3}.{host}/{p}:", ans, *w, f"Block size is {size}; the subnet is {net.network_address}, so the last address {ans} is the broadcast."))
    else:
        ans = str(net.network_address)
        w = wrongs(ans, [f"192.168.{o3}.{host}", f"192.168.{o3}.0" if start else f"192.168.{o3}.{size}", f"192.168.{o3}.{start + 1}", f"192.168.{o3}.{start + size - 1}", f"192.168.{o3 + 1}.{start}"])
        items.append((f"Network address of host 192.168.{o3}.{host}/{p}:", ans, *w, f"Block size is {size}; {host} falls in the block starting at {start}."))
emit("it|IP addressing|hard", items)

# ---------- Computer: Excel formula evaluation ----------
items = []
for _ in range(14):
    xs = R.sample(range(2, 60), 4)
    f = R.choice(["SUM", "AVERAGE", "MAX", "MIN", "COUNT"])
    val = {"SUM": sum(xs), "AVERAGE": statistics.mean(xs), "MAX": max(xs), "MIN": min(xs), "COUNT": len(xs)}[f]
    val = int(val) if float(val).is_integer() else round(val, 2)
    cands = [sum(xs), max(xs), min(xs), round(statistics.mean(xs), 2), len(xs), sum(xs) - max(xs), max(xs) - min(xs)]
    cands = [int(c) if float(c).is_integer() else c for c in cands]
    w = wrongs(val, cands)
    items.append((f"=={f}({','.join(map(str, xs))}) returns:".replace("==", "="), val, *w, f"{f} of {', '.join(map(str, xs))} = {val}."))
for _ in range(8):
    a, b = R.randint(11, 60), R.randint(3, 9)
    items.append((f"=MOD({a},{b}) returns:", a % b, *wrongs(a % b, [a // b, b, (a % b) + 1, (a % b) + 2, 0]), f"{a} = {b} x {a//b} + {a%b}; MOD gives the remainder."))
for _ in range(8):
    x = round(R.uniform(1, 99), 3); d = R.choice([0, 1, 2])
    fn = R.choice(["ROUND", "ROUNDUP", "ROUNDDOWN"])
    import math
    f = 10 ** d
    val = {"ROUND": round(x + 1e-9, d), "ROUNDUP": math.ceil(x * f) / f, "ROUNDDOWN": math.floor(x * f) / f}[fn]
    fmt = (lambda v: f"{v:.{d}f}") if d else (lambda v: str(int(v)))
    c = fmt(val)
    w = wrongs(c, [fmt(math.ceil(x * f) / f), fmt(math.floor(x * f) / f), fmt(round(x + 1e-9, d)), fmt(val + 1 / f), fmt(val - 1 / f), str(x)])
    items.append((f"={fn}({x},{d}) returns:", c, *w, f"{fn} to {d} decimal place(s): {x} -> {c}."))
words = ["PAKISTAN", "LAHORE", "SAFECITY", "NETWORK", "COMPUTER", "PUNJAB", "POLICE", "EXCEL", "RAWALPINDI", "MULTAN"]
for wd in words:
    k = R.randint(2, 4)
    if R.random() < 0.5:
        c = wd[:k]; w = wrongs(c, [wd[-k:], wd[1:k + 1], wd[:k + 1], wd[:k - 1]])
        items.append((f'=LEFT("{wd}",{k}) returns:', c, *w, f"LEFT takes the first {k} characters."))
    else:
        c = wd[-k:]; w = wrongs(c, [wd[:k], wd[-k - 1:-1], wd[-k - 1:], wd[-k + 1:]])
        items.append((f'=RIGHT("{wd}",{k}) returns:', c, *w, f"RIGHT takes the last {k} characters."))
for wd in R.sample(words, 6):
    s = R.randint(2, 3); k = R.randint(2, 3); c = wd[s - 1:s - 1 + k]
    w = wrongs(c, [wd[s:s + k], wd[:k], wd[s - 2:s - 2 + k] if s > 1 else wd[-k:], wd[-k:], wd[s - 1:s + k]])
    items.append((f'=MID("{wd}",{s},{k}) returns:', c, *w, f"MID starts at character {s} and takes {k} characters."))
for wd in R.sample(words, 6):
    n = len(wd)
    items.append((f'=LEN("{wd}") returns:', n, *wrongs(n, [n - 1, n + 1, n + 2, n - 2]), f"{wd} has {n} characters."))
for _ in range(8):
    a, b = R.randint(10, 90), R.randint(10, 90)
    op = R.choice([">", "<", ">=", "="])
    res = {">": a > b, "<": a < b, ">=": a >= b, "=": a == b}[op]
    yes, no = R.choice([("Pass", "Fail"), ("Yes", "No"), ("High", "Low")])
    c = yes if res else no
    items.append((f'If A1 = {a} and B1 = {b}, =IF(A1{op}B1,"{yes}","{no}") returns:', c, *wrongs(c, [no if res else yes, "TRUE", "FALSE", "#VALUE!"]), f"{a} {op} {b} is {'TRUE' if res else 'FALSE'}, so IF returns \"{c}\"."))
for _ in range(8):
    a, b, c_ = R.randint(2, 9), R.randint(2, 9), R.randint(2, 9)
    form = R.choice(["={a}+{b}*{c}", "=({a}+{b})*{c}", "={a}^2+{b}", "={a}*{b}-{c}"])
    expr = form.format(a=a, b=b, c=c_)
    val = eval(expr[1:].replace("^", "**"))
    alt = [eval(x) for x in [f"({a}+{b})*{c_}", f"{a}+{b}*{c_}", f"{a}*2+{b}", f"{a}*({b}-{c_})", f"{a}+{b}+{c_}"]]
    items.append((f"Result of the Excel formula {expr}:", val, *wrongs(val, alt + [val + 1, val - 1]), "Excel follows BODMAS: brackets, then ^, then * and /, then + and -."))
emit("computer|MS Excel|medium", items)

# ---------- DS: statistics ----------
items = []
for _ in range(14):
    xs = sorted(R.sample(range(1, 40), R.choice([5, 6, 7])))
    m = statistics.median(xs); m = int(m) if float(m).is_integer() else m
    alts = [round(statistics.mean(xs), 1), xs[len(xs) // 2 - 1], xs[len(xs) // 2], xs[-1] - xs[0], xs[len(xs)//2 + 1]]
    data = xs[:]; R.shuffle(data)
    items.append((f"Median of {', '.join(map(str, data))}:", m, *wrongs(m, alts + [m + 1, m - 1]), f"Sorted: {', '.join(map(str, xs))}; middle value(s) give {m}."))
for _ in range(10):
    xs = R.sample(range(2, 30), 4); s = sum(xs)
    if s % 4: xs[0] += 4 - s % 4
    mean = sum(xs) // 4
    items.append((f"Mean of {', '.join(map(str, xs))}:", mean, *wrongs(mean, [sum(xs), mean + 1, mean - 1, mean + 2, statistics.median(xs)]), f"Sum {sum(xs)} / 4 = {mean}."))
for _ in range(8):
    xs = R.sample(range(3, 70), 5)
    r = max(xs) - min(xs)
    items.append((f"Range of {', '.join(map(str, xs))}:", r, *wrongs(r, [max(xs), min(xs), sum(xs) // 5, r + 1, r - 2]), f"Range = max - min = {max(xs)} - {min(xs)} = {r}."))
for _ in range(6):
    base = R.sample(range(1, 20), 4); mo = base[1]
    xs = base + [mo, mo]; R.shuffle(xs)
    items.append((f"Mode of {', '.join(map(str, xs))}:", mo, *wrongs(mo, [b for b in base if b != mo] + [mo + 1]), f"{mo} appears most often."))
emit("ds|Statistics|medium", items)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write("\n".join(lines) + "\n")
print(OUT, sum(1 for l in lines if "|" in l and not l.startswith("@")))
