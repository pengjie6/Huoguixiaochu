import re, glob, os, struct, json

def parse_prefab(p):
    s=open(p,encoding='utf-8').read()
    blocks={}
    for m in re.finditer(r'--- !u!(\d+) &(\d+)\n(\w+):\n(.*?)(?=\n--- |\Z)', s, re.S):
        t,fid,cls,body=m.groups()
        blocks[fid]=(cls,body)
    # Transform: go / father / children / scale
    trans={}
    for fid,(cls,body) in blocks.items():
        if cls!='Transform': continue
        go=re.search(r'm_GameObject: \{fileID: (\d+)\}',body)
        fa=re.search(r'm_Father: \{fileID: (\d+)\}',body)
        sc=re.search(r'm_LocalScale: \{x: ([\-\d.eE]+), y: ([\-\d.eE]+), z: ([\-\d.eE]+)\}',body)
        ch=re.findall(r'- \{fileID: (\d+)\}', re.search(r'm_Children:(.*)',body,re.S).group(1)) if re.search(r'm_Children:',body) else []
        trans[fid]=dict(go=go.group(1) if go else None, father=fa.group(1) if fa else None,
                        scale=[float(x) for x in sc.groups()] if sc else [1,1,1], children=ch)
    # GameObject -> components
    gocomp={}
    for fid,(cls,body) in blocks.items():
        if cls!='GameObject': continue
        comps=re.findall(r'component: \{fileID: (\d+)\}',body)
        nm=re.search(r'm_Name: (.*)',body)
        gocomp[fid]=dict(name=nm.group(1).strip() if nm else '', comps=comps)
    # 找到有 MeshRenderer 的 transform 链
    out=[]
    for fid,(cls,body) in blocks.items():
        if cls!='MeshRenderer': continue
        go=re.search(r'm_GameObject: \{fileID: (\d+)\}',body).group(1)
        # 找该 go 的 transform
        tf=[k for k,v in trans.items() if v['go']==go]
        if not tf: continue
        tfid=tf[0]
        # 找 MeshFilter
        mf=[c for c in gocomp[go]['comps'] if blocks.get(c,('',''))[0]=='MeshFilter']
        mesh=None
        if mf:
            mm=re.search(r'm_Mesh: \{fileID: (\d+), guid: ([a-f0-9]+), type: (\d+)\}', blocks[mf[0]][1])
            if mm: mesh=(mm.group(1),mm.group(2),mm.group(3))
        # 累计父级 scale
        chain=[]; cur=tfid
        while cur and cur in trans:
            chain.append(trans[cur]['scale']); cur=trans[cur]['father']
        sc=[1,1,1]
        for c in chain:
            sc=[sc[i]*c[i] for i in range(3)]
        out.append(dict(go=go, name=gocomp[go]['name'], tf=tfid, local=trans[tfid]['scale'],
                        world=sc, mesh=mesh, depth=len(chain)))
    return out, blocks, trans

def mesh_aabb(guid):
    for f in glob.glob('Assets/**/*.asset.meta', recursive=True)+glob.glob('Assets/**/*.FBX.meta', recursive=True):
        if guid in open(f,encoding='utf-8',errors='ignore').read()[:200]:
            asset=f[:-5]
            if not asset.endswith('.asset'): return None
            s=open(asset,encoding='utf-8',errors='ignore').read()
            c=re.search(r'm_Center: \{x: ([\-\d.eE]+), y: ([\-\d.eE]+), z: ([\-\d.eE]+)\}',s)
            e=re.search(r'm_Extent: \{x: ([\-\d.eE]+), y: ([\-\d.eE]+), z: ([\-\d.eE]+)\}',s)
            if c and e:
                return dict(center=[float(x) for x in c.groups()], extent=[float(x) for x in e.groups()])
    return None

s=open('Assets/Resources/ProductSet/ProductSet.asset',encoding='utf-8').read()
ids=set()
for m in re.finditer(r'productList: ([0-9a-f]+)', s):
    h=m.group(1)
    ids |= {struct.unpack('<i', bytes.fromhex(h[i:i+8]))[0] for i in range(0,len(h),8)}

rows=[]
for i in sorted(ids):
    p=f'Assets/Resources/Wares/{i}/{i}.prefab'
    rends,blocks,trans=parse_prefab(p)
    for r in rends:
        bb=mesh_aabb(r['mesh'][1]) if r['mesh'] else None
        h=(bb['extent'][1]*2*r['world'][1]) if bb else None
        rows.append(dict(id=i, name=r['name'], local=r['local'], world=[round(x,3) for x in r['world']],
                         h=None if h is None else round(h,3), meshfound=bb is not None))
for r in rows:
    print(r)
json.dump(rows, open('.workbuddy/wares_probe.json','w'), indent=1)
print('总渲染节点', len(rows), '商品', len(ids))
