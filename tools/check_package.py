"""Checks the generated MSFS project: XML, node and animation names, textures, and that every script runs."""
import math,os,sys,re,json,itertools,xml.etree.ElementTree as ET
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths
R=os.path.join(paths.WORK,'Enviro200MMC_Project');bad=[];n=0
for d,_,fs in os.walk(R):
  for f in fs:
    if f.endswith('.xml'):
      try: ET.parse(os.path.join(d,f));n+=1
      except Exception as e: bad.append((f,str(e)))
C=next(os.path.join(d,'common') for d,s,_ in os.walk(R) if 'common' in s)
def tok(s): return re.findall(r'\([^)]*\)|(?:if|els)\{|\}|[^\s]+',s)
class Err(Exception): pass
def run(T,S,st=None):
  st=[] if st is None else st
  def end(i):
    d=1
    while d: i+=1;d+=(T[i].endswith('{'))-(T[i]=='}')
    return i
  i=0
  while i<len(T):
    t=T[i]
    if t[0]=='(':
      v,*u=t[1:-1].split(',');v=v.strip()
      if not u and v[0]!='>' : raise Err('no unit '+t)
      if v.startswith('>K:2:'): S[v[1:]]=(float(st.pop(-2)),float(st.pop()))
      elif v[0]=='>': S[v[1:]]=float(st.pop())
      else: st.append(S.get(v,0.))
    elif t=='if{':
      e=end(i)
      if st.pop():
        run(T[i+1:e],S,st)
        if e+1<len(T) and T[e+1]=='els{': e=end(e+1)
        i=e
      else:
        i=e
        if e+1<len(T) and T[e+1]=='els{':
          e2=end(e+1);run(T[e+2:e2],S,st);i=e2
    elif t=='abs': st.append(abs(st.pop()))
    elif t=='!': st.append(float(not st.pop()))
    elif t=='?': c_=st.pop();y_=st.pop();x_=st.pop();st.append(x_ if c_ else y_)
    elif t=='ln': st.append(math.log(st.pop()))
    elif re.fullmatch(r'-?[\d.]+',t): st.append(float(t))
    else:
      b=st.pop();a=st.pop();O={'+':lambda:a+b,'-':lambda:a-b,'*':lambda:a*b,'/':lambda:a/b,'%':lambda:a%b,'max':lambda:max(a,b),'min':lambda:min(a,b),'>':lambda:float(a>b),'<':lambda:float(a<b),'==':lambda:float(a==b),'>=':lambda:float(a>=b),'<=':lambda:float(a<=b),'and':lambda:float(bool(a and b)),'or':lambda:float(bool(a or b))}
      if t not in O: raise Err('unknown op '+t)
      st.append(O[t]())
    i+=1
  return st
EVENTS=('WheelUp','WheelDown','LeftSingle','MiddleSingle','Lock','LeftDrag')
def mouse(t,event,x=0.):   # what a click script looks like to the interpreter for one mouse event
  t=re.sub(r"\(M:Event\) '(\w+)' scmi 0 ==",lambda m:str(int(m.group(1)==event)),t)
  return re.sub(r'\((O:\w+)\)',r'(\1, number)',t.replace('(M:RelativeX)',str(x)))
