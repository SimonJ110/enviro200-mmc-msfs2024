"""Stage 1: rebuilds the OMSI bus as a Blender scene with moving parts. Needs bpy 5.2 and Pillow."""
import bpy,sys,os,math,struct,collections,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths
from mathutils import Matrix,Vector
R=paths.VEHICLE; MD=R+"Model/"; OUT=paths.STAGE1
os.makedirs(OUT+"textures",exist_ok=True)
FRAMES=100
def load(p):
  b=open(p,'rb').read();o=3;V=T=[];M=[];X=None
  while o<len(b):
    s=b[o];o+=1
    if s==0x17:
      n,=struct.unpack_from('<H',b,o);o+=2;V=[struct.unpack_from('<8f',b,o+32*i) for i in range(n)];o+=32*n
    elif s==0x49:
      n,=struct.unpack_from('<H',b,o);o+=2;T=[struct.unpack_from('<4H',b,o+8*i) for i in range(n)];o+=8*n
    elif s==0x26:
      n,=struct.unpack_from('<H',b,o);o+=2
      for _ in range(n):
        d=struct.unpack_from('<11f',b,o);o+=44;l=b[o];M.append((d,b[o+1:o+1+l].decode('latin1')));o+=1+l
    elif s==0x79: X=struct.unpack_from('<16f',b,o);o+=64
    else: raise ValueError(p)
  return V,T,M,X
# ---- cfg parse
L=[l.strip() for l in open(MD+'e200mmc_115.cfg',encoding='latin1')]
meshes=[];cur=None;mat=None;an=None;alt=False;vp=0;lights=[]
i=0
def fl(s): return float(s.replace(',','.'))
while i<len(L):
  l=L[i]
  if l=='[mesh]':
    cur=dict(file=L[i+1],vis=None,anims=[],mats={},vp=0,mouse=None);meshes.append(cur);mat=None;an=None;alt=False
  elif cur is not None:
    if l=='[viewpoint]': cur['vp']=int(L[i+1])
    elif l=='[visible]': cur['vis']=(L[i+1],L[i+2])
    elif l=='[mouseevent]': cur['mouse']=L[i+1]
    elif l in('[matl]','[matl_change]'):
      key=(L[i+1].lower(),int(L[i+2]));mat=cur['mats'].setdefault(key,{});alt=False
      if l=='[matl_change]': mat['var']=L[i+3]
    elif l=='[matl_item]': alt=True
    elif l=='[matl_alpha]' and mat is not None and not alt: mat['alpha']=int(L[i+1])
    elif l=='[matl_envmap]' and mat is not None and not alt: mat['env']=fl(L[i+2])
    elif l in('[matl_lightmap]','[matl_nightmap]') and mat is not None: mat.setdefault('emis',L[i+1])
    elif l=='[matl_transmap]' and mat is not None and not alt: mat['trans']=L[i+1]
    elif l=='[newanim]': an=[];cur['anims'].append(an)
    elif an is not None and l=='origin_trans': an.append(('t',tuple(fl(x) for x in L[i+1:i+4])))
    elif an is not None and l=='origin_from_mesh': an.append(('m',))
    elif an is not None and l.startswith('origin_rot_'): an.append(('r'+l[-1],fl(L[i+1])))
    elif an is not None and l in('anim_rot','anim_trans'): an.append((l,L[i+1],fl(L[i+2])))
  if l in('[light_enh_2]','[spotlight]'): lights.append((l,L[i+1:i+23]))
  i+=1
# ---- blender
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;S.frame_start=0;S.frame_end=FRAMES;S.render.fps=24
cols={}
def col(n):
  if n not in cols: cols[n]=bpy.data.collections.new(n);S.collection.children.link(cols[n])
  return cols[n]
tex={}
for d in (R+'Texture',R+'Texture/ticketer',paths.OMSI+'/Texture'):
  for f in os.listdir(d): tex.setdefault(f.lower(),os.path.join(d,f))
missing=collections.Counter();imgs={}
def img(n):
  k=os.path.basename(n.replace('\\','/')).lower()
  if k in imgs: return imgs[k]
  p=tex.get(k) or next((tex[os.path.splitext(k)[0]+e] for e in('.png','.dds','.tga','.bmp') if os.path.splitext(k)[0]+e in tex),None)
  if not p: missing[k]+=1;imgs[k]=None;return None
  from PIL import Image
  dst=OUT+'textures/'+os.path.splitext(k)[0]+'.png'
  q=Image.open(p)
  if q.mode not in('RGB','RGBA'): q=q.convert('RGBA' if 'A' in q.mode or 'transparency' in q.info else 'RGB')
  q.save(dst);im=bpy.data.images.load(dst)
  imgs[k]=im;return im
