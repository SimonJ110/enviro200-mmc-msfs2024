"""Checks that OMSI .o3d files are plain, unprotected v1 files. It never decrypts or repairs anything.

Usage: python check_o3d.py <Model folder>
"""
# Plain reader for the ordinary v1 .o3d layout. No decryption or repair of any kind.
import sys,os,struct,math,collections
def parse(p):
  b=open(p,'rb').read(); o=3; r=dict(v=0,t=0,m=0,bones=0,texs=[],sec=[]); V=[];T=[]
  while o<len(b):
    s=b[o]; o+=1; r['sec'].append(hex(s))
    if s==0x17:
      n,=struct.unpack_from('<H',b,o);o+=2
      V=[struct.unpack_from('<8f',b,o+32*i) for i in range(n)];o+=32*n
    elif s==0x49:
      n,=struct.unpack_from('<H',b,o);o+=2
      T=[struct.unpack_from('<4H',b,o+8*i) for i in range(n)];o+=8*n
    elif s==0x26:
      n,=struct.unpack_from('<H',b,o);o+=2
      for _ in range(n):
        o+=44; l=b[o]; r['texs'].append(b[o+1:o+1+l].decode('latin1')); o+=1+l
      r['m']=n
    elif s==0x54:
      n,=struct.unpack_from('<H',b,o);o+=2;r['bones']=n
      for _ in range(n):
        l=b[o];o+=1+l;k,=struct.unpack_from('<H',b,o);o+=2+6*k
    elif s==0x79: o+=64
    else: raise ValueError('unknown section %x at %d'%(s,o))
  r['v']=len(V);r['t']=len(T)
  if o!=len(b): raise ValueError('length')
  if any(not math.isfinite(x) for v in V for x in v): raise ValueError('nonfinite')
  if any(max(t[:3])>=len(V) for t in T): raise ValueError('index')
  nl=[math.sqrt(v[3]**2+v[4]**2+v[5]**2) for v in V]
  r['unit']=sum(abs(x-1)<.02 for x in nl)/max(1,len(nl))
  r['bb']=[(round(min(v[i] for v in V),2),round(max(v[i] for v in V),2)) for i in range(3)] if V else None
  # normals agree with face geometry?
  g=c=0
  for a,bb,d,_ in T:
    A,B,D=V[a],V[bb],V[d];u=[B[i]-A[i] for i in range(3)];w=[D[i]-A[i] for i in range(3)]
    f=(u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]);L=math.sqrt(sum(x*x for x in f))
    if L>1e-9:
      c+=1; g+=abs(sum(f[i]*A[3+i] for i in range(3))/L)>.5
  r['agree']=g/max(1,c)
  return r
if __name__=='__main__':
  d=sys.argv[1]; ok={};bad=[]
  for f in sorted(os.listdir(d)):
    if f.lower().endswith('.o3d'):
      try: ok[f.lower()]=parse(os.path.join(d,f))
      except Exception as e: bad.append((f,repr(e)))
  print('ok',len(ok),'bad',len(bad),bad[:10])
  print(collections.Counter(tuple(r['sec']) for r in ok.values()))
  print('low unit normals',[(f,round(r['unit'],2)) for f,r in ok.items() if r['unit']<.9][:20])
  print('low agreement',sorted((round(r['agree'],2),f) for f,r in ok.items() if r['t'])[:15])
  for f in ('body_115_front.o3d','body_115_rear.o3d','interior_cab.o3d','wheel_ml_115.o3d'): print(f,ok.get(f))
  for c in ('e200mmc_115.cfg','e200mmc_89.cfg'):
    L=open(os.path.join(d,c),encoding='latin1').read().splitlines()
    ms=[L[i+1].strip().lower() for i,l in enumerate(L) if l.strip()=='[mesh]']
    print(c,'refs',len(ms),'unique',len(set(ms)),'missing',[m for m in set(ms) if m not in ok][:10],'tris',sum(ok[m]['t'] for m in ms if m in ok),'verts',sum(ok[m]['v'] for m in ms if m in ok))