scripts=0
for x in('BUS_E200MMC.xml','BUS_E200MMC_INT.xml'):
  r=ET.parse(C+'/model/'+x).getroot();g=json.load(open(C+'/model/'+r.find('LODS/LOD').get('ModelFile')))
  N={q.get('name') for q in g['nodes']};A={a['name'] for a in g['animations']};used=set()
  if r.find('Behaviors') is None or r.find('ModelBehaviors') is not None: bad.append((x,'control code is in the wrong section'))
  for l in r.iter('LOD'):
    if not os.path.exists(C+'/model/'+l.get('ModelFile')): bad.append(('missing',l.get('ModelFile')))
  for c in r.iter('Component'):
    if c.get('Node') and c.get('Node') not in N: bad.append((x,'node',c.get('Node')))
  for a in r.iter('ANIM_NAME'):
    used.add(a.text)
    if a.text not in A: bad.append((x,'anim',a.text))
  if A-used: bad.append((x,'undriven animation',A-used))
  lit={q['name'] for q in g['nodes'] if 'mesh' in q for p in g['meshes'][q['mesh']]['primitives'] if any(g['materials'][p['material']].get('emissiveFactor',[0]))}
  driven={c.get('Node') for c in r.iter('Component') for u in c.iter('EMISSIVE_CODE')}
  if lit-driven: bad.append((x,'lamp always on',lit-driven))
  for tag,want in(('UPDATE_CODE',0),('LEFT_SINGLE_CODE',0),('CALLBACKCODE_DEFAULT_IM',0),('CALLBACKCODE_DRAG_IM',0),('ANIM_CODE',1),('EMISSIVE_CODE',1),('VISIBILITY_CODE',1)):
    for c in r.iter(tag):
      for v in itertools.product((0,1),(0,1,2),(0.,7.)):
        S={k:float(v[0]) for k in('A:ELECTRICAL MASTER BATTERY:1','A:LIGHT NAV','A:LIGHT TAXI','A:GENERAL ENG COMBUSTION:1','L:BUS_Hazard')};S.update({'L:BUS_Selector':float(v[1]),'A:VELOCITY BODY Z':v[2],'E:SIMULATION TIME':1.})
        try:
          k=max(len(run(tok(mouse(c.text,ev,.3)),S)) for ev in EVENTS) if tag.startswith('CALLBACK') else len(run(tok(c.text),S))
          if k!=want: raise Err(f'leaves {k} values')
        except Exception as e: bad.append((x,tag,repr(e),c.text.strip()[:80]));break
      scripts+=1
  for c in r.iter('Component'):   # the light knob must stop at both ends, and only pull out with the lights on
    if c.get('ID')=='dashboard_switch_lights':
      for t_ in('CALLBACKCODE_DEFAULT_IM','CALLBACKCODE_DRAG_IM'):
        S={};code=c.find('.//'+t_).text;seq=[]
        for e_ in('MiddleSingle','WheelUp','WheelUp','WheelUp','MiddleSingle','WheelDown','MiddleSingle','WheelDown','WheelDown'):
          run(tok(mouse(code,e_)),S);seq.append((int(S.get('L:BUS_LightMode',0)),int(S.get('L:BUS_Fog',0))))
        if seq!=[(0,0),(1,0),(2,0),(2,0),(2,1),(1,1),(1,0),(0,0),(0,0)]: bad.append(('light knob',t_,seq))
  U={os.path.basename(i['uri']) for i in g['images']}
  for t in U:
    if not(os.path.exists(f'{C}/texture/{t}') and os.path.exists(f'{C}/texture/{t}.xml')): bad.append(('texture',t))
  mats={m['name'] for m in g['materials']}
  if 'INT' in x:
    for a,b in re.findall(r'texture=(\S+)\nmirror=(\S+)',open(C+'/panel/panel.cfg').read()):
      if a not in mats or b not in N: bad.append(('mirror',a,b))
# ---- the tyres in the model must touch the ground exactly where the contact points do
import numpy as np,suspension as SU
def low(f,pat):
  g=json.load(open(C+'/model/'+f));par={c:i for i,q in enumerate(g['nodes']) for c in q.get('children',[])}
  def mat(i):
    q=g['nodes'][i];x,y,z,w=q.get('rotation',[0,0,0,1]);R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    M=np.eye(4);M[:3,:3]=R*np.array(q.get('scale',[1,1,1]));M[:3,3]=q.get('translation',[0,0,0]);return mat(par[i])@M if i in par else M
  out=[]
  for i,q in enumerate(g['nodes']):
    if 'mesh' in q and re.match(pat,q['name']):
      for p_ in g['meshes'][q['mesh']]['primitives']:
        a=g['accessors'][p_['attributes']['POSITION']];lo,hi=a['min'],a['max'];out.append(min((mat(i)@np.array([*v,1]))[1] for v in itertools.product(*zip(lo,hi))) if 0 else (mat(i)[1,3]))
  return min(out)
fm=open(C+'/config/flight_model.cfg').read();pt=[[float(v) for v in l.split('Properties:')[1].split(',')] for l in re.findall(r'(?m)^point\.[0-3] .*$',fm)]
hub=low('BUS_E200MMC_LOD0.gltf','wheel_');cg=float(re.search(r'static_cg_height = ([\d.]+)',fm).group(1))*.3048
for q in pt:
  g_=(q[3]+q[8]*SU.LOAD)*.3048
  if abs(hub+SU.EMPTY-.423-g_)>.01 or abs(g_+cg)>.01: bad.append(('ground height',round(hub-.423,3),round(g_,3),round(-cg,3)))