DROP={'regen.tga','dirtmap.png','wischwasser.tga','shadow.tga'}
mats={}
def material(t,d,p):
  t=t.lower();mir=t.startswith('reflexion')
  key=(t,p.get('alpha',0),p.get('env'),p.get('emis'),p.get('var'),p.get('trans'),tuple(round(x,2) for x in d[:4]))
  if key in mats: return mats[key]
  m=bpy.data.materials.new(('MIRROR_MAT_'+t[9] if mir else os.path.splitext(os.path.basename(t.replace('\\','/')))[0]+('_'+p['var'] if p.get('var') else '')) or 'plain')
  mats[key]=m
  try: m.use_nodes=True
  except Exception: pass
  N=m.node_tree.nodes;K=m.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
  if mir:
    b.inputs['Base Color'].default_value=(.9,.9,.9,1);b.inputs['Metallic'].default_value=1;b.inputs['Roughness'].default_value=.02;return m
  b.inputs['Base Color'].default_value=(*d[:3],1)
  env=p.get('env') or 0;b.inputs['Roughness'].default_value=max(.12,.6-env*1.5)
  if env>=.6: b.inputs['Metallic'].default_value=.9
  im=img(t) if t else None
  if im:
    n=N.new('ShaderNodeTexImage');n.image=im;n.location=(-500,200);K.new(n.outputs[0],b.inputs['Base Color'])
    if p.get('alpha') and not p.get('trans'): K.new(n.outputs[1],b.inputs['Alpha'])
  if p.get('alpha')==2: m.surface_render_method='BLENDED'
  if p.get('trans') and img(p['trans']) and p.get('alpha'):
    n=N.new('ShaderNodeTexImage');n.image=img(p['trans']);n.location=(-500,-100);K.new(n.outputs[1],b.inputs['Alpha'])
  if p.get('emis') and img(p['emis']):
    n=N.new('ShaderNodeTexImage');n.image=img(p['emis']);n.location=(-500,-400);K.new(n.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=0
    m['omsi_light_var']=p.get('var','')
  return m
FLIP=Matrix.Rotation(math.pi,4,'Z')      # OMSI faces +Y; MSFS convention in Blender is -Y
def frame(an,X):
  M=Matrix.Identity(4)
  for a in an:
    if a[0]=='t': M=M@Matrix.Translation(a[1])
    elif a[0]=='m':   # the mesh's own matrix: position AND tilt. Rows are its axes, with OMSI's y and z swapped for Blender
      ax=[Vector((X[k],X[k+2],X[k+1])).normalized() for k in(0,8,4)]
      R3=Matrix((ax[0],ax[1],ax[2])).transposed()
      M=M@Matrix.Translation((X[12],X[14],X[13]))@R3.to_4x4()
    elif a[0][0]=='r' : M=M@Matrix.Rotation(-math.radians(a[1]),4,a[0][1].upper())   # OMSI angles are left-handed
  return M
NAME={'door_0':'door_front','door_1':'door_rear','Wheel_Rotation_0_L':'wheel_front_left','Wheel_Rotation_0_R':'wheel_front_right','Wheel_Rotation_1_L':'wheel_rear_left','Wheel_Rotation_1_R':'wheel_rear_right','Axle_Steering_0_L':'steering_left','Axle_Steering_0_R':'steering_right','door_rampe_1_anim':'wheelchair_ramp','wiperpos_left':'wiper_left','wiperpos_right':'wiper_right'}
rig={}
def bone(chain,X):   # chain is innermost-first
  if not chain: return None
  key=repr([(a,(tuple(round(v,4) for v in X) if any(s[0]=='m' for s in a) else 0)) for a in chain])
  if key in rig: return rig[key]
  par=bone(chain[1:],X);an=chain[0];act=next((a for a in an if a[0].startswith('anim')),None)
  F=FLIP@frame(an,X)
  e=bpy.data.objects.new('piv_'+(NAME.get(act[1],act[1]) if act else 'static'),None);e.empty_display_size=.08;col('Pivots').objects.link(e)
  rig[key]=e;e['_w']=[v for r in F for v in r]
  if par:
    e.parent=par;P=Matrix([par['_w'][i*4:i*4+4] for i in range(4)]);loc=P.inverted()@F
  else: loc=F
  e.rotation_mode='XYZ'
  # delta_* hold the rest pose, so the animated channels stay clean
  h=bpy.data.objects.new(e.name.replace('piv_','rest_'),None);h.empty_display_size=.03;col('Pivots').objects.link(h);h.parent=par;h.matrix_local=loc;e.parent=h
  if act: e['omsi_var']=act[1];e['omsi_factor']=act[2];e['omsi_kind']=act[0]
  if act and act[1] in NAME:
    v=NAME[act[1]];f=act[2]
    def keys(vals):
      for fr,x in vals:
        if act[0]=='anim_rot': e.rotation_euler=(-math.radians(x),0,0);e.keyframe_insert('rotation_euler',frame=fr)
        else: e.location=(x,0,0);e.keyframe_insert('location',frame=fr)
    if v.startswith('wheel_') and v!='wheelchair_ramp': keys([(0,0),(25,90),(50,180),(75,270),(100,360)])
    elif v.startswith('steering'): keys([(0,-.75*f),(50,0),(100,.75*f)])
    elif v=='wheelchair_ramp': keys([(0,0),(100,175*f)])
    else: keys([(fr,f*fr/100) for fr in range(0,101,10)])
    e.animation_data.action.name=v+'_act'
    a=e.animation_data.action
    for lay in a.layers:
      for st in lay.strips:
        for bag in st.channelbags:
          for fc in bag.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    t=e.animation_data.nla_tracks.new();t.name=v;s=t.strips.new(v,0,a);t.mute=True;e.animation_data.action=None
    e.rotation_euler=(0,0,0);e.location=(0,0,0)
  return e
stat=collections.Counter()
for c in meshes:
  f=c['file'].lower()
  if '_dirt' in f or 'shadow' in f or 'regen' in f: stat['skipped overlay']+=1;continue
  if c['vp']==4: stat['skipped AI']+=1;continue
  V,T,M,X=load(next(MD+x for x in os.listdir(MD) if x.lower()==f))
  cnt=collections.Counter();ms=[];keep=[]
  for d,t in M:
    k=(t.lower(),cnt[t.lower()]);cnt[t.lower()]+=1;ms.append((d,t,c['mats'].get(k,{})));keep.append(t.lower() not in DROP)
  T2=[t for t in T if t[3]>=len(keep) or keep[t[3]]]
  if not T2: stat['skipped overlay']+=1;continue
  name=os.path.splitext(f)[0]
  ch=[a for a in c['anims'] if any(s[0].startswith('anim') for s in a)]
  E=bone(ch,X)
  W=Matrix([E['_w'][i*4:i*4+4] for i in range(4)]) if E else FLIP@Matrix.Translation((X[12],X[14],X[13]))
  I=W.inverted()@FLIP
  vs=[I@Vector((v[0],v[2],v[1])) for v in V];ns=[(I.to_3x3()@Vector((v[3],v[5],v[4]))).normalized() for v in V]
  g=0
  for t in T2[:400]:
    n=(vs[t[1]]-vs[t[0]]).cross(vs[t[2]]-vs[t[0]]);g+=1 if n.dot(ns[t[0]])>0 else -1
  od=(0,1,2) if g>=0 else (0,2,1);stat['winding '+str(od)]+=1
  fs=[];fi=[]
  for t in T2:
    q=[t[k] for k in od]
    if len(set(q))==3: fs.append(q);fi.append(t[3])
  me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs)
  uv=me.uv_layers.new(name='UVMap');li=[v for q in fs for v in q]
  uv.data.foreach_set('uv',[x for v in li for x in (V[v][6],1-V[v][7])])
  me.polygons.foreach_set('material_index',fi);me.polygons.foreach_set('use_smooth',[True]*len(fs))
  me.normals_split_custom_set([ns[v] for v in li])
  for d,t,p in ms: me.materials.append(material(t,d,p))
  o=bpy.data.objects.new(name,me)
  vis=c['vis'];
  if vis and vis[0].startswith('vis_') : grp='Bus' if vis[1]=='0' else 'Options'
  elif vis and vis[0] not in('door_1_closed','cp_lenkrad_visible'): grp='States'
  else: grp='Bus'
  if grp=='Bus': grp={1:'Bus exterior',2:'Bus interior'}.get(c['vp'],'Bus shared')
  else: grp={'Options':'Optional parts','States':'Screens and switchable states'}[grp]
  if name.startswith('mirror_glass') and grp.startswith('Bus'): grp='Mirrors'
  col(grp).objects.link(o)
  if vis: o['omsi_visible_when']=f'{vis[0]}={vis[1]}'
  if c['mouse']: o['omsi_click']=c['mouse']
  if E: o.parent=E
  else: o.matrix_world=W
  stat[grp]+=1;stat['tris '+grp]+=len(fs)
