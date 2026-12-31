"""Stage 2: converts materials to MSFS 2024 types and exports the interior and exterior models with the SDK plugin.

The list of selectable destinations is in destinations.py."""
import sys,bpy,os,json,re,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths
from destinations import DESTINATIONS
sys.path[:0]=[paths.SDK_BLENDER+'/addons',paths.SDK_BLENDER+'/modules']
import addon_utils; from PIL import Image,ImageDraw,ImageFont
bpy.ops.wm.open_mainfile(filepath=paths.STAGE1_BLEND)
addon_utils.enable('io_scene_gltf2',default_set=True);addon_utils.enable('io_scene_gltf2_msfs_2024',default_set=True)
SRC=paths.STAGE1+'textures/';OUT=paths.STAGE2;TX=OUT+'texture/'
for d in('texture','model'): os.makedirs(OUT+d,exist_ok=True)
C=bpy.data.collections;D=bpy.data.objects
# ---- keep / drop
STATES={'ext_lights_brake_115','ext_lights_indicator_left_rear_115','ext_lights_indicator_right_rear_115','dashboard_display','dashboard_button_15-nocabfan','dashboard_button_16-noaircon'}
C['Screens and switchable states'].hide_viewport=False
for n in STATES:
  o=D[n];[c.objects.unlink(o) for c in list(o.users_collection)];C['Bus shared'].objects.link(o)
for c in('Screens and switchable states','Optional parts','Lights'):
  for o in list(C[c].objects): bpy.data.objects.remove(o,do_unlink=True)
for o in list(D):
  if o.type=='MESH' and (o.name.startswith('panel_ibis') or o.name=='ticketer_ticket' or o.name.startswith('cash_') and o.name!='cash_tray2'): bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
