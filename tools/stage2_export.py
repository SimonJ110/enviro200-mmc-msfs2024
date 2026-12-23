"""Stage 2: converts materials to MSFS 2024 types and exports the interior and exterior models with the SDK plugin.

Destination text: set BUS_FRONT, BUS_NUMBER and BUS_SIDE."""
import sys,bpy,os,json,re,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths
sys.path[:0]=[paths.SDK_BLENDER+'/addons',paths.SDK_BLENDER+'/modules']
import addon_utils; from PIL import Image,ImageDraw,ImageFont
bpy.ops.wm.open_mainfile(filepath=paths.STAGE1_BLEND)
addon_utils.enable('io_scene_gltf2',default_set=True);addon_utils.enable('io_scene_gltf2_msfs_2024',default_set=True)
SRC=paths.STAGE1+'textures/';OUT=paths.STAGE2;TX=OUT+'texture/'
for d in('texture','model'): os.makedirs(OUT+d,exist_ok=True)
C=bpy.data.collections;D=bpy.data.objects
FRONT=os.environ.get('BUS_FRONT','Not in Service');NUM=os.environ.get('BUS_NUMBER','');SIDE=os.environ.get('BUS_SIDE',FRONT)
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
# ---- displays: collapse five stacked LED layers into one amber layer
FONTS=[os.environ.get('BUS_FONT',''),'/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf','C:/Windows/Fonts/arialbd.ttf']
f=ImageFont.truetype(next(p for p in FONTS if p and os.path.exists(p)),26)
W,H=256,64;lo=Image.new('L',(W,H),0)
def put(txt,box):
  if not txt: return
  s=26
  while 1:
    g=ImageFont.truetype(f.path,s);a,b,c,d=g.getbbox(txt)
    if c-a<=box[2]-box[0]-4 and d-b<=box[3]-box[1]-5 or s<8: break
    s-=1
  dr=ImageDraw.Draw(lo);dr.fontmode='1';dr.text(((box[0]+box[2]-(c-a))//2-a,(box[1]+box[3]-(d-b))//2-b),txt,255,font=g)
put(FRONT,(0,0,230,32));put(NUM,(0,32,50,64));put(SIDE,(60,32,230,64))
K=8;em=Image.new('RGB',(W*K,H*K),(0,0,0));dr=ImageDraw.Draw(em);px=lo.load()
for y in range(H):
  for x in range(W):
    dr.ellipse((x*K+1,y*K+1,x*K+K-2,y*K+K-2),fill=(255,140,20) if px[x,y]>127 else (7,6,5))
em.save(TX+'bus_destination.png')
o=D['vollmatrix_text_115'];me=o.data
import bmesh
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.delete(bm,geom=[q for q in bm.faces if q.material_index!=0],context='FACES');bm.to_mesh(me);bm.free()
dm=bpy.data.materials.new('bus_destination');me.materials.clear();me.materials.append(dm);dm['dest']=1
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
    i=bpy.data.images.load(TX+'bus_destination.png');setp(m,material_type='msfs_standard',base_color_texture=i,emissive_texture=i,emissive_factor=(1,1,1),emissive_scale=2,roughness_factor=.5,metallic_factor=0);continue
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
  if ec: setp(m,emissive_texture=tex(ec),emissive_factor=(1,1,1),emissive_scale=1);stat['emissive']+=1
  stat[m.msfs_alpha_mode]+=1
# ---- nodes: clean names, join plain scenery parts
for o in D:
  if o.animation_data:
    for t in o.animation_data.nla_tracks: t.mute=False
sw=D['steering_wheel'].parent
for t in sw.animation_data.nla_tracks: t.name='steering_wheel'
KEEP=re.compile('light|lamp|indicator|button|display|needle|mirror|vollmatrix|gear_sel|lever|stalk|switch|handbrake|stopping|badge')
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
# ---- export
from io_scene_gltf2_msfs_2024.io.exp import export_settings
from io_scene_gltf2_msfs_2024.io.exp.gltf_hooks import Export
export_settings.init_setting_presets(bpy.context.scene);st=bpy.context.scene.msfs_multi_exporter_settings_presets[0];st.enable_msfs_extension=True;Export.msfs_export_settings=st
def anc(o):
  while o.parent: o=o.parent;yield o
def export(fn,sel,ratio=1,mn=0):
  bpy.ops.object.select_all(action='DESELECT');mods=[];n=0
  for o in sel:
    if ratio<1 and len(o.data.polygons)<mn: continue
    o.select_set(True)
    for a in anc(o): a.select_set(True)
    if ratio<1 and len(o.data.polygons)>150: q=o.modifiers.new('lod','DECIMATE');q.ratio=ratio;mods.append((o,q))
  bpy.ops.export_scene.gltf(filepath=OUT+'model/'+fn+'.gltf',export_format='GLTF_SEPARATE',export_keep_originals=True,use_selection=True,use_visible=False,export_apply=True,export_yup=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_frame_step=5,export_optimize_animation_size=False,export_rest_position_armature=True,export_attributes=False,export_extras=False,export_vertex_color='NONE',export_import_convert_lighting_mode='SPEC')
  for o,q in mods:o.modifiers.remove(q)
bpy.ops.wm.save_as_mainfile(filepath=OUT+'Enviro200MMC_stage2.blend',compress=True)
E_=[o for o in D if o.type=='MESH' and kind[o.name]=='ext'];I_=[o for o in D if o.type=='MESH' and kind[o.name]!='ext']
export('BUS_E200MMC_LOD0',E_);export('BUS_E200MMC_LOD1',E_,.4,20);export('BUS_E200MMC_LOD2',E_,.1,100)
export('BUS_E200MMC_INT_LOD0',I_);export('BUS_E200MMC_INT_LOD1',I_,.25,250)
print(dict(stat),'ext nodes',len(E_),'int nodes',len(I_))
