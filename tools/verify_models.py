"""Reloads the exported models in a clean scene, prints a summary and renders previews."""
import json,os,sys,collections,bpy,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths
from mathutils import Vector
M=paths.STAGE2+'model/'
for f in sorted(os.listdir(M)):
  if f.endswith('.gltf'):
    g=json.load(open(M+f));A=g['accessors'];tr=sum(A[p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'])
    miss=[i['uri'] for i in g.get('images',[]) if not os.path.exists(os.path.normpath(M+i['uri'].replace('%20',' ')))]
    print(f,'tris',tr,'mats',len(g['materials']),'imgs',len(g.get('images',[])),'missing',miss[:4],'prims',sum(len(m['primitives']) for m in g['meshes']),'uri',g['images'][0]['uri'])
    print('  ext',g.get('extensionsUsed'),'\n  anims',[(a['name'],len(a['channels'])) for a in g.get('animations',[])],'dups',[k for k,v in collections.Counter(n.get('name') for n in g['nodes']).items() if v>1][:5],'alpha',collections.Counter(m.get('alphaMode','OPAQUE') for m in g['materials']))
g=json.load(open(M+'BUS_E200MMC_INT_LOD0.gltf'));print([n['name'] for n in g['nodes'] if 'mesh' in n])
g=json.load(open(M+'BUS_E200MMC_LOD0.gltf'));print([n['name'] for n in g['nodes'] if 'mesh' in n]);print(json.dumps([m for m in g['materials'] if 'window' in m['name'] or 'destin' in m['name']])[:1500])
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils;addon_utils.enable('io_scene_gltf2')
S=bpy.context.scene
for f in('BUS_E200MMC_LOD0','BUS_E200MMC_INT_LOD0'): bpy.ops.import_scene.gltf(filepath=M+f+'.gltf')
S.render.engine='CYCLES';S.cycles.samples=20;S.cycles.use_denoising=True;S.cycles.transparent_max_bounces=24;S.render.resolution_x=1100;S.render.resolution_y=680
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.55,.68,.85,1);bg.inputs[1].default_value=.8
s=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN'));s.data.energy=3;s.rotation_euler=(.7,.3,.9);S.collection.objects.link(s);bpy.ops.mesh.primitive_plane_add(size=80)
c=bpy.data.objects.new('cam',bpy.data.cameras.new('c'));S.collection.objects.link(c);S.camera=c;c.data.clip_start=.02
def shot(n,p,t,l=32):
  c.location=p;c.data.lens=l;c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();S.render.filepath=paths.PREVIEW+n+'.png';bpy.ops.render.render(write_still=True)
S.frame_set(0)
for o in bpy.data.objects:
  if o.animation_data:
    for t in o.animation_data.nla_tracks:t.mute=not t.name.startswith('door')
    o.animation_data.action=None
S.frame_set(0)
for o in bpy.data.objects:
  if o.animation_data and any(t.name.startswith('steering') for t in o.animation_data.nla_tracks): o.rotation_mode='QUATERNION';o.rotation_quaternion=(1,0,0,0)
def dest(i):
  for o in bpy.data.objects:
    if o.name.startswith('dest_'): o.hide_render=o.name!=f'dest_{i:02d}'
dest(0)
shot('v_front',(5,-10,2.2),(0,-2.6,1.5));shot('v_cab',(-.7,-3.75,1.95),(-.62,-5.2,1.62),18);shot('v_rear',(-5,10.5,2.4),(0,4,1.4))
S.frame_set(100);dest(2);shot('v_open',(4.6,-7.2,1.9),(.9,-3.8,1.4))
