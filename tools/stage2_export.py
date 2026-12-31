"""Stage 2: converts materials to MSFS 2024 types and exports the interior and exterior models with the SDK plugin.

The list of selectable destinations is in destinations.py."""
import sys,bpy,mathutils,os,json,re,collections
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
STATES={'ext_lights_brake_115','ext_lights_indicator_left_rear_115','ext_lights_indicator_right_rear_115','dashboard_display','dashboard_button_15-nocabfan','dashboard_button_16-noaircon',
 'dashboard_display_bell','dashboard_display_bell_grey','display_symbols_disabledbell','lawo_bus-stopping2'}   # bell symbols on the dash screen, and the saloon's Bus Stopping sign
C['Screens and switchable states'].hide_viewport=False
for n in STATES:
  o=D[n];[c.objects.unlink(o) for c in list(o.users_collection)];C['Bus shared'].objects.link(o)
for c in('Screens and switchable states','Optional parts','Lights'):
  for o in list(C[c].objects): bpy.data.objects.remove(o,do_unlink=True)
for o in list(D):
  if o.type=='MESH' and (o.name=='panel_ibis_unused' or o.name=='ticketer_ticket' or o.name.startswith('cash_') and o.name!='cash_tray2'): bpy.data.objects.remove(o,do_unlink=True)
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
def lit(name,colour,mask,alpha=False):
  # OMSI multiplies a light map by the picture, MSFS adds it on top, so the lit picture has to be made: colour where the mask is bright
  from PIL import ImageChops
  a=Image.open(SRC+colour).convert('RGB');k=Image.open(SRC+mask).convert('RGBA');k=(k.getchannel('A') if alpha else k.convert('L')).resize(a.size)
  q=ImageChops.multiply(a,Image.merge('RGB',(k,k,k)));q=q.resize((pot(q.width),pot(q.height)),Image.LANCZOS);q.save(TX+name);return bpy.data.images.load(TX+name)
LIT={'dashboard_display_lm_green':('bus_bell_green_lit.png','dashboard_display_lm_green.png','dashboard_icon_lm.png'),'dashboard_display_lm_grey':('bus_bell_grey_lit.png','dashboard_display_lm_grey.png','dashboard_icon_lm.png'),
 'dashboard_display_symbols.001':('bus_bell_chair_lit.png','dashboard_display_symbols.png','dashboard_icon_lm.png'),'bus_stopping_haltewunschlampe':('bus_stopping_lit.png','bus_stopping_n.png','bus_stopping.png',True)}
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
  if m.name in LIT: setp(m,emissive_texture=lit(*LIT[m.name]));stat['lit pictures']+=1
  if m.name=='dashboard_display_symbols.001': setp(m,base_color_factor=(.01,.01,.012,1),roughness_factor=.2)   # its picture has a grey background; the screen is dark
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
# ---- cab door, window and sun blinds: OMSI's own travel, 0-100%
for var,an_ in(('cp_fahrertuer_pos','cab_door'),('cp_fahrerfenster_pos','cab_window'),('cp_rollo_pos','blind_front'),('cp_rollo2_pos','blind_side')):
  for i,e in enumerate([o for o in D if o.get('omsi_var')==var and any(c.type=='MESH' for c in o.children_recursive)]):
    f=e['omsi_factor'];ch='rotation_euler' if e['omsi_kind']=='anim_rot' else 'location'
    for fr in range(0,101,10):
      setattr(e,ch,(-math.radians(f*fr/100) if ch=='rotation_euler' else f*fr/100,0,0));e.keyframe_insert(ch,frame=fr)
    act=e.animation_data.action
    for fc in act.layers[0].strips[0].channelbags[0].fcurves:
      for k in fc.keyframe_points:k.interpolation='LINEAR'
    t=e.animation_data.nla_tracks.new();t.name=an_;t.strips.new(an_,0,act);e.animation_data.action=None;setattr(e,ch,(0,0,0))