# ---- interior or exterior
EXT=re.compile(r'^(body_|chassis|ext_|fuel_|door_[01]_(115|pole|window_ext)|hopper_|ns_mirror_arm|registration|vollmatrix|matrix_led|wheel_|windows_ext|windscreen_ext|wiper_|cab_window_(ext|frame)|ramp)')
kind={o.name:('mirror' if o.name.startswith('mirror_glass') else 'ext' if EXT.match(o.name) else 'int') for o in D if o.type=='MESH'}
# ---- displays: one amber LED atlas, one switchable node per destination
FONTS=[os.environ.get('BUS_FONT',''),'/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf','C:/Windows/Fonts/arialbd.ttf']
FONT=next(p for p in FONTS if p and os.path.exists(p))
W,H,CW,CH,TW,K=1024,512,256,32,200,4          # logical LEDs; each cell is 200 wide for the name, 56 for the number
lo=Image.new('L',(W,H),0)
def put(txt,box):
  if not txt: return
  s=30
  while 1:
    g=ImageFont.truetype(FONT,s);a,b,c,d=g.getbbox(txt)
    if c-a<=box[2]-box[0]-4 and d-b<=box[3]-box[1]-4 or s<8: break
    s-=1
  dr=ImageDraw.Draw(lo);dr.fontmode='1';dr.text(((box[0]+box[2]-(c-a))//2-a,(box[1]+box[3]-(d-b))//2-b),txt,255,font=g)
def cell(i): return (i//16)*CW,(i%16)*CH
for i,(name,num) in enumerate(DESTINATIONS):
  x,y=cell(i);put(name,(x,y,x+TW,y+CH));put(num,(x+TW,y,x+CW,y+CH))
em=Image.new('RGB',(W*K,H*K),(0,0,0));dr=ImageDraw.Draw(em);px=lo.load()
for y in range(H):
  for x in range(W):
    if px[x,y]>127: dr.ellipse((x*K,y*K,x*K+K-1,y*K+K-1),fill=(255,140,20))
em.save(TX+'bus_destination_lit.png');Image.new('RGB',(64,64),(5,5,5)).save(TX+'bus_destination.png')
o=D['vollmatrix_text_115'];me=o.data
import bmesh
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[q for q in bm.faces if q.material_index!=0],context='FACES');bm.to_mesh(me);bm.free()
dm=bpy.data.materials.new('bus_destination');dm['dest']=1
base=[(tuple(u.uv)) for u in me.uv_layers[0].data];area=[None]*len(me.polygons)
for f in me.polygons:
  c=[base[l] for l in f.loop_indices];u=sum(q[0] for q in c)/len(c);v=sum(q[1] for q in c)/len(c)
  area[f.index]='front' if v>.5 else 'num' if u<.22 else 'side'
R0={'front':(0,.9,.504,1),'num':(0,.196,0,.5),'side':(.235,.898,0,.5)}
for i in range(len(DESTINATIONS)):
  m2=me.copy();m2.materials.clear();m2.materials.append(dm);x,y=cell(i)
  for f in m2.polygons:
    u0,u1,v0,v1=R0[area[f.index]];n=area[f.index]=='num';a0=x+(TW if n else 0);a1=a0+(CW-TW if n else TW)
    for l in f.loop_indices:
      u,v=base[l];uu=(u-u0)/(u1-u0);vv=(v-v0)/(v1-v0)
      m2.uv_layers[0].data[l].uv=((a0+uu*(a1-a0))/W,1-(y+(1-vv)*CH)/H)
  q=bpy.data.objects.new(f'dest_{i:02d}',m2);o.users_collection[0].objects.link(q);q.matrix_world=o.matrix_world;kind[q.name]='ext'
del kind[o.name];bpy.data.objects.remove(o,do_unlink=True)
# ---- mirrors: one node and one material per mirror
bpy.ops.object.select_all(action='DESELECT')
for n in('mirror_glass',):
  D[n].select_set(True);bpy.context.view_layer.objects.active=D[n]
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.separate(type='MATERIAL');bpy.ops.object.mode_set(mode='OBJECT')
MIR={'MIRROR_MAT_0':('MIRROR_1_NODE','MIRROR_MAT_1'),'MIRROR_MAT_1':('MIRROR_2_NODE','MIRROR_MAT_2'),'MIRROR_MAT_2':('MIRROR_3_NODE','MIRROR_MAT_3')}
todo=[(o,o.data.materials[o.data.polygons[0].material_index].name) for o in D if o.type=='MESH' and o.name.startswith('mirror_glass')]
for o,mn in todo:
  for m in o.data.materials: 
    if m: m.name='TMP_'+mn if m.name==mn else m.name
for o,mn in todo:
  mt=bpy.data.materials['TMP_'+mn];old=bpy.data.materials.get(MIR[mn][1])
  if old and old is not mt: old.name='UNUSED_mirror'
  o.data.materials.clear();o.data.materials.append(mt);kind.pop(o.name,None);o.name,mt.name=MIR[mn];kind[o.name]='mirror'
# ---- textures: power-of-two, separate alpha merged in
cache={}
def pot(n):
  p=64
  while p<n*.75 and p<4096: p*=2
  return p
def tex(img,alpha=None):
  if img is None: return None
  k=(img.name,alpha.name if alpha else None)
  if k in cache: return cache[k]
  src=lambda i:Image.open(SRC+os.path.basename(i.filepath.replace('\\','/')))
  q=src(img);nm=os.path.splitext(os.path.basename(img.filepath.replace('\\','/')))[0].replace(' ','_').lower()
  if alpha and alpha!=img:
    a=src(alpha).convert('RGBA').getchannel('A').resize(q.size);q=q.convert('RGB');q.putalpha(a);nm+='_a'
  s=(pot(q.width),pot(q.height));q=q.resize(s,Image.LANCZOS) if q.size!=s else q
  p=TX+nm+'.png';q.save(p);cache[k]=i=bpy.data.images.load(p);return i
used={m for o in D if o.type=='MESH' for m in o.data.materials if m}
stat=collections.Counter()
def setp(m,**k):
  for a,v in k.items(): setattr(m,'msfs_'+a,v)
for m in sorted(used,key=lambda m:m.name):
  if m.get('dest'):
    i=bpy.data.images.load(TX+'bus_destination.png');setp(m,material_type='msfs_standard',base_color_texture=i,emissive_texture=bpy.data.images.load(TX+'bus_destination_lit.png'),emissive_factor=(1,1,1),emissive_scale=2,roughness_factor=.5,metallic_factor=0);continue
  b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');src=lambda s:(b.inputs[s].links[0].from_node.image if b.inputs[s].links and b.inputs[s].links[0].from_node.type=='TEX_IMAGE' else None)
  bc,al,ec=src('Base Color'),src('Alpha'),src('Emission Color');col=tuple(b.inputs['Base Color'].default_value);ro=b.inputs['Roughness'].default_value;mt=b.inputs['Metallic'].default_value
  blend=m.surface_render_method=='BLENDED';glass=bool(re.match('windows|mmc200_115_windows|as_glass',m.name))
  if m.name.startswith('MIRROR_MAT'):
    setp(m,material_type='msfs_standard',base_color_factor=(.9,.9,.9,1),metallic_factor=1,roughness_factor=0);stat['mirror']+=1;continue
  t=tex(bc,al if al is not bc else None)
  setp(m,material_type='msfs_standard')
  if t: setp(m,base_color_texture=t)
  setp(m,base_color_factor=(1,1,1,1) if t else col,roughness_factor=.05 if glass else ro,metallic_factor=mt,alpha_mode='BLEND' if al and (blend or glass) else 'MASK' if al else 'OPAQUE')
  if m.name.startswith('mmc200_115_windows'): setp(m,draw_order_offset=1); stat['glass upper layer']+=1   # repaint layer always drawn over the base glass
  if m.name.startswith('stickers') : setp(m,draw_order_offset=2)
  if m.name.startswith('dashboard_display') and 'symbols' not in m.name: setp(m,base_color_factor=(.01,.01,.012,1),roughness_factor=.2)   # OMSI draws this screen by script; show it switched off
  if ec: setp(m,emissive_texture=tex(ec),emissive_factor=(1,1,1),emissive_scale=1);stat['emissive']+=1
  stat[m.msfs_alpha_mode]+=1
# ---- dashboard dials (angles from the OMSI cockpit file: 243 degrees at 129 km/h and at 3000 rpm)
import math
for n,an_ in(('dashboard_needle_speed','needle_speed'),('dashboard_needle_revs','needle_revs')):
  e=D[n].parent;f=e['omsi_factor']
  for fr in range(0,101,10): e.rotation_euler=(-math.radians(243*f*fr/100),0,0);e.keyframe_insert('rotation_euler',frame=fr)
  act=e.animation_data.action
  for fc in act.layers[0].strips[0].channelbags[0].fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  t=e.animation_data.nla_tracks.new();t.name=an_;t.strips.new(an_,0,act);e.animation_data.action=None;e.rotation_euler=(0,0,0)
# ---- cab controls that turn: OMSI's own angle for each, 0-100% of the movement
for n,an_ in(('dashboard_switch_lights','light_knob'),('dashboard_button_5','switch_cab_light'),('dashboard_button_7','switch_lower_saloon'),('dashboard_button_8','switch_upper_saloon'),('handbrake','parking_brake_lever')):
  e=D[n].parent;f=e['omsi_factor']
  for fr in range(0,101,10): e.rotation_euler=(-math.radians(f*fr/100),0,0);e.keyframe_insert('rotation_euler',frame=fr)
  act=e.animation_data.action
  for fc in act.layers[0].strips[0].channelbags[0].fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  t=e.animation_data.nla_tracks.new();t.name=an_;t.strips.new(an_,0,act);e.animation_data.action=None;e.rotation_euler=(0,0,0)
# ---- the light knob also pulls out for the rear fog light: a second pivot above the turning one, sliding along its axis
kn=D['dashboard_switch_lights'].parent;pull=bpy.data.objects.new('piv_light_knob_pull',None);C['Bus shared'].objects.link(pull)
bpy.context.view_layer.update();mw=kn.matrix_world.copy();pull.matrix_world=mw;pull.parent=kn.parent
bpy.context.view_layer.update();kn.parent=pull;kn.matrix_parent_inverse=mw.inverted();bpy.context.view_layer.update()
assert (kn.matrix_world.translation-mw.translation).length<1e-5
base=pull.location.copy();out=mw.to_3x3().col[0].normalized()
for fr,d in((0,0),(100,.007)): pull.location=base+out*d;pull.keyframe_insert('location',frame=fr)
act=pull.animation_data.action
for fc in act.layers[0].strips[0].channelbags[0].fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
t=pull.animation_data.nla_tracks.new();t.name='light_knob_pull';t.strips.new('light_knob_pull',0,act);pull.animation_data.action=None;pull.location=base
# ---- air tank dials: 0-100% of the movement is 0-10 bar
for n,an_ in(('dashboard_needle_air1','needle_air1'),('dashboard_needle_air2','needle_air2')):
  e=D[n].parent;f=e['omsi_factor']
  for fr in range(0,101,10): e.rotation_euler=(-math.radians(f*1e6*fr/100),0,0);e.keyframe_insert('rotation_euler',frame=fr)
  act=e.animation_data.action
  for fc in act.layers[0].strips[0].channelbags[0].fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  t=e.animation_data.nla_tracks.new();t.name=an_;t.strips.new(an_,0,act);e.animation_data.action=None;e.rotation_euler=(0,0,0)
# ---- suspension: wheels move with the spring compression MSFS reports (0-100% of travel)
import suspension as SU
for var,an_ in(('Axle_Suspension_0_L','susp_front_left'),('Axle_Suspension_0_R','susp_front_right'),('Axle_Suspension_1_L','susp_rear_left'),('Axle_Suspension_1_R','susp_rear_right')):
  e=next(o for o in D if o.get('omsi_var')==var)
  for fr,up in((0,SU.WHEEL_EXTENDED),(100,SU.WHEEL_COMPRESSED)): e.location=(-up,0,0);e.keyframe_insert('location',frame=fr)   # local X points down
  act=e.animation_data.action
  for fc in act.layers[0].strips[0].channelbags[0].fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  t=e.animation_data.nla_tracks.new();t.name=an_;t.strips.new(an_,0,act);e.animation_data.action=None
# ---- front lamps: OMSI draws these as light flares with no geometry, so each gets a glowing lens just in front of the glass.
# Positions and colours are from e200mmc_115.cfg. Forward is -Y and the bus's right is -X here.
def lens(name,var,x,y,z,r,rgb,scale,down=False):
  n=24;v=[(-x,-y,z)];f=[]
  for ring in range(1,4):
    for i in range(n): a=2*math.pi*i/n;v.append((-x+r*ring/3*math.cos(a),-y,z+r*ring/3*math.sin(a)))
  for i in range(n):
    j=(i+1)%n;f.append((0,1+i,1+j))
    for k in range(2): a,b=1+k*n,1+(k+1)*n;f+=[(a+i,b+i,b+j),(a+i,b+j,a+j)]
  me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);uv=me.uv_layers.new(name='UVMap')
  for l in me.loops: c=me.vertices[l.vertex_index].co;uv.data[l.index].uv=(.5+(c.x+x)/r*.49,.5+(c.z-z)/r*.49)
  mt=bpy.data.materials.get('lamp_'+var)
  if not mt:
    img=Image.new('RGB',(64,64))
    for a in range(64):
      for b in range(64): q=min(1,math.hypot(a-31.5,b-31.5)/31.5);img.putpixel((a,b),tuple(round(c*(1-.45*q*q)) for c in rgb))
    img.save(TX+f'lamp_{var}.png');t=bpy.data.images.load(TX+f'lamp_{var}.png')
    mt=bpy.data.materials.new('lamp_'+var);mt.use_nodes=True;mt['omsi_light_var']=var;used.add(mt)
    setp(mt,material_type='msfs_standard',base_color_factor=(.02,.02,.02,1),emissive_texture=t,emissive_factor=(1,1,1),emissive_scale=scale,roughness_factor=.4,metallic_factor=0)
  if down:   # ceiling lamp: turn the disc to face the floor
    for q in me.vertices: q.co=(q.co.x,-y+(q.co.z-z),z)
    me.flip_normals()
    if me.polygons[0].normal.z>0: me.flip_normals()
  me.materials.append(mt);o=bpy.data.objects.new(name,me);C['Bus shared'].objects.link(o);kind[name]='int' if down else 'ext'
for i,(x,y,z) in enumerate(((.619543,4.18102,2.71879),(.069492,4.47553,2.38076))): lens(f'cab_light_glow_{i}','cab_lamp',x,y,z-.004,.03,(240,240,255),3,True)
for i,(x,y,z) in enumerate(((-.96748,4.41794,2.46068),(-.96748,3.76061,2.46068),(-.593611,3.39055,2.57697))): lens(f'door_light_glow_{i}','door_lamp',x,y,z-.004,.03,(240,240,255),3,True)
for side,sg in(('left',-1),('right',1)):
  lens('ext_lights_front_dipped_'+side,'front_dipped',sg*1.0754,5.194,.984,.043,(224,251,255),5)
  lens('ext_lights_front_side_'+side,'front_side',sg*1.0754,5.1935,.984,.043,(239,199,140),1)
  lens('ext_lights_front_main_'+side,'front_main',sg*.853,5.236,.8245,.043,(215,215,255),5)
  lens('ext_lights_front_marker_'+side,'front_marker',sg*.989,4.946,2.892,.016,(236,239,255),2)
  lens('ext_lights_front_indicator_'+side,'lights_blinker_'+side[0],sg*.9667,5.213,.9029,.043,(255,60,0),4)
# ---- nodes: clean names, join plain scenery parts
for o in D:
  if o.animation_data:
    for t in o.animation_data.nla_tracks: t.mute=False
sw=D['steering_wheel'].parent
for t in sw.animation_data.nla_tracks: t.name='steering_wheel'
KEEP=re.compile('dest_|MIRROR|ticketer|eric|light|lamp|indicator|button|display|needle|mirror|vollmatrix|gear_sel|lever|stalk|switch|handbrake|stopping|badge')
for k in('ext','int'):
  L=[o for o in D if o.type=='MESH' and kind[o.name]==k and not o.parent and 'omsi_click' not in o and not KEEP.search(o.name)]
  bpy.ops.object.select_all(action='DESELECT')
  for o in L: o.select_set(True)
  bpy.context.view_layer.objects.active=L[0]
  if len({o.data for o in L})<len(L):
    for o in L: o.data=o.data.copy()
  bpy.ops.object.join();j=bpy.context.object;j.name='bus_body' if k=='ext' else 'bus_interior';kind[j.name]=k;stat['joined '+k]=len(L)
for o in D:
  if o.type=='MESH':
    n=re.sub(r'[^A-Za-z0-9_]','_',o.name)
    if n!=o.name: kd=kind[o.name];o.name=n;kind[o.name]=kd
# ---- MSFS applies a glow to every material on a node, lit or not, so faces that light up get a node of their own
import bmesh
for o in [o for o in D if o.type=='MESH']:
  lit={i for i,m in enumerate(o.data.materials) if m and m.msfs_emissive_texture};use={f.material_index for f in o.data.polygons}
  if not use&lit or not use-lit: continue
  q=o.copy();q.data=o.data.copy();q.name=o.name+'_lit';o.data=o.data.copy();kind[q.name]=kind[o.name]
  for c in o.users_collection: c.objects.link(q)
  for x,keep in((q,True),(o,False)):
    b=bmesh.new();b.from_mesh(x.data);bmesh.ops.delete(b,geom=[f for f in b.faces if (f.material_index in lit)!=keep],context='FACES');b.to_mesh(x.data);b.free()
  stat['split lit faces']+=1
# ---- which lamps each node carries, used to write the light behaviours
info={}
for o in D:
  if o.type=='MESH':
    used_=sorted({f.material_index for f in o.data.polygons});v=[o.data.materials[i].get('omsi_light_var') for i in used_ if o.data.materials[i] and o.data.materials[i].msfs_emissive_texture]
    if v: info[o.name]=dict(model='ext' if kind[o.name]=='ext' else 'int',vars=v)
json.dump(info,open(OUT+'lamps.json','w'),indent=1)
json.dump(sorted({os.path.basename(m.msfs_emissive_texture.filepath.replace('\\','/')) for m in used if m.msfs_emissive_texture}),open(OUT+'emissive.json','w'))
# ---- export
from io_scene_gltf2_msfs_2024.io.exp import export_settings
from io_scene_gltf2_msfs_2024.io.exp.gltf_hooks import Export
export_settings.init_setting_presets(bpy.context.scene);st=bpy.context.scene.msfs_multi_exporter_settings_presets[0];st.enable_msfs_extension=True;Export.msfs_export_settings=st
def anc(o):
  while o.parent: o=o.parent;yield o
def export(fn,sel,ratio=1,mn=0):
  bpy.ops.object.select_all(action='DESELECT');mods=[];n=0
  for o in sel:
    if ratio<1 and len(o.data.polygons)<mn and not o.name.startswith('dest_') and not o.name.endswith('_lit'): continue
    o.select_set(True)
    for a in anc(o): a.select_set(True)
    if ratio<1 and len(o.data.polygons)>150: q=o.modifiers.new('lod','DECIMATE');q.ratio=ratio;mods.append((o,q))
  bpy.ops.export_scene.gltf(filepath=OUT+'model/'+fn+'.gltf',export_format='GLTF_SEPARATE',export_keep_originals=True,use_selection=True,use_visible=False,export_apply=True,export_yup=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_frame_step=2,export_optimize_animation_size=False,export_rest_position_armature=True,export_attributes=False,export_extras=False,export_vertex_color='NONE',export_import_convert_lighting_mode='SPEC')
  for o,q in mods:o.modifiers.remove(q)
bpy.ops.wm.save_as_mainfile(filepath=OUT+'Enviro200MMC_stage2.blend',compress=True)
E_=[o for o in D if o.type=='MESH' and kind[o.name]=='ext'];I_=[o for o in D if o.type=='MESH' and kind[o.name]!='ext']
export('BUS_E200MMC_LOD0',E_);export('BUS_E200MMC_LOD1',E_,.4,20);export('BUS_E200MMC_LOD2',E_,.1,100)
export('BUS_E200MMC_INT_LOD0',I_);export('BUS_E200MMC_INT_LOD1',I_,.25,250)
print(dict(stat),'ext nodes',len(E_),'int nodes',len(I_))