for k,v in lights:
  if v[0]=='pos_x': continue
  if k=='[spotlight]': 
    print('SPOT',v[:14]);n=[fl(x) for x in v[:6]];r=(1,1,1);var='headlight'
  else:
    n=[fl(x) for x in v[:6]];r=[fl(x)/255 for x in v[11:14]];var=v[17]
  ld=bpy.data.lights.new('light_'+var,'SPOT');ld.color=r;ld.energy=0;ld.spot_size=math.radians(70 if k=='[spotlight]' else 120)
  o=bpy.data.objects.new('light_'+var,ld);o['omsi_var']=var;D=Vector(n[3:6])
  if D.length<.01:D=Vector((0,0,-1))
  o.matrix_world=FLIP@(Matrix.Translation(n[:3])@D.to_track_quat('-Z','Y').to_matrix().to_4x4());col('Lights').objects.link(o);stat['light '+var]+=1
for n in('Optional parts','Screens and switchable states'):
  if n in cols: cols[n].hide_render=True;cols[n].hide_viewport=True
for o in bpy.data.objects:
  if '_w' in o: del o['_w']
bpy.ops.wm.save_as_mainfile(filepath=paths.STAGE1_BLEND,relative_remap=True,compress=True)
print(json.dumps(stat,indent=0));print('missing',dict(missing));print('materials',len(bpy.data.materials),'images',len(bpy.data.images))