# ---- indicator stalk: one movement for the indicators (0 left, 50 off, 100 right), one for the main beam pull
for var,an_,lo in(('cockpit_blinkerhebel','stalk_turn',-1),('cockpit_fernlichthebel','stalk_beam',0)):
  e=next(o for o in D if o.get('omsi_var')==var and any(c.name=='indicator_stalk' for c in o.children_recursive));f=e['omsi_factor']
  for fr in range(0,101,10):
    e.rotation_euler=(-math.radians(f*(lo+(1-lo)*fr/100)),0,0);e.keyframe_insert('rotation_euler',frame=fr)
  act=e.animation_data.action
  for fc in act.layers[0].strips[0].channelbags[0].fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  t=e.animation_data.nla_tracks.new();t.name=an_;t.strips.new(an_,0,act);e.animation_data.action=None;e.rotation_euler=(0,0,0)
# ---- the red handle on the cab door latch becomes its own part, so it can be clicked
import bmesh
dr=D['cab_door_noas'];b=bmesh.new();b.from_mesh(dr.data);mw=dr.matrix_world;hot=mathutils.Vector((-.143,-4.125,1.24));todo=[v for v in b.verts if (mw@v.co-hot).length<.012];part=set(todo)
while todo:
  for ed in todo.pop().link_edges:
    o_=ed.other_vert(ed.verts[0]) if ed.verts[0] in part else ed.verts[0]
    for v in ed.verts:
      if v not in part: part.add(v);todo.append(v)
sel=[f for f in b.faces if all(v in part for v in f.verts)];idx={f.index for f in sel};b.free()
ha=dr.copy();ha.data=dr.data.copy();ha.name='cab_door_handle'
for c_ in dr.users_collection: c_.objects.link(ha)
kind['cab_door_handle']=kind['cab_door_noas']
for x_,keep in((ha,True),(dr,False)):
  if x_ is dr: x_.data=x_.data.copy()
  b=bmesh.new();b.from_mesh(x_.data);b.faces.ensure_lookup_table();bmesh.ops.delete(b,geom=[f for f in b.faces if (f.index in idx)!=keep],context='FACES');b.to_mesh(x_.data);b.free()