print('road level at rest: tyres',round(hub+SU.EMPTY-.423,3),'wheels',round((pt[0][3]+pt[0][8]*SU.LOAD)*.3048,3),'spawn',round(-cg,3))
# ---- every passenger area on the tablet must match a payload station, name for name
names=[l.split(',')[4].strip() for l in re.findall(r'(?m)^station_load\.\d+ *=(.*)$',fm)];nv=open(C+'/navigation_graph/navigation_graph_cargo.cfg').read()
secs=re.findall(r'\[MassSection\.\d+\]\nname = (.*)\nstationLoadName = (.*)\nmaxMass = (\d+)',nv);graph=re.search(r'massSections = (.*)',nv).group(1).split(', ')
if len(names)!=int(re.search(r'max_number_of_stations = (\d+)',fm).group(1)): bad.append(('station count',names))
bad+=[('tablet station',x) for x in secs if x[1] not in names or x[0] not in graph]+[('station not on tablet',x) for x in names if x not in [q[1] for q in secs]]
total=float(re.search(r'(?m)^empty_weight = ([\d.]+)',fm).group(1))+350+sum(int(x[2]) for x in secs);print('fully loaded',round(total/2.20462),'kg')
if len({x[2] for x in secs})!=1: bad.append(('uneven areas, MSFS loads them equally',secs))
if total>float(re.search(r'max_gross_weight = ([\d.]+)',fm).group(1)): bad.append(('overweight when full',total))
# ---- every outside light needs a circuit with the same type and number, or it never gets power
sy=open(C+'/config/systems.cfg').read();T={'1':'BEACON','2':'STROBE','3':'NAV','5':'LANDING','6':'TAXI','7':'RECOGNITION','8':'WING','9':'LOGO'}
for e_ in re.findall(r'EffectFile:(BUS_\w+)',sy):
  if not os.path.exists(f'{C}/effects/{e_}.fx'): bad.append(('light effect missing',e_))
for t,i in re.findall(r'(?m)^lightdef\.\d+ = Type:(\d+)#Index:(\d+)',sy):
  if t=='13': continue   # ambient lights have no circuit, they follow a dimmer
  c=[int(q or 1) for q in re.findall(rf'(?m)^circuit\.\d+ *= *Type:CIRCUIT_LIGHT_{T[t]}(?::(\d+))?\b',sy)]
  if int(i) not in c: bad.append(('light has no circuit',T[t],i,c))
# ---- a node with a glow script must hold only glowing materials: MSFS lights up everything on it
for x in('BUS_E200MMC','BUS_E200MMC_INT'):
  X=open(f'{C}/model/{x}.xml').read();lit={m_.group(1) for m_ in re.finditer(r'<Component ID="[^"]*" Node="([^"]+)">(.*?)</Component>',X,re.S) if 'Emissive_Code' in m_.group(2)}
  for f in sorted(os.listdir(C+'/model')):
    if re.fullmatch(x+r'_LOD\d\.gltf',f):
      g=json.load(open(C+'/model/'+f))
      bad+=[('whole part would glow',f,q['name']) for q in g['nodes'] if 'mesh' in q and q['name'] in lit and any('emissiveTexture' not in g['materials'][p['material']] for p in g['meshes'][q['mesh']]['primitives'])]
# ---- MSFS refuses a model if any node lacks a unique ID
for f in sorted(os.listdir(C+'/model')):
  if f.endswith('.gltf'):
    ids=[(n_.get('extensions',{}).get('ASOBO_unique_id') or {}).get('id') for n_ in json.load(open(C+'/model/'+f))['nodes']]
    if None in ids: bad.append(('node without ID',f,ids.count(None)))
    if len(ids)!=len(set(ids)): bad.append(('ID used twice',f))
# ---- MSFS ignores capitals in variable names, so two names that differ only in capitals are one and the same
names_={}
for x in('BUS_E200MMC','BUS_E200MMC_INT'):
  for v_ in re.findall(r'\((?:&gt;|>)?(L:(?:1:)?\w+)',open(f'{C}/model/{x}.xml').read()): names_.setdefault(v_.lower(),set()).add(v_)
