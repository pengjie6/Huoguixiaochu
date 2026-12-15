import re, json

path = r"D:/unitystudy/project/huoguixiaochu/Assets/Scenes/Level.unity"
src = open(path, encoding="utf-8").read()

docs = re.split(r'--- !u!(\d+) &(\d+)\n', src)
objs = {}
i = 1
while i + 2 <= len(docs):
    cls = int(docs[i]); fid = int(docs[i+1]); body = docs[i+2]
    objs[fid] = (cls, body)
    i += 3

gos = {}; transforms = {}; texts = {}
for fid, (cls, body) in objs.items():
    if cls == 1:
        m = re.search(r'm_Name: (.*)', body)
        comps = [int(c) for c in re.findall(r'- component: \{fileID: (-?\d+)\}', body)]
        gos[fid] = {'name': m.group(1).strip(), 'comps': comps}
    elif cls in (4, 224):
        transforms[fid] = body
    elif cls == 114 and 'm_Text:' in body:
        texts[fid] = body

def parse(body):
    g = int(re.search(r'm_GameObject: \{fileID: (\d+)\}', body).group(1))
    fm = re.search(r'm_Father: \{fileID: (\d+)\}', body)
    f = int(fm.group(1)) if fm else 0
    def grab(pat):
        m = re.search(pat, body)
        return (float(m.group(1)), float(m.group(2))) if m else (0.0, 0.0)
    return {'go': g, 'father': f,
            'ap': grab(r'm_AnchoredPosition: \{x: ([-\d.]+), y: ([-\d.]+)\}'),
            'sd': grab(r'm_SizeDelta: \{x: ([-\d.]+), y: ([-\d.]+)\}'),
            'amin': grab(r'm_AnchorMin: \{x: ([-\d.]+), y: ([-\d.]+)\}'),
            'amax': grab(r'm_AnchorMax: \{x: ([-\d.]+), y: ([-\d.]+)\}'),
            'piv': grab(r'm_Pivot: \{x: ([-\d.]+), y: ([-\d.]+)\}')}

tf2 = {fid: parse(body) for fid, body in transforms.items()}

for fid, body in texts.items():
    gofid = int(re.search(r'm_GameObject: \{fileID: (\d+)\}', body).group(1))
    name = gos.get(gofid, {}).get('name', '?')
    col = re.search(r'm_Color: \{r: ([\d.]+), g: ([\d.]+), b: ([\d.]+), a: ([\d.]+)\}', body)
    fs = re.search(r'm_FontSize: (\d+)', body)
    txt = re.search(r'm_Text: (.*)', body).group(1).strip()
    chain = []
    cur = None
    for cfid in gos.get(gofid, {}).get('comps', []):
        if cfid in transforms: cur = cfid; break
    t_chain = []
    c = cur
    for _ in range(10):
        if c is None or c not in tf2: break
        t_chain.append(gos.get(tf2[c]['go'], {}).get('name', '?'))
        c = tf2[c]['father']
    ch = ' / '.join(reversed(t_chain[-6:]))
    low = ch.lower() + name.lower()
    if any(k in low for k in ['gold', 'prop', 'energy', 'number', 'count', 'coin']):
        print(json.dumps({'name': name, 'text': txt[:16], 'color': col.groups() if col else None,
                          'fs': fs.group(1) if fs else '?', 'tf': cur, 'chain': ch}, ensure_ascii=False))