bb=[mw@v.co for v in ha.data.vertices];print('HANDLE faces',len(ha.data.polygons),[(round(min(p[i] for p in bb),3),round(max(p[i] for p in bb),3)) for i in range(3)])
# ---- Hanover panel: one screen picture per destination, and the four keys that are only painted on
sc=D['panel_ibistext'];CELL=(512,128);NC=len(DESTINATIONS)+1
at=Image.new('RGB',(2048,2048),(130,165,5));lt=Image.new('RGB',(2048,2048),(75,92,0))
for i,(name,num) in enumerate(DESTINATIONS+[('','')]):
  x,y=(i%4)*CELL[0],(i//4)*CELL[1]
  for im,ink in((at,(12,22,4)),(lt,(4,7,0))):
    d_=ImageDraw.Draw(im)
    if name: d_.text((x+16,y+8),f'{i:02d} {name}',font=ImageFont.truetype(FONT,44),fill=ink)
    else: d_.text((x+16,y+12),'> ON SIGN',font=ImageFont.truetype(FONT,36),fill=ink)
at.save(TX+'bus_lcd.png');lt.save(TX+'bus_lcd_lit.png')
lm=bpy.data.materials.new('bus_lcd');lm['omsi_light_var']='lcd';lm.use_nodes=True;used.add(lm)
setp(lm,material_type='msfs_standard',base_color_texture=bpy.data.images.load(TX+'bus_lcd.png'),emissive_texture=bpy.data.images.load(TX+'bus_lcd_lit.png'),emissive_factor=(1,1,1),emissive_scale=1,roughness_factor=.3,metallic_factor=0)
ec_=D['eric_controller'];n_=max(ec_.data.polygons,key=lambda p:p.area).normal.copy();n_=(ec_.matrix_world.to_3x3()@n_).normalized()
W_=[(sc.matrix_world@sc.data.vertices[sc.data.loops[l].vertex_index].co,tuple(sc.data.uv_layers.active.data[l].uv)) for p in sc.data.polygons for l in p.loop_indices]
def plane(pts):   # position on a flat panel from its texture position
  import numpy as np
  A=np.array([[u,v,1] for _,(u,v) in pts]);B=np.array([list(p) for p,_ in pts]);S_=np.linalg.lstsq(A,B,rcond=None)[0];return lambda u,v:mathutils.Vector(np.array([u,v,1])@S_)
def quad(name,at_,uvs,mat,lift):
  me=bpy.data.meshes.new(name);me.from_pydata([p+n_*lift for p in at_],[],[(0,1,2,3)]);me.update()
  if me.polygons[0].normal.dot(n_)<0: me.flip_normals()
  u_=me.uv_layers.new(name='UVMap')
  for l in me.loops: u_.data[l.index].uv=uvs[l.vertex_index]
  me.materials.append(mat);o=bpy.data.objects.new(name,me);C['Bus shared'].objects.link(o);kind[name]='int'
sq=((0,0),(1,0),(1,1),(0,1));P_=plane(W_)
for i in range(NC):
  x,y=(i%4)*CELL[0],(i//4)*CELL[1];last=i==NC-1;h=.5 if last else 1
  quad('lcd_ok' if last else f'lcd_{i:02d}',[P_(a,b*h) for a,b in sq],[((x+a*CELL[0])/2048,1-(y+(1-b)*CELL[1]*h)/2048) for a,b in sq],lm,.0009 if last else .0006)
bpy.data.objects.remove(sc,do_unlink=True);kind.pop('panel_ibistext',None)
fl=[p for p in ec_.data.polygons if (ec_.matrix_world.to_3x3()@p.normal).normalized().dot(n_)>.999 and p.area>1e-4]
P_=plane([(ec_.matrix_world@ec_.data.vertices[ec_.data.loops[l].vertex_index].co,tuple(ec_.data.uv_layers.active.data[l].uv)) for p in fl for l in p.loop_indices])
for k,u,v in(('x',.758,.677),('y',.861,.677),('i',.861,.364),('f',.758,.206)):
  q=[(u+(a-.5)*.084,v+(b-.5)*.13) for a,b in sq];quad('eric_key_'+k,[P_(*c_) for c_ in q],q,ec_.data.materials[0],.0004)
# ---- invisible shapes. COL_: solid for the walking avatar, which needs closed shapes, cannot climb steps and manages about
# 30 degrees. HIT_: bigger targets to click on foot. Here forward is -Y and the entrance side is +X.
def invisible(name,solid):
  m=bpy.data.materials.new(name);m.use_nodes=True;used.add(m);setp(m,material_type='msfs_invisible',collision_material=solid);return m
SOLID,TARGET=invisible('walk_solid',True),invisible('click_target',False)
def finish(name,v,f,mat,k):
  me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);b_=bmesh.new();b_.from_mesh(me);bmesh.ops.recalc_face_normals(b_,faces=b_.faces);bmesh.ops.triangulate(b_,faces=b_.faces);b_.to_mesh(me);b_.free()
  me.uv_layers.new(name='UVMap');me.materials.append(mat);o=bpy.data.objects.new(name,me);C['Bus shared'].objects.link(o);kind[name]=k
def shape(name,profile,axis,a,b,mat,k):   # a closed prism: outline in (sideways or lengthways, height), stretched from a to b
  n=len(profile);P=lambda u,z,t:(t,u,z) if axis=='x' else (u,t,z);v=[P(u,z,t) for t in(a,b) for u,z in profile]
  f=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  finish(name,v,f,mat,k)
def box(name,x,y,z,mat,k): shape(name,[(y[0],z[0]),(y[1],z[0]),(y[1],z[1]),(y[0],z[1])],'x',x[0],x[1],mat,k)
def plan(name,outline,z0,z1): # a wall drawn from above: outline in (sideways, lengthways), from height z0 to z1
  n=len(outline);v=[(x,y,z) for z in(z0,z1) for x,y in outline];f=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  finish(name,v,f,SOLID,'ext')
shape('COL_floor',[(-5.1,.43),(2.3,.43),(3.9,.93),(5.6,1.02),(5.6,0),(-5.1,0)],'x',-1.22,1.22,SOLID,'ext')
shape('COL_entrance',[(1.2,.43),(2.35,.06),(2.35,-.4),(1.2,-.4)],'y',-4.8,-3.42,SOLID,'ext')
shape('COL_cab',[(.45,.43),(-.35,.865),(-1.22,.865),(-1.22,.1),(.45,.1)],'y',-4.7,-3.72,SOLID,'ext')
for n_c,x_,y_ in(('left',(1.22,1.27),(-3.38,6.25)),('right',(-1.27,-1.22),(-5.2,6.25)),('back',(-1.25,1.25),(5.35,6.28)),('front',(-1.25,1.25),(-5.22,-5.0))): box('COL_'+n_c,x_,y_,(.2,2.7),SOLID,'ext')
# seats and panels. The real aisle is only .45 m between seat edges, but tests on 31 Dec showed the avatar fits through 1.1 m
# and not 1.0 m, so the solid part of each seat starts further out. He is held near the middle, so he still looks right.
WALL=(.3,2.6)
box('COL_front_left',(.60,1.23),(-3.40,-2.12),WALL,SOLID,'ext');box('COL_front_right',(-1.23,-.50),(-3.40,-2.27),WALL,SOLID,'ext')
box('COL_flip_left',(1.04,1.23),(-2.13,-.71),WALL,SOLID,'ext');box('COL_flip_right',(-1.23,-1.04),(-2.28,-.87),WALL,SOLID,'ext')
AISLE=((-.72,.95,.60),(.94,2.35,.60),(2.34,3.85,.60),(3.84,5.36,.60))
for i,(y0,y1,h_) in enumerate(AISLE):
  box(f'COL_seats_left_{i}',(h_,1.23),(y0,y1),WALL,SOLID,'ext');box(f'COL_seats_right_{i}',(-1.23,-h_),(y0-(.16 if i==0 else 0),y1),WALL,SOLID,'ext')
# cab: dashboard and front panel, back wall, driver's seat
plan('COL_cab_front',[(.28,-5.1),(.25,-4.72),(.06,-4.38),(-.30,-4.62),(-1.23,-4.62),(-1.23,-5.1)],.3,2.6)
plan('COL_cab_back',[(-.34,-3.62),(-.50,-3.38),(-1.23,-3.38),(-1.23,-3.62)],.3,2.6)
box('COL_cab_seat',(-.93,-.48),(-4.4,-3.76),(.5,2.2),SOLID,'ext')
# On foot MSFS only listens to clicks in the outside model, so every target lives there
box('HIT_door_out',(1.255,1.265),(-3.42,-3.15),(.72,1.09),TARGET,'ext')
box('HIT_door_in',(.95,1.15),(-3.9,-3.5),(2.36,2.41),TARGET,'ext')
box('HIT_door_in2',(.60,.94),(-3.9,-3.5),(2.36,2.41),TARGET,'ext')
box('HIT_seat_base',(-.93,-.46),(-4.42,-3.96),(1.1,1.44),TARGET,'ext')
box('HIT_seat_back',(-.95,-.44),(-3.95,-3.70),(1.3,2.05),TARGET,'ext')
# cab controls with no lever of their own: the horn in the middle of the steering wheel (it turns with the wheel), and the wipers along the
# bottom of the windscreen, just above the dash as the driver sees it
sw_=D['steering_wheel'];box('HIT_horn',(-.03,.02),(-.075,.075),(-.075,.075),TARGET,'int');h_o=D['HIT_horn'];h_o.parent=sw_.parent;h_o.matrix_parent_inverse=sw_.matrix_parent_inverse.copy();h_o.matrix_basis=sw_.matrix_basis.copy()
box('HIT_wiper',(-1.0,1.02),(-5.115,-5.095),(1.54,1.74),TARGET,'int')
# these three swing with the cab door. Its own axes: height, along the door, thickness
def on_door(name,h_,grow,mat):
  c0,c1=[mathutils.Vector(dr.bound_box[i]) for i in(0,6)];lo=[h_[0],c0.y-grow,c0.z-grow];hi=[h_[1],c1.y+grow,c1.z+grow]
  box(name,(lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]),mat,'ext');o=D[name];o.parent=dr.parent;o.matrix_parent_inverse=dr.matrix_parent_inverse.copy();o.matrix_basis=dr.matrix_basis.copy()