bad+=[('same name in different capitals',sorted(v_)) for v_ in names_.values() if len(v_)>1]
# ---- the walkable shapes must be solid in every outside model, and nothing else may be
for f in('BUS_E200MMC_LOD0.gltf','BUS_E200MMC_LOD1.gltf','BUS_E200MMC_LOD2.gltf'):
  g=json.load(open(C+'/model/'+f));solid={q['name'] for q in g['nodes'] if 'mesh' in q and any('Collision' in g['materials'][p['material']].get('extensions',{}).get('ASOBO_tags',{}).get('tags',[]) for p in g['meshes'][q['mesh']]['primitives'])}
  if len(solid)!=24 or any(not n_.startswith('COL_') for n_ in solid): bad.append(('solid shapes',f,solid))
for f in('BUS_E200MMC_INT_LOD0.gltf','BUS_E200MMC_INT_LOD1.gltf'):
  g=json.load(open(C+'/model/'+f));solid={q['name'] for q in g['nodes'] if 'mesh' in q and any('Collision' in g['materials'][p['material']].get('extensions',{}).get('ASOBO_tags',{}).get('tags',[]) for p in g['meshes'][q['mesh']]['primitives'])}
  if solid!={'COL_floor_in','COL_entrance_in','COL_cab_in'}: bad.append(('solid floors in the cab model',f,solid))
# ---- the sound points must sit by the parts they belong to
def middle(f,name):
  g=json.load(open(C+'/model/'+f));par={c:i for i,q in enumerate(g['nodes']) for c in q.get('children',[])}
  def mat(i):
    q=g['nodes'][i];x,y,z,w=q.get('rotation',[0,0,0,1]);R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    M=np.eye(4);M[:3,:3]=R*np.array(q.get('scale',[1,1,1]));M[:3,3]=q.get('translation',[0,0,0]);return mat(par[i])@M if i in par else M
  i=next(i for i,q in enumerate(g['nodes']) if q['name']==name);q=g['nodes'][i];c=np.array([0,0,0,1.])
  if 'mesh' in q: a=g['accessors'][g['meshes'][q['mesh']]['primitives'][0]['attributes']['POSITION']];c[:3]=(np.array(a['min'])+a['max'])/2
  return (mat(i)@c)[:3]
for f,pt,part,far in(('BUS_E200MMC_LOD0.gltf','SND_ENGINE','ext_lights_tail_115',1.2),('BUS_E200MMC_LOD0.gltf','SND_REAR','ext_lights_fog_115',1.2),('BUS_E200MMC_INT_LOD0.gltf','SND_LEVER','handbrake',.5),('BUS_E200MMC_INT_LOD0.gltf','SND_DASH','dashboard_switch_lights',.7),('BUS_E200MMC_INT_LOD0.gltf','SND_DOOR','door_light_glow_0',1.3)):
  d_=float(np.linalg.norm(middle(f,pt)-middle(f,part)))
  if d_>far: bad.append(('sound point in the wrong place',pt,round(d_,2)))
# ---- sounds: files present in the right format, each slot used once, each trigger set by the bus
import wave
q=ET.parse(C+'/sound/sound.xml').getroot();slots=[e.get('WwiseEvent') for e in q.iter('Sound')];code=open(C+'/model/BUS_E200MMC.xml').read()
if len(slots)!=len(set(slots)): bad.append(('sound slot used twice',))
for e in q.iter('Sound'):
  h=wave.open(f"{C}/sound/{e.get('FileName')}.wav")
  if (h.getsampwidth(),h.getframerate(),h.getnchannels())!=(2,44100,1): bad.append(('sound format',e.get('FileName')))
  if f"(&gt;L:{e.get('LocalVar')}, " not in code: bad.append(('sound never triggered',e.get('LocalVar')))
  if not re.fullmatch(r'custom_(\w+_)?sound_(0[1-9]|1[0-2])',e.get('WwiseEvent')): bad.append(('sound slot',e.get('WwiseEvent')))
  for k in e:
    v=[float(p.get('SimValue')) for p in k.iter('Point')]
    if v!=sorted(v): bad.append(('sound curve order',e.get('FileName')))
for e in q.iter('Sound'):
  for x_ in('BUS_E200MMC_LOD0','BUS_E200MMC_INT_LOD0'):
    if e.get('NodeName') not in {n_['name'] for n_ in json.load(open(f'{C}/model/{x_}.gltf'))['nodes']}: bad.append(('sound place',x_,e.get('NodeName')))
print('sounds',len(slots))
print('xml files',n,'scripts run',scripts,'problems',len(bad));[print(' ',b) for b in bad[:30]]
sys.exit(bool(bad))