on_door('COL_cab_door',(-.385,1.5),0,SOLID)   # on trial: first suspect if the bus crashes on loading
on_door('HIT_cab_door',(-.385,.45),.02,TARGET);on_door('HIT_cab_door_top',(.46,1.615),.02,TARGET)
# wheelchair ramp: the model's hinge only turns 175 degrees, flat out to the side. It has to carry on down to the road, so the movement is
# redrawn as 0-100% = 0-RAMP_TURN degrees. The target on it is for clicks on foot and moves with it
import suspension as SU
rp=D['ramp_115'];pv=rp.parent;act=pv.animation_data.nla_tracks[0].strips[0].action if pv.animation_data.nla_tracks else pv.animation_data.action
for fc in [fc for l_ in act.layers for s_ in l_.strips for b_ in s_.channelbags for fc in b_.fcurves if fc.data_path=='rotation_euler' and fc.array_index==0]:
  while fc.keyframe_points: fc.keyframe_points.remove(fc.keyframe_points[0])
  for i in range(11): fc.keyframe_points.insert(i*10,-math.radians(SU.RAMP_TURN*i/10)).interpolation='LINEAR'
  stat['ramp hinge']+=1
c0,c1=[mathutils.Vector(rp.bound_box[i]) for i in(0,6)];g_=.02
box('HIT_ramp',(c0.x-g_,c1.x+g_),(c0.y-g_,c1.y+g_),(c0.z-g_,c1.z+g_),TARGET,'ext');o=D['HIT_ramp'];o.parent=pv;o.matrix_parent_inverse=rp.matrix_parent_inverse.copy();o.matrix_basis=rp.matrix_basis.copy()
# bell pushes: twelve on the poles in one part, one by the wheelchair space. Each gets a target a little bigger than itself
def pushes(src,name):
  o=D[src];bm=bmesh.new();bm.from_mesh(o.data);seen=set();G=[]
  for v in bm.verts:
    if v in seen: continue
    todo=[v];g=[];seen.add(v)
    while todo:
      a=todo.pop();g.append(o.matrix_world@a.co)
      for e_ in a.link_edges:
        b=e_.other_vert(a)
        if b not in seen: seen.add(b);todo.append(b)
    m_=sum(g,mathutils.Vector())/len(g);near=[q for q in G if (sum(q,mathutils.Vector())/len(q)-m_).length<.2]
    if near: near[0].extend(g)
    else: G.append(g)
  bm.free();V,F=[],[]
  for g in G:
    lo=[min(p[i] for p in g)-.03 for i in range(3)];hi=[max(p[i] for p in g)+.03 for i in range(3)];n=len(V)
    V+=[(x,y,z) for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])];F+=[tuple(n+i for i in f) for f in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
  finish(name,V,F,TARGET,'ext');stat[name]=len(G)
pushes('stop_bells_115','HIT_bells');pushes('stop_bells_disabled_115','HIT_bell_chair')
hx=ha.copy();hx.data=ha.data.copy();hx.name='cab_door_handle_out';kind[hx.name]='ext'   # a visible latch in the outside model, for clicks on foot
for c_ in ha.users_collection: c_.objects.link(hx)
# how hard the lamp glass glows, as Simon knows them from the real bus: the rear fog light is the one nobody can miss
for m in list(used):
  k={'lights_lights_nebelschluss':14,'lights_lights_blinker_l':4,'lights_lights_blinker_r':4,'lights_lights_brems':3,'lights_lights_rueckfahr':3}.get(m.name)
  if k: setp(m,emissive_scale=k);stat['lamp glass brightness']+=1
# passenger doors. The open leaves are only .99 m apart, too narrow for the avatar, so they cannot be solid themselves. This barrier fills the
# doorway while they are shut and slides back into the solid side wall behind it as they open. Sideways, so it can never press anyone into the floor
DOORWAY=(-5.0,-3.38)
box('COL_doorway',(1.2,1.26),DOORWAY,(.2,2.7),SOLID,'ext');pv=bpy.data.objects.new('piv_doorway_barrier',None);C['Bus shared'].objects.link(pv);D['COL_doorway'].parent=pv
rt=bpy.data.objects.new('rest_doorway_barrier',None);C['Bus shared'].objects.link(rt);pv.parent=rt   # fixed parent: stage 3 lowers only the outermost parts
for fr,y_ in((0,0),(100,DOORWAY[1]-DOORWAY[0]+.02)): pv.location=(0,y_,0);pv.keyframe_insert('location',frame=fr)
act=pv.animation_data.action
for fc in act.layers[0].strips[0].channelbags[0].fcurves:
  for k in fc.keyframe_points: k.interpolation='LINEAR'
t=pv.animation_data.nla_tracks.new();t.name='doorway_barrier';t.strips.new('doorway_barrier',0,act);pv.animation_data.action=None;pv.location=(0,0,0)
# where the driver appears on getting out: a marker that waits outside the doors facing the bus, and moves to the front platform, facing the
# doors, once someone has sat in the cab. The mesh is a speck, only there so that the marker is exported
# It goes in both models: a working add-on on this PC keeps its marker in the cockpit model
a_=.004
for n_c,k_ in(('HIT_stepout','ext'),('HIT_stepout_in','int')): finish(n_c,[(0,0,0),(a_,0,0),(0,a_,0),(0,0,a_)],[(0,1,2),(0,1,3),(0,2,3),(1,2,3)],TARGET,k_)
rt=bpy.data.objects.new('rest_stepout',None);pv=bpy.data.objects.new('piv_stepout',None)
for e_ in(rt,pv): C['Bus shared'].objects.link(e_)
pv.parent=rt;D['HIT_stepout'].parent=D['HIT_stepout_in'].parent=pv
for fr,p_,turn in((0,(2.95,-4.1,.35),-90),(100,(.65,-4.3,.62),90)):
  pv.location=p_;pv.rotation_euler=(0,0,math.radians(turn));pv.keyframe_insert('location',frame=fr);pv.keyframe_insert('rotation_euler',frame=fr)
act=pv.animation_data.action
for fc in act.layers[0].strips[0].channelbags[0].fcurves:
  for k in fc.keyframe_points: k.interpolation='CONSTANT'
t=pv.animation_data.nla_tracks.new();t.name='stepout';t.strips.new('stepout',0,act);pv.animation_data.action=None;pv.location=(2.95,-4.1,.35);pv.rotation_euler=(0,0,math.radians(-90))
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
  lens('ext_lights_front_indicator_'+side,'lights_blinker_'+side[0],sg*.9667,5.213,.9029,.043,(255,85,0),14)
# ---- nodes: clean names, join plain scenery parts
for o in D:
  if o.animation_data:
    for t in o.animation_data.nla_tracks: t.mute=False
sw=D['steering_wheel'].parent
for t in sw.animation_data.nla_tracks: t.name='steering_wheel'
KEEP=re.compile('COL_|HIT_|dest_|lcd_|eric_key|panel_ibis|drivers_seat|MIRROR|ticketer|eric|light|lamp|indicator|button|display|needle|mirror|vollmatrix|gear_sel|lever|stalk|switch|handbrake|stopping|badge')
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
    if ratio<1 and len(o.data.polygons)<mn and not o.name.startswith('dest_') and not o.name.endswith('_lit') and not o.name.startswith(('COL_','HIT_')): continue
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
