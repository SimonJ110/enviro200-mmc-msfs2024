"""Stage 3: builds the MSFS 2024 project folder, ready to open in Developer Mode.

Needs WORK/sdk_sample, a copy of the SDK's SimpleAircraft sample (config files only is enough).
The sample supplies the generic settings; everything specific to the bus is written here.
"""
import os,sys,re,json,shutil,uuid
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths
from destinations import DESTINATIONS
from PIL import Image
SAMPLE=os.path.join(paths.WORK,'sdk_sample');SC=os.path.join(SAMPLE,'PackageSources/SimObjects/Airplanes/MyCompany_Simple_Aircraft/common')
OUT=os.path.join(paths.WORK,'Enviro200MMC_Project');PKG='private-aircraft-enviro200mmc';OBJ='Private_Enviro200MMC'
shutil.rmtree(OUT,ignore_errors=True)
A=f'{OUT}/PackageSources/SimObjects/Airplanes/{OBJ}';C=A+'/common';P=A+'/presets/private/Enviro200MMC_115'
def w(p,s):
  os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'w',encoding='utf-8',newline='\r\n').write(s)
def rd(n): return open(f'{SC}/config/{n}.cfg',encoding='cp1252',newline=None).read()
FT=1/.3048
# The OMSI model has its origin at road level. Aircraft have it near the centre of gravity, and MSFS spawns the
# vehicle and the avatar from that, so the whole bus is lowered by RISE and every height below is measured from there.
RISE=.969375
import suspension as SU
ROAD=RISE-SU.SETTLE        # height of the origin above the road once the bus has settled on its springs
# ------------------------------------------------------------ project files
w(f'{OUT}/Enviro200MMC_Project.xml',f'''<?xml version="1.0" encoding="utf-8"?>
<Project Version="2" Name="Enviro200MMC_Project" FolderName="Packages" MetadataFolderName="PackagesMetadata">
	<OutputDirectory>.</OutputDirectory>
	<TemporaryOutputDirectory>_PackageInt</TemporaryOutputDirectory>
	<Packages>
		<Package>PackageDefinitions\\{PKG}.xml</Package>
	</Packages>
</Project>
''')
w(f'{OUT}/PackageDefinitions/{PKG}.xml',f'''<?xml version="1.0" encoding="utf-8"?>
<AssetPackage Version="0.1.0">
	<ItemSettings>
		<ContentType>AIRCRAFT</ContentType>
		<Title>Enviro200 MMC (private)</Title>
		<Manufacturer>Alexander Dennis</Manufacturer>
		<Creator>Private conversion, model by V3D</Creator>
	</ItemSettings>
	<Flags>
		<VisibleInStore>false</VisibleInStore>
		<CanBeReferenced>true</CanBeReferenced>
	</Flags>
	<PackageOrderHint>CUSTOM_SIMOBJECTS</PackageOrderHint>
	<AssetGroups>
		<AssetGroup Name="ContentInfo">
			<Type>Copy</Type>
			<Flags><FSXCompatibility>false</FSXCompatibility></Flags>
			<AssetDir>PackageDefinitions\\{PKG}\\ContentInfo</AssetDir>
			<OutputDir>ContentInfo\\{PKG}\\</OutputDir>
		</AssetGroup>
		<AssetGroup Name="{OBJ}">
			<Type>ModularSimObject</Type>
			<Flags><FSXCompatibility>false</FSXCompatibility></Flags>
			<AssetDir>PackageSources\\SimObjects\\Airplanes\\{OBJ}\\</AssetDir>
			<OutputDir>SimObjects\\Airplanes\\{OBJ}\\</OutputDir>
		</AssetGroup>
		<AssetGroup Name="{OBJ}_Seat">
			<Type>Copy</Type>
			<Flags><FSXCompatibility>false</FSXCompatibility></Flags>
			<AssetDir>PackageSources\\SimObjects\\AirplaneParts\\{OBJ}_Seat\\</AssetDir>
			<OutputDir>SimObjects\\AirplaneParts\\{OBJ}_Seat\\</OutputDir>
		</AssetGroup>
	</AssetGroups>
</AssetPackage>
''')
# ------------------------------------------------------------ cfg editing: every key set must exist, or be listed as new
def edit(s,changes,new=()):
  for k,v in changes.items():
    s,n=re.subn(rf'(?m)^{re.escape(k)}[ \t]*=.*$',lambda m:f'{k} = {v}',s)
    if n==0: raise KeyError(k)
  for sec,lines in new:
    assert f'[{sec}]' in s,sec
    s=s.replace(f'[{sec}]\n',f'[{sec}]\n'+'\n'.join(lines)+'\n',1)
  return s
s=edit(rd('aircraft'),{'atc_type':'"Alexander Dennis"','atc_model':'"Enviro200"','icao_type_designator':'"E200"','icao_manufacturer':'"ALEXANDER DENNIS"','icao_model':'"Enviro200 MMC"','title':'"Enviro200 MMC Common"','description':'"Alexander Dennis Enviro200 MMC 11.5m. Private conversion of V3D\'s OMSI 2 bus."','ui_manufacturer':'"Alexander Dennis"','ui_type':'"Enviro200 MMC"','ui_variation':'"11.5m White"','ui_createdby':'"Private"','atc_id':'"BUS200"','isAirTraffic':'0'})
s=re.sub(r'(?ms)^\[EFFECTS\].*?(?=^\[)','',s);w(C+'/config/aircraft.cfg',s)
w(P+'/config/aircraft.cfg','[MODULAR_MERGE]\nauto = true\n\n[FLTSIM.0]\ntitle = "Enviro200 MMC 11.5m" ; Variation name\n')
for n in('ai','gameplay','cockpit'): w(f'{C}/config/{n}.cfg',rd(n))
# engine: only used as an on/off engine. All movement comes from BUS_Drivetrain, so the propeller gives no thrust.
w(C+'/config/engines.cfg',edit(rd('engines'),{'Engine.0':f'{-4.6*FT:.2f}, 0, {(.9-RISE)*FT:.2f}','thrust_scalar':'0.01','fuel_air_auto_mixture':'1'}))
# flight model
s=rd('flight_model');lb=2.20462;slug=.737562
m=SU.EMPTY_KG+SU.DRIVER_KG;L_,W_,H_=11.57,2.5,2.86
# Aerodynamics stay as in the sample: at bus speeds and weight they are negligible, and zeroed coefficients upset the sim.
# Stall speeds must stay HIGH: MSFS scales lift from them, so a low value makes the bus take off.
ch={}
ch.update({'max_gross_weight':f'{SU.GROSS_KG*lb:.0f}','empty_weight':f'{m*lb:.0f}','reference_datum_position':'0, 0, 0',
 'empty_weight_CG_position':f'{((-3.705169+.4*6.467935)*SU.EMPTY_KG+3.96*SU.DRIVER_KG)/m*FT:.2f}, 0, 0',
 'empty_weight_pitch_MOI':f'{m*(L_**2+H_**2)/12*slug:.0f}','empty_weight_roll_MOI':f'{m*(W_**2+H_**2)/12*slug:.0f}','empty_weight_yaw_MOI':f'{m*(L_**2+W_**2)/12*slug:.0f}',
 'max_number_of_stations':'4','static_pitch':'0','static_cg_height':f'{ROAD*FT:.3f}','gear_system_type':'4',
 'LeftMain':'-3, -2, -1.5, 29, 0','RightMain':'-3, 2, -1.5, 29, 0',
 'wing_incidence':'0','wing_camber':'0.1','wing_pos_apex_vert':'0','htail_pos_vert':'0','vtail_pos_vert':'0.5','fuselage_center_pos':'-3.6, 0, 0',
 'spoiler_limit':'1','spoiler_extension_time':'0.5','spoiler_handle_available':'1',
 'p_factor_on_yaw':'0','torque_on_roll':'0','gyro_precession_on_yaw':'0','engine_wash_on_roll':'0',
 'full_flaps_stall_speed':'140','flaps_up_stall_speed':'150','extending-time':'0.5','max_on_ground_position':'2'})
s=re.sub(r'(?m)^(station_load|point)\.\d+[ \t]*=.*\n','',s);s=re.sub(r'(?m)^flaps-position\.\d+[ \t]*=.*\n?','',s)
s=edit(s,ch)
# contact points: class,lon,lat,vert, damage(0=never), brake, radius, steer, static comp, max/static, damping, ext, retr, sound, limits
r=.419*FT;sc=f'{SU.STATIC*FT:.3f}';wv=f'{-(ROAD+SU.EMPTY)*FT:.3f}';  # contact points are where the wheels hang with the springs extended
fz,rz=2.762766*FT,-3.705169*FT;fx,rx=1.084*FT,.941*FT
pts=[('Wheel_FL',f'1, {fz:.3f}, {-fx:.3f}, {wv}, 3000, 1, {r:.3f}, 40, {sc}, {SU.RATIO}, 0.7, 3, 3, 2, 0, 0'),('Wheel_FR',f'1, {fz:.3f}, {fx:.3f}, {wv}, 3000, 2, {r:.3f}, 40, {sc}, {SU.RATIO}, 0.7, 3, 3, 3, 0, 0'),
     ('Wheel_RL',f'1, {rz:.3f}, {-rx:.3f}, {wv}, 3000, 1, {r:.3f}, 0, {sc}, {SU.RATIO}, 0.7, 3, 3, 2, 0, 0'),('Wheel_RR',f'1, {rz:.3f}, {rx:.3f}, {wv}, 3000, 2, {r:.3f}, 0, {sc}, {SU.RATIO}, 0.7, 3, 3, 3, 0, 0')]
for h,nm in((1.0,'Low'),(9.6,'Roof')):
  for z in(17,-20.4):
    for x in(-4,4): pts.append((f'Body_{nm}_{"F" if z>0 else "R"}{"L" if x<0 else "R"}',f'2, {z}, {x}, {h-RISE*FT:.2f}, 3000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0'))
s=edit(s,{},[('CONTACT_POINTS',['allow_stopped_steering = 1','max_speed_full_steering = 12 ; ft/s','max_speed_decreasing_steering = 70 ; ft/s','min_available_steering_angle_pct = 0.15']+[f'point.{i} = Name:{n}#Properties:{q}' for i,(n,q) in enumerate(pts)])])
s=s.rstrip()+'\nflaps-position.0 = 0, -1 ; selector N\nflaps-position.1 = 1, -1 ; selector D\nflaps-position.2 = 2, -1 ; selector R\n'
# passengers: empty by default, loaded from the tablet's Cargo tab. MSFS shares the load equally between every
# station and ignores maxMass, so there are four equal areas along the saloon, centred where a full load sits.
# The driver is part of the empty weight, otherwise he gets a share too.
# Full load: 78 people at 68 kg (150 lb), wheelchair user and chair 400 lb = 12100 lb.
# name, forward, right, up (ft from the origin), maximum lb
PASSENGERS=tuple((n,z,0,1.6,3025) for n,z in (('Front',9),('Front middle',1),('Rear middle',-7),('Rear',-15)))
STATIONS=''.join(f'\nstation_load.{i} = 0, {z}, {x}, {y}, {n}, 6' for i,(n,z,x,y,_) in enumerate(PASSENGERS))
ids=[n.upper().replace(' ','_') for n,*_ in PASSENGERS]
nav=['[VERSION]\nmajor = 1\nminor = 0\n',f'[MainGraph.0]\nnodes = {", ".join(ids)}\nmassSections = {", ".join(ids)}\ncoordinate_system = relative\n']
for i,(n,z,x,y,m) in enumerate(PASSENGERS):
    nav.append(f'[Node.{i}]\nname = {ids[i]}\ntag = CARGO\nmodelNode = ""\npos = {x}, {y}, {z}\npbh = 0, 0, 0\nspawnLoad = False\nmassSection = {ids[i]}\n')
    nav.append(f'[MassSection.{i}]\nname = {ids[i]}\nstationLoadName = {n}\nmaxMass = {m}\nfillProportion = 1\n')
NAV_GRAPH='\n'.join(nav)
s=re.sub(r'(?m)^max_number_of_stations.*$',lambda q:q.group(0)+STATIONS,s)
w(C+'/config/flight_model.cfg',s)
# systems: sample electrics, bus headlights
s=rd('systems');s=re.sub(r'(?m)^lightdef\.\d+[ \t]*=.*\n','',s)
# Index 1 for both: there is one landing circuit (main beam) and one taxi circuit (dipped). Each sits 1 cm in front of its lens, so the flare
# lines up with the glass. type, circuit, right, height, forward (m), degrees down
# Inside: real light sources 3 cm below OMSI's lamps. MSFS ignored cabin-type lights here, so these borrow three outside
# light types the bus has no use for (recognition, wing, logo). lamp group, right, height, forward
GROUPS={1:(7,'RECOGNITION','BUS_light_cab',60,4),2:(8,'WING','BUS_light_entrance',80,4),3:(9,'LOGO','BUS_light_saloon',150,6)}   # type, circuit, effect file, candela, range (m)
INSIDE=[(1,.6195,2.689,4.181),(1,.0695,2.351,4.4755),(2,-.9675,2.431,4.418),(2,-.9675,2.431,3.7606),(2,-.5936,2.547,3.3906)]+[(3,0,2.78,z) for z in(2,0,-2,-4)]
# Indicators throw light too. Front and rear corners: spots on the beacon (left) and strobe (right) circuits, which the bus has no other use for.
# Side repeaters: ambient lights (type 13), which need no circuit and follow a dimmer (24 left, 25 right). Two ways, to learn which MSFS shows.
# side, type, index, right, height, forward, rotation, effect file, dimmer
TURN=[(sd,ty,1,sg*.9667,.9029,5.263,'0,0,0','BUS_light_turn',1) for sd,ty,sg in((1,1,-1),(2,2,1))]+[(sd,ty,1,sg*1.10,1.29,-6.34,'180,0,0','BUS_light_turn_rear',1) for sd,ty,sg in((1,1,-1),(2,2,1))]
TURN+=[(1,13,0,-1.37,1.155,2.98,'0,0,0','BUS_light_turn_side',24),(2,13,0,1.37,1.08,3.515,'0,0,0','BUS_light_turn_side',25)]
# Rear lamps: position light circuits 1 tail, 2 brake, 3 reversing, 4 fog. 180 turns a spot round to face back, a little less also tilts it down
REAR=[(sd*1.101,1.26,-6.32,ix,'180',fx) for ix,fx in((1,'BUS_light_tail'),(2,'BUS_light_brake')) for sd in(-1,1)]+[(-1.1,1.048,-6.32,3,'170','BUS_light_reverse'),(1.1,1.048,-6.32,4,'180','BUS_light_fog')]
TURN+=[(0,3,ix,x,y,z,f'{rot},0,0',fx,1) for x,y,z,ix,rot,fx in REAR]
s,n_=re.subn(r'Type:CIRCUIT_LIGHT_NAV(?=\s)','Type:CIRCUIT_LIGHT_NAV:1',s);assert n_==1 and 'circuit.40' not in s
s=re.sub(r'(?m)^(circuit\.39 .*)$',lambda q:q.group(1)+''.join(f'\ncircuit.{38+i} = Type:CIRCUIT_LIGHT_NAV:{i}#Connections:bus.1#Power:10, 15, 20.0#Name:{n}' for i,n in((2,'Brake_Lights'),(3,'Reversing_Light'),(4,'Rear_Fog_Light'))),s)
defs=[(5,1,-.853,.8245,5.246,2),(5,1,.853,.8245,5.246,2),(6,1,-1.0754,.984,5.204,5),(6,1,1.0754,.984,5.204,5)]
s=edit(s,{'autopilot_available':'0','type':'0'},[('LIGHTS',[f'lightdef.{i} = Type:{t}#Index:{ix}#LocalPosition:{z*FT:.3f},{x*FT:.3f},{(y-RISE)*FT:.3f}#LocalRotation:{rot},0,0#EffectFile:LIGHT_ASOBO_Landing#PotentiometerIndex:1' for i,(t,ix,x,y,z,rot) in enumerate(defs)]
 +[f'lightdef.{i} = Type:{GROUPS[ix][0]}#Index:1#LocalPosition:{z*FT:.3f},{x*FT:.3f},{(y-RISE)*FT:.3f}#LocalRotation:0,0,0#EffectFile:{GROUPS[ix][2]}#PotentiometerIndex:1' for i,(ix,x,y,z) in enumerate(INSIDE,len(defs))]
 +[f'lightdef.{i} = Type:{ty}#Index:{ix}#LocalPosition:{z*FT:.3f},{x*FT:.3f},{(y-RISE)*FT:.3f}#LocalRotation:{rot}#EffectFile:{fx}#PotentiometerIndex:{pot}' for i,(_,ty,ix,x,y,z,rot,fx,pot) in enumerate(TURN,len(defs)+len(INSIDE))])])
w(C+'/config/systems.cfg',s)
def light_fx(cd,reach,rgb=(255,244,229),spot=None,flare=0):
  pair=lambda *names:''.join(f'{n}=0.0, 0.0\n' for n in names);xyz=lambda *t:[f'{a} {b}' for b in t for a in 'XYZ']
  c=', '.join(map(str,rgb))
  return ('[Library Effect]\nLifetime=5\nVersion=2.0\nRadius=-1\nPriority=0\n\n[Properties]\n\n[Emitter.0]\nLifetime=0.5, 0.5\nBounce=0.0\nLight=1\nNo Interpolate=1\nRate=1.0, 1.0\n'
    +pair('Delay','Drag',*xyz('Emitter Velocity','Particle Velocity','Rotation','Offset'))
    +'\n[Particle.0]\nType=19\nStatic=1\nFace=1, 1, 1\nX Scale=0.1, 0.1\nY Scale=0.1, 0.1\n'+pair('Lifetime','Z Scale','Drag','Color Rate','Fade In','Fade Out','Rotation',*xyz('Scale Rate','Offset'))
    +f'\n[ParticleAttributes.0]\nBlend Mode=2\nBounce=0.0\nColor Start={c}, 1\nColor End={c}, 1\nJitter Distance=0.0\nJitter Time=0.0\nuv1=0.0, 0.0\nuv2=1.0, 1.0\n'
    +f'\n[LightAttributes.0]\nType={"spot" if spot else "omni"}\nSize=0.1\nRange={reach}\nIntensity={cd}\nSoftness=1.0\n'+(f'SpotInner={spot[0]}\nSpotOuter={spot[1]}\n' if spot else '')+f'Volumetric=0\nChannelInterior=1\nChannelExterior=1\nForceFlare={flare}\n')
AMBER=(255,120,10)
w(f'{C}/effects/BUS_light_turn.fx',light_fx(1500,20,AMBER,(70,150),1));w(f'{C}/effects/BUS_light_turn_rear.fx',light_fx(150,8,AMBER,(70,150)));   # the front ones sit beside the dipped beam's glare
# strengths follow the real bus: side repeaters strong, rear lamps mostly just seen, reversing light modest, fog light very visible
RED=(255,18,6)
for n,a in(('tail',(25,4,RED,(80,160))),('brake',(150,8,RED,(80,160))),('reverse',(400,12,(240,244,255),(70,150))),('fog',(900,20,RED,(80,160),1))): w(f'{C}/effects/BUS_light_{n}.fx',light_fx(*a))
w(f'{C}/effects/BUS_light_turn_side.fx',light_fx(200,10,AMBER))
for _,_,fx,cd,reach in GROUPS.values(): w(f'{C}/effects/{fx}.fx',light_fx(cd,reach))
# cameras: driver's eye from the OMSI bus; outside views moved clear of the body
s=rd('cameras');s=edit(s,{},[('VIEWS',['external_camera_distance = 55 ; feet'])]);s=edit(s,{'eyepoint':f'{(3.90-.05)*FT:.2f}, {(.699-.05)*FT:.2f}, {(1.90-.22-RISE)*FT:.2f}'})
MOVE={'CoPilot':'-0.95, 0.22, 0.05','FixedOnPlane_Tail':'0, 3.6, -9','FixedOnPlane_Left_Wing':'-2.6, 1.8, 1','FixedOnPlane_Right_Wing':'2.6, 1.8, 1','FixedOnPlane_Belly':'-2.2, 0.6, 5','FixedOnPlane_Flaps':'-2.4, 2.4, -6','FixedOnPlane_Ailerons':'2.4, 2.4, -6','FixedOnPlane_Elevator':'0, 3.4, 5','FixedOnPlane_Rudder':'2.2, 1.2, -7','FixedOnPlane_LandingGear':'-2.2, 0.7, 4.2','FixedOnPlane_Propeller':'0, 1.6, 7.5'}
for t,xyz in MOVE.items():
  if t!='CoPilot': a_,b_,c_=map(float,xyz.split(','));xyz=f'{a_}, {b_-RISE:.2f}, {c_}'
  i=s.index(f'Title = "{t}"');j=s.index('InitialXyz',i);k=s.index('\n',j);s=s[:j]+f'InitialXyz = {xyz}'+s[k:]
EYE=(.699-.05,1.90-.22,3.90-.05)          # right, height above road, forward (metres)
def mirror(old,new,pos,pitch,head):
  global s
  i=s.index(f'Title = "{old}"');j=s.index('BoundingBoxRadius',i);b=s[i:j]
  b=b.replace(f'Title = "{old}"',f'Title = "{new}"',1)
  xyz=', '.join(f'{a-e:.3f}' for a,e in zip(pos,EYE))
  for k,v in(('InitialXyz',xyz),('InitialPbh',f'{pitch}, 0, {head}'),('InitialZoom','0.6')):
    b,n=re.subn(rf'(?m)^{k} = .*$',f'{k} = {v}',b);assert n==1,k
  s=s[:i]+b+s[j:]
mirror('PFD','Nearside mirror view',(-1.60,2.24,4.45),-9,-176)
mirror('MFD','Offside mirror view',(1.62,2.22,4.45),-9,176)
mirror('Pedestal','Saloon mirror view',(-.25,2.12,4.55),-9,180)
w(C+'/config/cameras.cfg',s)
for f in os.listdir(SC+'/flt'): w(f'{C}/flt/{f.lower()}',open(f'{SC}/flt/{f}',encoding='cp1252',newline=None).read())
# MSFS has no working mirrors: Asobo confirmed the documented panel.cfg feature was scrapped (DevSupport thread 18320).
# The glass is therefore a plain reflective surface, and three instrument views look back from the mirror positions.
w(C+'/panel/panel.cfg','// No gauges yet\n')
w(C+'/model/model.cfg','[model.options]\nwithExterior_showInterior=true\nwithExterior_showInterior_hideFirstLod=false\nwithInterior_forceFirstLod=true\nwithInterior_showExterior=true\n\n[models]\nnormal=BUS_E200MMC.xml\ninterior=BUS_E200MMC_INT.xml\n')
# ------------------------------------------------------------ models and textures
M=paths.STAGE2+'model/';used=set()
for f in sorted(os.listdir(M)):
  if f.endswith('.bin'): shutil.copy(M+f,C+'/model/'+f)
  if f.endswith('.gltf'):
    g=json.load(open(M+f));moving={c['target']['node'] for a in g.get('animations',[]) for c in a['channels']}
    for i in g['scenes'][g.get('scene',0)]['nodes']:
      assert i not in moving and 'matrix' not in g['nodes'][i],g['nodes'][i]['name']
      t=g['nodes'][i].get('translation',[0,0,0]);g['nodes'][i]['translation']=[t[0],t[1]-RISE,t[2]]
    for q in g['materials']:
      if q['name'].startswith('MIRROR_MAT'): q['pbrMetallicRoughness'].update(baseColorFactor=[.75,.78,.8,1],metallicFactor=1,roughnessFactor=.12)
    json.dump(g,open(C+'/model/'+f,'w'),separators=(',',':'))
    used|={os.path.basename(i['uri']) for i in json.load(open(M+f))['images']}
emis=set(json.load(open(paths.STAGE2+'emissive.json')));os.makedirs(C+'/texture',exist_ok=True)
for t in sorted(used):
  shutil.copy(paths.STAGE2+'texture/'+t,C+'/texture/'+t)
  w(f'{C}/texture/{t}.xml',f'<BitmapConfiguration><BitmapSlot>MTL_BITMAP_{"EMISSIVE" if t in emis else "DECAL0"}</BitmapSlot></BitmapConfiguration>')
w(C+'/texture/texture.cfg','[fltsim]\n')
# ------------------------------------------------------------ behaviours
esc=lambda c:c.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
BAT='(A:ELECTRICAL MASTER BATTERY:1, bool)';NAV='(L:BUS_LightMode, number) 0 >';BLINK='(L:BUS_Blink, bool)'
SIG=lambda s:f'(L:BUS_Hazard, bool) (L:BUS_Signal, number) {s} == or {BLINK} and {BAT} and'
IGN='(A:GENERAL ENG COMBUSTION:1, bool)'
# Running lights: full on their own, dimmer with the side lights, nearly out on the side that is indicating (as OMSI)
DRL=lambda s:f'{IGN} {BAT} and (L:BUS_Hazard, bool) (L:BUS_Signal, number) {s} == or if{{ 0.1 }} els{{ {NAV} if{{ 0.4 }} els{{ 1 }} }} *'
LAMP={'did_display_lowair':f'(L:BUS_Air1, number) 5.5 < (L:BUS_Air2, number) 5.5 < or {BAT} and','lights_nebelschluss':f'(L:BUS_Fog, bool) {BAT} and','lights_stand':f'{NAV} {BAT} and','lights_rueck':f'{NAV} {BAT} and','lights_abbl':f'(L:BUS_LightMode, number) 2 == {BAT} and','lights_fern':'(L:BUS_Beam, bool)',
 'lights_blinker_l':SIG(1),'lights_blinker_r':SIG(2),'lights_warnblinkgeber':f'(L:BUS_Hazard, bool) {BLINK} and {BAT} and',
 'lights_brems':f'(A:BRAKE LEFT POSITION, position) (A:BRAKE RIGHT POSITION, position) max 0.05 > {BAT} and','lights_rueckfahr':f'(L:BUS_Selector, number) 2 == {BAT} and',
 'DRL_l_full':DRL(1),'DRL_r_full':DRL(2),'front_dipped':f'(L:BUS_LightMode, number) 2 == {BAT} and','front_main':'(L:BUS_Beam, bool)','front_side':f'(L:BUS_LightMode, number) 1 == {BAT} and','front_marker':f'{NAV} {BAT} and','lights_beleuchtung_unterdeck':f'(L:BUS_LightLower, bool) {BAT} and','lights_beleuchtung_oberdeck':f'(L:BUS_LightLower, bool) {BAT} and','did_cab-light':f'(L:BUS_LightCab, bool) {BAT} and','cab_lamp':f'(L:BUS_LightCab, bool) (L:BUS_DoorLight, bool) or {BAT} and','door_lamp':f'(L:BUS_DoorLight, bool) {BAT} and',
 'did_saloon-lights-1':f'(L:BUS_LightLower, bool) {BAT} and','did_saloon-lights-2':'0','elec_busbar_main_sw':BAT,'did_engine-on':f'{IGN} {BAT} and',
 'cockpit_light_feststellbremse':f'(A:BRAKE PARKING POSITION, bool) {BAT} and','cockpit_light_batterie':f'{IGN} ! {BAT} and',
 'cockpit_tuertaster1':f'(L:BUS_DoorPos, number) 50 > {BAT} and','cockpit_tuertaster2':f'(L:BUS_DoorPos, number) 50 > {BAT} and','':f'{BAT} 0.6 *'}
LAMP['lcd']=BAT;LAMP.update({'kneel_dn':f'(L:BUS_KneelBtn, number) 0 < {BAT} and','kneel_up':f'(L:BUS_KneelBtn, number) 0 > {BAT} and'})
SPECIAL={'dashboard_display':'0','dashboard_display_bell':BAT,'dashboard_display_bell_grey':BAT,'display_symbols_disabledbell':BAT,'dashboard_button_fog_light':f'(L:BUS_Fog, bool) {BAT} and','gear_selector_d':f'(L:BUS_Selector, number) 1 == 0.9 * 0.1 + {BAT} *','gear_selector_n':f'(L:BUS_Selector, number) 0 == 0.9 * 0.1 + {BAT} *','gear_selector_r':f'(L:BUS_Selector, number) 2 == 0.9 * 0.1 + {BAT} *',
 'dashboard_door_open_display':f'(L:BUS_DoorPos, number) 2 > {BAT} and'}
n=len(DESTINATIONS)
# the sample aircraft has three batteries and engine start turns them all on, so the master switch must turn them all off
MASTER='(A:ELECTRICAL MASTER BATTERY:1, bool) ! (>L:BUS_Master, bool) '+' '.join(f'(A:ELECTRICAL MASTER BATTERY:{i}, bool) (L:BUS_Master, bool) == ! if{{ {i} (>K:TOGGLE_MASTER_BATTERY) }}' for i in(1,2,3))
CLICK={'gear_selector_d':('1 (>L:BUS_Selector, number)','Gearbox: Drive'),'gear_selector_n':('0 (>L:BUS_Selector, number)','Gearbox: Neutral'),'gear_selector_r':('2 (>L:BUS_Selector, number)','Gearbox: Reverse'),
 'dashboard_button_24a':('(L:BUS_DoorTarget, bool) ! (>L:BUS_DoorTarget, bool)','Doors: open or close'),'dashboard_button_24b':('(L:BUS_DoorTarget, bool) ! (>L:BUS_DoorTarget, bool)','Doors: open or close'),
 'dashboard_button_1':(MASTER,'Master switch'),'dashboard_button_2b':('1 (>K:ENGINE_AUTO_START)','Engine start'),'dashboard_button_2a':('1 (>K:ENGINE_AUTO_SHUTDOWN)','Engine stop'),
 'dashboard_button_5':('(L:BUS_LightCab, bool) ! (>L:BUS_LightCab, bool)','Cab light'),'dashboard_button_7':('(L:BUS_LightLower, bool) ! (>L:BUS_LightLower, bool)','Lower saloon lights'),   # button 8 is the upper saloon switch: single-deck bus, so it does nothing
 'dashboard_button_12':('(L:BUS_Hazard, bool) ! (>L:BUS_Hazard, bool)','Hazard lights'),
 'handbrake':('(L:BUS_RampPos, number) 0 <= if{ 1 (>K:PARKING_BRAKES) }','Parking brake (held on while the ramp is out)')}
# Hanover destination panel: choose on the screen, then put it on the signs
KEY='(L:BUS_Key, bool) ! (>L:BUS_Key, bool)';SEND=f'(L:BUS_Pick, number) (>L:BUS_Destination, number) (L:BUS_Sent, bool) ! (>L:BUS_Sent, bool) {KEY}'
NEXT=(f'(L:BUS_Pick, number) 1 + {n} % (>L:BUS_Pick, number) {KEY}','Next destination');PREV=(f'(L:BUS_Pick, number) {n-1} + {n} % (>L:BUS_Pick, number) {KEY}','Previous destination')
CLICK.update({'eric_key_x':PREV,'eric_key_y':NEXT,'panel_ibis2_rueck_stumm':PREV,'panel_ibis2_fortschaltung':NEXT,'eric_key_f':(SEND,'Put on the signs'),'panel_ibis2_eingabe':(SEND,'Put on the signs'),'eric_key_i':('0 (>L:BUS_Pick, number) '+SEND,'Not in Service')})
CLICK.update({f'panel_ibis2_{d}':(f'(L:BUS_Pick, number) 10 * {d} + 100 % (>L:BUS_Try, number) (L:BUS_Try, number) {n} < if{{ (L:BUS_Try, number) (>L:BUS_Pick, number) }} els{{ {d} (>L:BUS_Pick, number) }} {KEY}',f'Destination code: {d}') for d in range(10)})
# kneeling: held buttons
HOLD={'dashboard_button_22_a':('1','Kneel: hold to raise (parking brake on)'),'dashboard_button_22_b':('-1','Kneel: hold to lower (parking brake on)')}
# things that slide: mouse wheel moves them, a click opens or closes them fully
SLIDE={'cab_window_int':('L:BUS_WindowT','Cab window: wheel sets it (slowly for 1% steps), click for fully open or closed'),'drivers_blind':('L:BUS_BlindFrontT','Front sun blind: wheel sets it (slowly for 1% steps), click for fully open or closed'),'drivers_blind_side':('L:BUS_BlindSideT','Side sun blind: wheel sets it (slowly for 1% steps), click for fully open or closed')}
# clicks that also work on foot. part, model, action, tooltip, how close you must be (feet), preset
SEAT='(A:CAMERA STATE, enum) 2 == if{ (L:1:EXIT_AIRCRAFT, Bool) ! (>L:1:EXIT_AIRCRAFT, Bool) } els{ (L:1:ENTER_AIRCRAFT, Bool) ! (>L:1:ENTER_AIRCRAFT, Bool) }'
DOORS='(L:BUS_DoorTarget, bool) ! (>L:BUS_DoorTarget, bool)'
CABDOOR='(L:BUS_CabDoor, bool) ! (>L:BUS_CabDoor, bool)';CABTIP='Cab door: click opens and closes, middle click steps out of the cab';INCAB='(E:IS AVATAR, Bool) !'   # not CAMERA STATE: that still says cockpit while walking

GETIN='(L:1:ENTER_AIRCRAFT, Bool) ! (>L:1:ENTER_AIRCRAFT, Bool)'
# in the cab, middle click on the door or its latch steps out onto the platform
STEPOUT=f'{INCAB} if{{ (L:1:EXIT_AIRCRAFT_SECOND, Bool) ! (>L:1:EXIT_AIRCRAFT_SECOND, Bool) }}'
MIDDLE={k:STEPOUT for k in('cab_door_handle','cab_door_noas','cab_door_handle_out','HIT_cab_door','HIT_cab_door_top')}
# part: model, action, tooltip, then for clicks switched on by a zone: centre, size, preset. The rest are ordinary clicks.
FOOT={'int_door_button':('int',DOORS,'Emergency door button'),'cab_door_handle':('int',CABDOOR,CABTIP),'cab_door_noas':('int',CABDOOR,CABTIP),'cab_door_handle_out':('ext',CABDOOR,CABTIP),
 'ext_door_button':('ext',DOORS,'Emergency door button'),'HIT_door_in2':('ext',DOORS,'Emergency door button'),'HIT_seat_back':('ext',f'{INCAB} ! if{{ {GETIN} }}','Sit in the cab'),'HIT_cab_door_top':('ext',CABDOOR,CABTIP),
 'HIT_door_out':('ext',DOORS,'Emergency door button',(-1.25,1.0,3.28),(12,14,12),''),'HIT_door_in':('ext',DOORS,'Emergency door button',(-1.0,2.0,3.7),(10,14,10),''),
 'HIT_seat_base':('ext',GETIN,'Sit in the cab',(.7,1.3,4.08),(12,14,12),''),'HIT_cab_door':('ext',CABDOOR,CABTIP,(-.05,1.0,4.0),(12,14,12),'')}
# bells: any push rings and lights the signs until the doors open. The wheelchair push has its own bell and its own symbol on the dash
RING=lambda v,s:f'{BAT} if{{ 1 (>L:BUS_{v}, bool) (L:BUS_{s}, bool) ! (>L:BUS_{s}, bool) }}'
FOOT.update({'HIT_bells':('ext',RING('StopReq','BellN')+f' {BAT} if{{ 0 (>L:BUS_StopT, number) }}','Ring the bell'),'HIT_bell_chair':('ext',RING('StopChair','BellChairN'),'Ring the bell: wheelchair space')})
STOP_ON='(L:BUS_StopReq, bool) (L:BUS_StopChair, bool) or';STOP_FLASH='(L:BUS_StopT, number) 3 >= (L:BUS_StopT, number) 1 % 0.5 < or'
BELLS=f'(L:BUS_DoorPos, number) 0 > {BAT} ! or if{{ 0 (>L:BUS_StopReq, bool) 0 (>L:BUS_StopChair, bool) }} (L:BUS_StopReq, bool) if{{ (L:BUS_StopT, number) (L:BUS_cdt, number) + 3 min (>L:BUS_StopT, number) }} els{{ 0 (>L:BUS_StopT, number) }}'
BELL0=' '.join(f'0 (>L:BUS_{k}, bool)' for k in('StopReq','StopChair','BellN','BellChairN'))+' 0 (>L:BUS_StopT, number)'
LAMP['haltewunschlampe']=f'{STOP_ON} {BAT} and'
BELLSHOW={'dashboard_display_bell':f'(L:BUS_StopReq, bool) {STOP_FLASH} and','dashboard_display_bell_grey':f'(L:BUS_StopReq, bool) {STOP_FLASH} ! and','display_symbols_disabledbell':'(L:BUS_StopChair, bool)'}
ZONED={k:v for k,v in FOOT.items() if len(v)>3}
# Rotary controls: mouse wheel (or drag), stopping at each end. variable, last position, middle click, tooltip
KNOB={'dashboard_switch_lights':('L:BUS_LightMode',2,'(L:BUS_LightMode, number) 0 > if{ (L:BUS_Fog, bool) ! (>L:BUS_Fog, bool) }','Outside lights: wheel turns, middle click pulls out for rear fog')}
def comp(node,body): return f'\t\t<Component ID="{node}" Node="{node}">\n{body}\t\t</Component>\n'
def tpl(name,**k): return f'\t\t\t<UseTemplate Name="{name}">\n'+''.join(f'\t\t\t\t<{a}>{esc(str(v))}</{a}>\n' for a,v in k.items())+'\t\t\t</UseTemplate>\n'
def knob(nd,v,top,middle,tip):
  up=f'({v}, number) 1 + {top} min (>{v}, number)';dn=f'({v}, number) 1 - 0 max (>{v}, number)';ev=lambda e,c:f"(M:Event) '{e}' scmi 0 == if{{ {c} }}"
  both=' '.join((ev('WheelUp',up),ev('WheelDown',dn),ev('MiddleSingle',middle)))
  click=ev('LeftSingle',f'(M:RelativeX) 0 > if{{ {up} }} els{{ {dn} }}')
  drag=' '.join((ev('Lock','(M:RelativeX) (>O:_LastX)'),ev('LeftDrag',f'(M:RelativeX) (O:_LastX) - 0.25 > if{{ {up} (M:RelativeX) (>O:_LastX) }} (M:RelativeX) (O:_LastX) - -0.25 < if{{ {dn} (M:RelativeX) (>O:_LastX) }}')))
  return tpl('ASOBO_GT_MouseRect',NODE_ID=nd,CURSOR='Hand',CURSOR_DRAG_IM='Grab',TOOLTIPID=tip,MOUSEFLAGS_DEFAULT_IM='LeftSingle+MiddleSingle+WheelUp+WheelDown',MOUSEFLAGS_DRAG_IM='MiddleSingle+LeftAll+WheelUp+WheelDown+Lock+Unlock',
    CALLBACKCODE_DEFAULT_IM=both+' '+click,CALLBACKCODE_DRAG_IM=both+' '+drag)
def slide(nd,v,tip):
  # one slow notch is 1%, so any position can be set. Spin the wheel faster and each notch moves further
  ev=lambda e,c:f"(M:Event) '{e}' scmi 0 == if{{ {c} }}";last=v+'Last'
  step=f'(E:SIMULATION TIME, second) ({last}, number) - 0.05 < 8 * (E:SIMULATION TIME, second) ({last}, number) - 0.15 < 3 * max 1 max (>L:BUS_SlideStep, number) (E:SIMULATION TIME, second) (>{last}, number)'
  c=' '.join((ev('WheelUp',f'{step} ({v}, number) (L:BUS_SlideStep, number) - 0 max (>{v}, number)'),ev('WheelDown',f'{step} ({v}, number) (L:BUS_SlideStep, number) + 100 min (>{v}, number)'),ev('LeftSingle',f'({v}, number) 50 < 100 * (>{v}, number)')))
  return tpl('ASOBO_GT_MouseRect',NODE_ID=nd,CURSOR='Hand',TOOLTIPID=tip,DISABLE_INTERACTION_LOCK='True',MOUSEFLAGS='LeftSingle+WheelUp+WheelDown',CALLBACKCODE=c)
def stalk(nd):
  # signal: 0 off, 1 left, 2 right. Wheel down goes right > off > left, wheel up the other way, stopping at each end
  ev=lambda e,c:f"(M:Event) '{e}' scmi 0 == if{{ {c} }}";S_='(L:BUS_Signal, number)'
  dn=f'{S_} 2 == if{{ 0 (>L:BUS_Signal, number) }} els{{ 1 (>L:BUS_Signal, number) }}';up=f'{S_} 1 == if{{ 0 (>L:BUS_Signal, number) }} els{{ 2 (>L:BUS_Signal, number) }}'
  on='1 (>L:BUS_Flash, bool) 0.35 (>L:BUS_FlashT, number)';off='0 (>L:BUS_Flash, bool)'
  rest=' '.join((ev('LeftRelease',off),ev('WheelDown',dn),ev('WheelUp',up),ev('MiddleSingle','(L:BUS_Main, bool) ! (>L:BUS_Main, bool)')))
  return tpl('ASOBO_GT_MouseRect',NODE_ID=nd,CURSOR='Hand',TOOLTIPID='Indicators: wheel down left, up right. Click flashes main beam, middle click switches it on or off',MOUSEFLAGS_DEFAULT_IM='LeftSingle+LeftRelease+MiddleSingle+WheelUp+WheelDown',MOUSEFLAGS_DRAG_IM='LeftSingle+LeftRelease+MiddleSingle+WheelUp+WheelDown+Lock+Unlock',
    CALLBACKCODE_DEFAULT_IM=ev('LeftSingle',on)+' '+rest,CALLBACKCODE_DRAG_IM=ev('LeftSingle',on)+' '+ev('Lock',on)+' '+ev('Unlock',off)+' '+rest)
def horn(nd):
  ev=lambda e,c:f"(M:Event) '{e}' scmi 0 == if{{ {c} }}";on='1 (>L:BUS_Horn, bool)';off='0 (>L:BUS_Horn, bool)'
  return tpl('ASOBO_GT_MouseRect',NODE_ID=nd,CURSOR='Hand',TOOLTIPID='Horn',MOUSEFLAGS_DEFAULT_IM='LeftSingle+LeftRelease',MOUSEFLAGS_DRAG_IM='LeftSingle+LeftRelease+Lock+Unlock',CALLBACKCODE_DEFAULT_IM=ev('LeftSingle',on)+' '+ev('LeftRelease',off),
    CALLBACKCODE_DRAG_IM=' '.join((ev('LeftSingle',on),ev('Lock',on),ev('LeftRelease',off),ev('Unlock',off))))
def wipers(nd):
  ev=lambda e,c:f"(M:Event) '{e}' scmi 0 == if{{ {c} }}";up='(L:BUS_WiperMode, number) 1 + 3 min (>L:BUS_WiperMode, number)';dn='(L:BUS_WiperMode, number) 1 - 0 max (>L:BUS_WiperMode, number)';one='1 (>L:BUS_WipeOnce, bool)';wash='1 (>L:BUS_Wash, bool) 0.6 (>L:BUS_WashT, number)';stop='0 (>L:BUS_Wash, bool)'
  wheel=' '.join((ev('WheelUp',up),ev('WheelDown',dn),ev('LeftSingle',wash),ev('LeftRelease',stop),ev('RightSingle',one)))
  return tpl('ASOBO_GT_MouseRect',NODE_ID=nd,CURSOR='Hand',TOOLTIPID='Wipers: wheel for off, intermittent, slow, fast. Hold click to wash, right click for one wipe',MOUSEFLAGS_DEFAULT_IM='LeftSingle+LeftRelease+RightSingle+WheelUp+WheelDown',MOUSEFLAGS_DRAG_IM='LeftSingle+LeftRelease+RightSingle+WheelUp+WheelDown+Lock+Unlock',
    CALLBACKCODE_DEFAULT_IM=wheel,CALLBACKCODE_DRAG_IM=wheel+' '+ev('Lock',wash)+' '+ev('Unlock',stop))
# ------------------------------------------------------------ wheelchair ramp, folded out and in by hand
RAMPCLICK=f'''(E:SIMULATION TIME, second) (L:BUS_RampLast, number) - abs 0.4 > if{{ (E:SIMULATION TIME, second) (>L:BUS_RampLast, number)
  (L:BUS_RampOut, bool) if{{ 0 (>L:BUS_RampOut, bool) }} els{{ (A:BRAKE PARKING POSITION, bool) (L:BUS_DoorPos, number) 99 > and (A:VELOCITY BODY Z, meters per second) abs 0.1 < and if{{ 1 (>L:BUS_RampOut, bool) }} }} }}'''
def ramp(nd):
  # on foot only: as on the real bus, the driver has to get out of the cab to use it. The target is hidden from the seat
  who=INCAB+' !';ev=lambda e,c:f"(M:Event) '{e}' scmi 0 == if{{ {c} }}"
  k=lambda s,l:f'(L:BUS_RampOut, bool) if{{ (L:BUS_RampKerb, number) 0.02 {s} {l} (>L:BUS_RampKerb, number) }}'
  wheel=ev('WheelUp',f"{who} if{{ {k('+','0.2 min')} }}")+' '+ev('WheelDown',f"{who} if{{ {k('-','0 max')} }}");act=f'{who} if{{ {RAMPCLICK} }}'
  o=tpl('ASOBO_GT_MouseRect',NODE_ID=nd,CURSOR='Hand',TOOLTIPID='Wheelchair ramp: click folds it out or in (doors open, parking brake on). Wheel lifts the edge onto a kerb',DISABLE_INTERACTION_LOCK='True',MOUSERECT_IGNORE_ZTEST='True',
    MOUSEFLAGS_DEFAULT_IM='LeftSingle+WheelUp+WheelDown',MOUSEFLAGS_DRAG_IM='Lock+WheelUp+WheelDown',CALLBACKCODE_DEFAULT_IM=ev('LeftSingle',act)+' '+wheel,CALLBACKCODE_DRAG_IM=ev('Lock',act)+' '+wheel)
  return o+tpl('ASOBO_GT_Visibility_Code',VISIBILITY_CODE=who)
# Nobody drives off with it out: the parking brake goes straight back on, the doors stay open, and open doors already cut the accelerator
RAMPLOCK='(L:BUS_RampOut, bool) (L:BUS_RampPos, number) 0 > or if{ 1 (>L:BUS_DoorTarget, bool) (A:BRAKE PARKING POSITION, bool) ! if{ 1 (>K:PARKING_BRAKE_SET) } }'
# The road under its outer edge is worked out from all four springs, so it lands flat whether the bus is up, kneeling, loaded or leaning,
# and follows if the bus moves while it is out. angle = asin(drop / length), written as a series
_u=(SU.RAMP_Z+3.705169)/(2.762766+3.705169);_f=(SU.RAMP_X+1.084)/2.168;_r=(SU.RAMP_X+.941)/1.882;_c='(A:CONTACT POINT COMPRESSION:%d, percent) %.5f *'
RAMP=f'''(L:BUS_RampPos, number) (L:BUS_RampOut, bool) if{{ (L:BUS_cdt, number) 2.4 / + 1 min }} els{{ (L:BUS_cdt, number) 2.4 / - 0 max }} (>L:BUS_RampPos, number)
					(L:BUS_RampPos, number) 0 <= if{{ 0 (>L:BUS_RampKerb, number) }}
					{SU.RAMP_HINGE:.4f} {_c%(0,_u*_f)} {_c%(1,_u*(1-_f))} + {_c%(2,(1-_u)*_r)} + {_c%(3,(1-_u)*(1-_r))} + {SU.TRAVEL/100:.6f} * - (L:BUS_RampKerb, number) - {SU.RAMP_LENGTH} / 0 max 0.6 min (>L:BUS_RampSin, number)
					(L:BUS_RampSin, number) (L:BUS_RampSin, number) * (>L:BUS_RampSq, number)
					(L:BUS_RampSq, number) 0.0446 * 0.075 + (L:BUS_RampSq, number) * 0.16667 + (L:BUS_RampSq, number) * 1 + (L:BUS_RampSin, number) * 57.29578 * {180-SU.RAMP_LIP:.3f} + (>L:BUS_RampAim, number)
					(L:BUS_RampAim, number) (L:BUS_RampAngle, number) - (L:BUS_cdt, number) 5 * 1 min * (L:BUS_RampAngle, number) + (>L:BUS_RampAngle, number)
					(L:BUS_RampPos, number) (L:BUS_RampPos, number) * 3 (L:BUS_RampPos, number) 2 * - * (L:BUS_RampAngle, number) * {SU.RAMP_TURN/100} / (>L:BUS_RampTurn, number)'''
RAMP0=' '.join(f'0 (>L:BUS_Ramp{k}, number)' for k in('Pos','Last','Kerb','Turn'))+' 200 (>L:BUS_RampAngle, number) 0 (>L:BUS_RampOut, bool)'
def foot_click(nd,code,tip):
  # IGNORE_ZTEST: without it MSFS drops the click when it thinks something visible is in front, as with invisible targets on a door
  ev=lambda e,c:f"(M:Event) '{e}' scmi 0 == if{{ {c} }}"
  c=ev('LeftSingle',code)+(' '+ev('MiddleSingle',MIDDLE[nd]) if nd in MIDDLE else '');fl='LeftSingle'+('+MiddleSingle' if nd in MIDDLE else '')
  # in MSFS's other mouse mode a left click arrives as 'Lock', as in Asobo's own left-click template
  dc,df=(f"(M:Event) 'MiddleSingle' scmi 0 == if{{ {MIDDLE[nd]} }} els{{ {code} }}",'Lock+MiddleSingle') if nd in MIDDLE else (code,'Lock')
  o=tpl('ASOBO_GT_MouseRect',NODE_ID=nd,CURSOR='Hand',TOOLTIPID=tip,DISABLE_INTERACTION_LOCK='True',MOUSERECT_IGNORE_ZTEST='True' if nd.startswith('HIT_') else 'False',MOUSEFLAGS_DEFAULT_IM=fl,MOUSEFLAGS_DRAG_IM=df,CALLBACKCODE_DEFAULT_IM=c,CALLBACKCODE_DRAG_IM=dc)
  # the seat cushion would cover the whole cab from the driver's own eyes, so it is hidden there. Nothing else is
  return o+(tpl('ASOBO_GT_Visibility_Code',VISIBILITY_CODE=INCAB+' !') if nd=='HIT_seat_base' else '')
def anim(name,code,wrap=False): return f'\t\t<Component ID="ANIM_{name}">\n'+tpl('ASOBO_GT_Anim_Code',ANIM_NAME=name,ANIM_CODE=code,**({'ANIM_WRAP':'TRUE'} if wrap else {}))+'\t\t</Component>\n'
lamps=json.load(open(paths.STAGE2+'lamps.json'))
def nodes(f): return {q.get('name') for q in json.load(open(M+f))['nodes'] if 'mesh' in q}
def parts(model,have):
  o=''
  for nd in sorted(have):
    b=''
    if nd.startswith('dest_'):
      b+=tpl('ASOBO_GT_Visibility_Code',VISIBILITY_CODE=f'(L:BUS_Destination, number) {int(nd[5:])} ==')+tpl('ASOBO_GT_Material_Emissive_Code',EMISSIVE_CODE=BAT)
    elif nd in lamps:
      v=[x for x in lamps[nd]['vars'] if x is not None];code=SPECIAL.get(nd) or (LAMP.get(v[0],'0') if v else '0')
      if nd.startswith('dashboard_indicator_'): code+=f' (L:BUS_SweepT, number) 0 > {BAT} and or'   # bulb check at switch-on
      b+=tpl('ASOBO_GT_Material_Emissive_Code',EMISSIVE_CODE=code)
    if nd in('ext_lights_brake_115','ext_lights_indicator_left_rear_115','ext_lights_indicator_right_rear_115') or nd.startswith('ext_lights_front_'): b+=tpl('ASOBO_GT_Visibility_Code',VISIBILITY_CODE=LAMP[lamps[nd]['vars'][0]])
    if nd in BELLSHOW: b+=tpl('ASOBO_GT_Visibility_Code',VISIBILITY_CODE=f'{BELLSHOW[nd]} {BAT} and')
    if model=='int' and nd in CLICK: b+=tpl('ASOBO_GT_Interaction_LeftSingle_Code',NODE_ID=nd,LEFT_SINGLE_CODE=CLICK[nd][0],TOOLTIPID=CLICK[nd][1])
    if nd.startswith('lcd_'): b+=tpl('ASOBO_GT_Visibility_Code',VISIBILITY_CODE=f'(L:BUS_Pick, number) (L:BUS_Destination, number) == {BAT} and' if nd=='lcd_ok' else f'(L:BUS_Pick, number) {int(nd[4:])} == {BAT} and')
    if model=='int' and nd in HOLD: b+=tpl('ASOBO_GT_Interaction_LeftSingle_Leave_Code',NODE_ID=nd,TOOLTIPID=HOLD[nd][1],LEFT_SINGLE_CODE=f'{HOLD[nd][0]} (>L:BUS_KneelBtn, number)',LEFT_LEAVE_CODE='0 (>L:BUS_KneelBtn, number)')
    if model=='int' and nd=='indicator_stalk': b+=stalk(nd)
    if model=='ext' and nd=='HIT_ramp': b+=ramp(nd)
    if model=='int' and nd=='HIT_horn': b+=horn(nd)
    if model=='int' and nd=='HIT_wiper': b+=wipers(nd)
    if model=='int' and nd in SLIDE: b+=slide(nd,*SLIDE[nd])
    if model=='int' and nd in KNOB: b+=knob(nd,*KNOB[nd])
    if b: o+=comp(nd,b)
  foot=''.join(comp(nd,foot_click(nd,v[1],v[2])).replace(f'ID="{nd}"',f'ID="BUS_{nd.upper()}"') for nd,v in FOOT.items() if v[0]==model)
  return o+f'\t\t<Component ID="INTERACTIONS">\n{foot}\t\t</Component>\n'
CONTROLS='''\t\t<Component ID="BUS_Controls">
			<UseTemplate Name="ASOBO_GT_Update">
				<UPDATE_ONCE>True</UPDATE_ONCE>
				<UPDATE_CODE>
					0 (&gt;L:BUS_DoorTarget, bool) 0 (&gt;L:BUS_DoorPos, number) 0 (&gt;L:BUS_Hazard, bool) 0 (&gt;L:BUS_Signal, number) 0 (&gt;L:BUS_Destination, number)
					(E:SIMULATION TIME, second) (&gt;L:BUS_LastT, number) 0 (&gt;L:BUS_BlinkT, number) 0 (&gt;L:BUS_Blink, bool)
					@AIRSTART@
					@RAMP0@ @BELL0@
					0 (&gt;L:BUS_Pick, number) 0 (&gt;L:BUS_Key, bool) 0 (&gt;L:BUS_Sent, bool) 0 (&gt;L:BUS_CabDoor, bool) @MOVE0@
					0 (&gt;L:BUS_LightMode, number) 0 (&gt;L:BUS_LastBeam, bool) 0 (&gt;L:BUS_LastTaxi, bool) 0 (&gt;L:BUS_Fog, bool) -1 (&gt;L:BUS_LastInside1, number) -1 (&gt;L:BUS_LastInside2, number) -1 (&gt;L:BUS_LastInside3, number) 0 (&gt;L:BUS_DoorLightT, number) 0 (&gt;L:BUS_DoorLight, bool) 0 (&gt;L:BUS_LightCab, bool) 0 (&gt;L:BUS_LightLower, bool)
					0 (&gt;L:BUS_Horn, bool) 0 (&gt;L:BUS_Wash, bool) 0 (&gt;L:BUS_WashT, number) 0 (&gt;L:BUS_WashMore, number) 0 (&gt;L:BUS_WiperMode, number) 0 (&gt;L:BUS_WipeOnce, bool) 0 (&gt;L:BUS_WipeRun, bool) 0 (&gt;L:BUS_WipeR, number) 0 (&gt;L:BUS_WipeL, number) 0 (&gt;L:BUS_WipeN, bool) 0 (&gt;L:BUS_Main, bool) 0 (&gt;L:BUS_Flash, bool) 0 (&gt;L:BUS_FlashT, number) 0 (&gt;L:BUS_FlashHeld, number) 0 (&gt;L:BUS_Beam, bool) 0 (&gt;L:BUS_BeamWas, bool) 1 (&gt;L:BUS_BeamWait, number) 50 (&gt;L:BUS_StalkPos, number) 0 24 (&gt;K:2:LIGHT_POTENTIOMETER_SET) 0 25 (&gt;K:2:LIGHT_POTENTIOMETER_SET) 0 (&gt;L:BUS_TurnWas1, bool) 0 (&gt;L:BUS_TurnWas2, bool) 0 (&gt;L:BUS_SweepT, number) 0 (&gt;L:BUS_Sweep, number) (A:ELECTRICAL MASTER BATTERY:1, bool) (&gt;L:BUS_LastBattery, bool)
					(A:FLAPS HANDLE INDEX, number) (&gt;L:BUS_LastFlaps, number)
					(A:SPOILERS HANDLE POSITION, percent) 50 &gt; (&gt;L:BUS_LastSpoiler, bool)
				</UPDATE_CODE>
			</UseTemplate>
			<UseTemplate Name="ASOBO_GT_Update">
				<FREQUENCY>60</FREQUENCY>
				<UPDATE_CODE>
					(E:SIMULATION TIME, second) (L:BUS_LastT, number) - 0 max 0.25 min (&gt;L:BUS_cdt, number)
					(E:SIMULATION TIME, second) (&gt;L:BUS_LastT, number)
					(L:BUS_Hazard, bool) (L:BUS_Signal, number) 0 &gt; or if{
						(L:BUS_BlinkT, number) (L:BUS_cdt, number) + 1.1 % (&gt;L:BUS_BlinkT, number)
						(L:BUS_BlinkT, number) 0.65 &lt; (&gt;L:BUS_Blink, bool)
					} els{ 0 (&gt;L:BUS_BlinkT, number) 0 (&gt;L:BUS_Blink, bool) }
					@RAMPLOCK@
@AIR@					(L:BUS_SweepT, number) (L:BUS_cdt, number) - 0 max (&gt;L:BUS_SweepT, number)
					(A:ELECTRICAL MASTER BATTERY:1, bool) (L:BUS_LastBattery, bool) ! and if{ 2.4 (&gt;L:BUS_SweepT, number) }
					(A:ELECTRICAL MASTER BATTERY:1, bool) (&gt;L:BUS_LastBattery, bool)
					1 (L:BUS_SweepT, number) 1.2 - abs 1.2 / - 0 max 100 * (&gt;L:BUS_Sweep, number)
					(L:BUS_LightMode, number) 0 == if{ 0 (&gt;L:BUS_Fog, bool) }
					(L:BUS_DoorPos, number) 0 &gt; if{ 2 (&gt;L:BUS_DoorLightT, number) } els{ (L:BUS_DoorLightT, number) (L:BUS_cdt, number) - 0 max (&gt;L:BUS_DoorLightT, number) }
					(L:BUS_DoorLightT, number) 0 &gt; (L:BUS_LightMode, number) 0 &gt; and (&gt;L:BUS_DoorLight, bool)
@INSIDE@@TURN@@BEAM@@WIPE@					(L:BUS_LightMode, number) 2 == (L:BUS_LastBeam, bool) == ! if{
						(L:BUS_LightMode, number) 2 == (&gt;L:BUS_LastBeam, bool)
						100 1 (&gt;K:2:LIGHT_POTENTIOMETER_SET)
						1 (L:BUS_LastBeam, bool) (&gt;K:2:TAXI_LIGHTS_SET)
					}
					(A:LIGHT TAXI:1, bool) (L:BUS_LastTaxi, bool) == ! if{
						(A:LIGHT TAXI:1, bool) (&gt;L:BUS_LastTaxi, bool)
						(L:BUS_LastTaxi, bool) if{ 2 (&gt;L:BUS_LightMode, number) } els{ (L:BUS_LightMode, number) 2 == if{ 0 (&gt;L:BUS_LightMode, number) } }
					}
					(A:FLAPS HANDLE INDEX, number) (L:BUS_LastFlaps, number) == ! if{
						(A:FLAPS HANDLE INDEX, number) (&gt;L:BUS_LastFlaps, number)
						(L:BUS_LastFlaps, number) (&gt;L:BUS_Selector, number)
					}
					(A:SPOILERS HANDLE POSITION, percent) 50 &gt; (L:BUS_LastSpoiler, bool) == ! if{
						(A:SPOILERS HANDLE POSITION, percent) 50 &gt; (&gt;L:BUS_LastSpoiler, bool)
						(L:BUS_LastSpoiler, bool) (&gt;L:BUS_DoorTarget, bool)
					}
					@RAMPLOCK@
					(L:BUS_DoorTarget, bool) (A:VELOCITY BODY Z, meters per second) abs 1 &lt; and if{
						(L:BUS_DoorPos, number) (L:BUS_cdt, number) 47 * + 100 min (&gt;L:BUS_DoorPos, number)
					}
					(L:BUS_DoorTarget, bool) ! if{ (L:BUS_DoorPos, number) (L:BUS_cdt, number) 50 * - 0 max (&gt;L:BUS_DoorPos, number) }
					@RAMP@
					@BELLS@
				</UPDATE_CODE>
			</UseTemplate>
		</Component>
'''
# main beam: middle click on the stalk switches it, and it only shows with the headlights on dipped. A flash works any time the power is on, for
# as long as the stalk is held (at least 0.35 s, and never more than 5 s in case the release is missed). MSFS's own landing light key still switches it.
BEAM=f'''(L:BUS_Flash, bool) if{{ (L:BUS_FlashHeld, number) (L:BUS_cdt, number) + (>L:BUS_FlashHeld, number) (L:BUS_FlashHeld, number) 5 < if{{ (L:BUS_FlashT, number) 0.1 max (>L:BUS_FlashT, number) }} els{{ 0 (>L:BUS_Flash, bool) }} }} els{{ 0 (>L:BUS_FlashHeld, number) }}
					(L:BUS_FlashT, number) (L:BUS_cdt, number) - 0 max (>L:BUS_FlashT, number)
					(L:BUS_BeamWait, number) (L:BUS_cdt, number) - 0 max (>L:BUS_BeamWait, number)
					(L:BUS_BeamWait, number) 0 == (A:LIGHT LANDING:1, bool) (L:BUS_Beam, bool) == ! and if{{ (A:LIGHT LANDING:1, bool) (>L:BUS_Main, bool) }}
					(L:BUS_LightMode, number) 2 == ! if{{ 0 (>L:BUS_Main, bool) }}
					(L:BUS_Main, bool) (L:BUS_FlashT, number) 0 > or {BAT} and (>L:BUS_Beam, bool)
					(L:BUS_BeamWait, number) 0 == (L:BUS_Beam, bool) (L:BUS_BeamWas, bool) == ! or (A:LIGHT LANDING:1, bool) (L:BUS_Beam, bool) == ! and if{{ 100 1 (>K:2:LIGHT_POTENTIOMETER_SET) 1 (L:BUS_Beam, bool) (>K:2:LANDING_LIGHTS_SET) 0.4 (>L:BUS_BeamWait, number) }}
					(L:BUS_Beam, bool) (>L:BUS_BeamWas, bool)
					(L:BUS_Signal, number) 1 == if{{ 0 }} els{{ (L:BUS_Signal, number) 2 == if{{ 100 }} els{{ 50 }} }} (L:BUS_StalkPos, number) - (L:BUS_cdt, number) 500 * min (L:BUS_cdt, number) -500 * max (L:BUS_StalkPos, number) + (>L:BUS_StalkPos, number)
'''
# wipers, as OMSI has them. The right arm leads and waits at the top until the left arm is on its way back, so they never touch.
# WipeR and WipeL run 0 to 1 going up and 1 to 2 coming back. A wipe always finishes, unless the power is off
WAVE=lambda v:f'(L:BUS_{v}, number) 1 > if{{ 2 (L:BUS_{v}, number) - }} els{{ (L:BUS_{v}, number) }} (>L:BUS_WipeX, number) (L:BUS_WipeX, number) (L:BUS_WipeX, number) * 3 (L:BUS_WipeX, number) 2 * - * 100 * (>L:BUS_{v}Pos, number)'
WIPE=f'''(L:BUS_Horn, bool) if{{ (L:BUS_HornT, number) (L:BUS_cdt, number) + (>L:BUS_HornT, number) (L:BUS_HornT, number) 10 > if{{ 0 (>L:BUS_Horn, bool) }} }} els{{ 0 (>L:BUS_HornT, number) }}
					(L:BUS_Wash, bool) if{{ (L:BUS_WashHeld, number) (L:BUS_cdt, number) + (>L:BUS_WashHeld, number) (L:BUS_WashHeld, number) 10 > if{{ 0 (>L:BUS_Wash, bool) }} els{{ (L:BUS_WashT, number) 0.1 max (>L:BUS_WashT, number) }} }} els{{ 0 (>L:BUS_WashHeld, number) }}
					{BAT} if{{
						(L:BUS_WashT, number) 0 > if{{ 2 (>L:BUS_WashMore, number) (L:BUS_WashT, number) (L:BUS_cdt, number) - 0 max (>L:BUS_WashT, number) }}
						(L:BUS_WiperMode, number) 1 == if{{ (L:BUS_WipeT, number) (L:BUS_cdt, number) + (>L:BUS_WipeT, number) }} els{{ 99 (>L:BUS_WipeT, number) }}
						(L:BUS_WipeRun, bool) ! (L:BUS_WiperMode, number) 2 >= (L:BUS_WipeOnce, bool) or (L:BUS_WashMore, number) 0 > or (L:BUS_WiperMode, number) 1 == (L:BUS_WipeT, number) 6 > and or and if{{
							(L:BUS_WashMore, number) 1 - 0 max (>L:BUS_WashMore, number) 1 (>L:BUS_WipeRun, bool) 0 (>L:BUS_WipeOnce, bool) 0 (>L:BUS_WipeT, number) (L:BUS_WipeN, bool) ! (>L:BUS_WipeN, bool)
						}}
						(L:BUS_WiperMode, number) 3 == if{{ 1.114 }} els{{ 0.796 }} (L:BUS_cdt, number) * (>L:BUS_WipeStep, number)
						(L:BUS_WipeR, number) 1 > (L:BUS_WipeR, number) 1.1 < and (L:BUS_WipeL, number) 1.1 < and (>L:BUS_WipeHold, bool)
						(L:BUS_WipeRun, bool) (L:BUS_WipeHold, bool) ! and if{{ (L:BUS_WipeR, number) (L:BUS_WipeStep, number) + (>L:BUS_WipeR, number) }}
						(L:BUS_WipeR, number) 0.2 > (L:BUS_WipeL, number) 0 > or if{{ (L:BUS_WipeL, number) (L:BUS_WipeStep, number) + 2 min (>L:BUS_WipeL, number) }}
						(L:BUS_WipeR, number) 2 >= if{{ 0 (>L:BUS_WipeR, number) 0 (>L:BUS_WipeL, number) 0 (>L:BUS_WipeRun, bool) }}
					}}
					{WAVE('WipeR')} {WAVE('WipeL')}
'''
CONTROLS=CONTROLS.replace('@WIPE@','\t\t\t\t\t'+esc(WIPE))
CONTROLS=CONTROLS.replace('@BEAM@','\t\t\t\t\t'+esc(BEAM))
# indicator light sources follow the lamps. Engine start can switch a beacon on by itself, so the real switch is checked, not our own note of it
CONTROLS=CONTROLS.replace('@TURN@',''.join(f'''\t\t\t\t\t{esc(SIG(i))} (&gt;L:BUS_Turn{i}, bool)
					(A:LIGHT {n}:1, bool) (L:BUS_Turn{i}, bool) == ! if{{ 100 1 (&gt;K:2:LIGHT_POTENTIOMETER_SET) 1 (L:BUS_Turn{i}, bool) (&gt;K:2:{ev}) }}
					(L:BUS_Turn{i}, bool) (L:BUS_TurnWas{i}, bool) == ! if{{ (L:BUS_Turn{i}, bool) (&gt;L:BUS_TurnWas{i}, bool) (L:BUS_Turn{i}, bool) 100 * {23+i} (&gt;K:2:LIGHT_POTENTIOMETER_SET) }}
''' for i,n,ev in((1,'BEACON','BEACON_LIGHTS_SET'),(2,'STROBE','STROBES_SET')))+''.join(f'''\t\t\t\t\t{esc(LAMP[v])} (&gt;L:BUS_RearLamp{i}, bool)
					(A:LIGHT NAV:{i}, bool) (L:BUS_RearLamp{i}, bool) == ! if{{ 100 1 (&gt;K:2:LIGHT_POTENTIOMETER_SET) {i} (L:BUS_RearLamp{i}, bool) (&gt;K:2:NAV_LIGHTS_SET) }}
''' for i,v in((1,'lights_rueck'),(2,'lights_brems'),(3,'lights_rueckfahr'),(4,'lights_nebelschluss'))))
# switch the light sources inside only when something changes
CONTROLS=CONTROLS.replace('@INSIDE@',''.join(f'''\t\t\t\t\t{code} (L:BUS_LastInside{i}, number) == ! if{{
						{code} (&gt;L:BUS_LastInside{i}, number)
						100 1 (&gt;K:2:LIGHT_POTENTIOMETER_SET)
						1 (L:BUS_LastInside{i}, number) (&gt;K:2:{GROUPS[i][1]}_LIGHTS_SET)
					}}
''' for i,code in((1,'(L:BUS_LightCab, bool) (L:BUS_DoorLight, bool) or'),(2,'(L:BUS_DoorLight, bool)'),(3,'(L:BUS_LightLower, bool)'))))
# ------------------------------------------------------------ air system: two tanks, in bar
# The compressor is driven by the engine, so nothing goes in unless the engine is firing and really turning.
# Compressor output and tank size are OMSI's: 0.45 g of air per engine turn into 160 litres. The amounts used are estimates.
AIR_START='''9.2 6.2 (A:GENERAL ENG COMBUSTION:1, bool) ? (>L:BUS_Air1, number) (L:BUS_Air1, number) 0.2 - (>L:BUS_Air2, number) 1 (>L:BUS_Compressor, bool)
					(A:BRAKE PARKING POSITION, bool) (>L:BUS_AirPark, bool) 0 (>L:BUS_AirBrake, number) 0 (>L:BUS_AirDoor, bool)'''
AIR='''(L:BUS_Air1, number) 9.5 > (L:BUS_Air2, number) 9.5 > and if{ 0 (>L:BUS_Compressor, bool) }
					(L:BUS_Air1, number) 8 < (L:BUS_Air2, number) 8 < or if{ 1 (>L:BUS_Compressor, bool) }
					(L:BUS_Compressor, bool) (A:GENERAL ENG COMBUSTION:1, bool) and (A:GENERAL ENG RPM:1, rpm) 100 > and if{
						(L:BUS_RPM, number) 60 / 0.00236 * (L:BUS_cdt, number) * (>L:BUS_AirIn, number)
						(L:BUS_Air1, number) (L:BUS_AirIn, number) + 9.6 min (>L:BUS_Air1, number) (L:BUS_Air2, number) (L:BUS_AirIn, number) + 9.6 min (>L:BUS_Air2, number)
					}
					(A:BRAKE LEFT POSITION, position) (A:BRAKE RIGHT POSITION, position) max (>L:BUS_AirPedal, number)
					(L:BUS_AirPedal, number) (L:BUS_AirBrake, number) - 0 max 0.25 * (>L:BUS_AirUse, number)
					(L:BUS_AirPedal, number) (>L:BUS_AirBrake, number)
					(L:BUS_DoorTarget, bool) (L:BUS_AirDoor, bool) == ! if{ (L:BUS_DoorTarget, bool) (>L:BUS_AirDoor, bool) (L:BUS_Air2, number) 0.15 - (>L:BUS_Air2, number) }
					(A:BRAKE PARKING POSITION, bool) (L:BUS_AirPark, bool) == ! if{
						(A:BRAKE PARKING POSITION, bool) (>L:BUS_AirPark, bool)
						(L:BUS_AirPark, bool) ! if{ (L:BUS_Air1, number) 0.2 - (>L:BUS_Air1, number) }
					}
					(L:BUS_Air1, number) (L:BUS_AirUse, number) - (L:BUS_cdt, number) 0.0004 * - 0 max (>L:BUS_Air1, number)
					(L:BUS_Air2, number) (L:BUS_AirUse, number) - (L:BUS_cdt, number) 0.0006 * - 0 max (>L:BUS_Air2, number)
'''
CONTROLS=CONTROLS.replace('@RAMP0@',esc(RAMP0)).replace('@RAMPLOCK@',esc(RAMPLOCK)).replace('@RAMP@',esc(RAMP)).replace('@BELL0@',esc(BELL0)).replace('@BELLS@',esc(BELLS))
MOVES={'CabDoor':('(L:BUS_CabDoor, bool) 100 *',85),'Window':('(L:BUS_WindowT, number)',60),'BlindFront':('(L:BUS_BlindFrontT, number)',70),'BlindSide':('(L:BUS_BlindSideT, number)',70)}   # target, % per second
MOVE0=' '.join(f'0 (>L:BUS_{k}Pos, number)'+('' if k=='CabDoor' else f' 0 (>L:BUS_{k}T, number)') for k in MOVES)
MOVE='\n\t\t\t\t\t'.join(f'{t} (L:BUS_{k}Pos, number) - (L:BUS_cdt, number) {r_} * min (L:BUS_cdt, number) -{r_} * max (L:BUS_{k}Pos, number) + (>L:BUS_{k}Pos, number)' for k,(t,r_) in MOVES.items())
CONTROLS=CONTROLS.replace('@MOVE0@',esc(MOVE0)).replace('@AIR@','\t\t\t\t\t'+esc(MOVE)+'\n@AIR@')
CONTROLS=CONTROLS.replace('@AIRSTART@',esc(AIR_START)).replace('@AIR@','\t\t\t\t\t'+esc(AIR))
# ------------------------------------------------------------ sounds
import sounds
if not os.path.exists(paths.SOUNDS+'bus_road.wav') or os.path.getmtime(paths.SOUNDS+'bus_road.wav')<os.path.getmtime(sounds.__file__): sounds.convert(paths.SOUNDS)
os.makedirs(C+'/sound',exist_ok=True)
for f in os.listdir(paths.SOUNDS): shutil.copy(paths.SOUNDS+f,C+'/sound/'+f)
w(C+'/sound/sound.xml',sounds.xml())
first,run=sounds.triggers(f'{BLINK} {BAT} and')
# same update as the lights and doors, so a sound and what it belongs to always change together
a_,b_=CONTROLS.split('</UPDATE_CODE>',1);CONTROLS=a_+'\t'+esc(first)+'\n\t\t\t\t</UPDATE_CODE>'+b_
k_=CONTROLS.rindex('</UPDATE_CODE>');CONTROLS=CONTROLS[:k_].rstrip('\t')+'\t\t\t\t\t'+esc(run)+'\n\t\t\t\t'+CONTROLS[k_:]
# The platform point sits 5 cm above the solid floor (.43). At 19 and 32 cm the driver ended up on the road (31 Dec); a working add-on uses 6 cm.
# places for the driver: his feet in the cab, the front platform (facing the doors) and the start point outside the doors (facing the bus)
MARKERS={'PILOT_0':(.70,.865,4.5),'BUS_Platform':(-.65,.48,4.3,0,.70711,0,.70711),'BUS_Outside':(-2.95,.35,4.1,0,-.70711,0,.70711)}
# where each sound comes from
for f in sorted(os.listdir(C+'/model')):
  if f.endswith('.gltf'):
    g=json.load(open(C+'/model/'+f))
    for n_,(x,y,z,*q_) in {**sounds.PLACES,**MARKERS}.items(): g['scenes'][g.get('scene',0)]['nodes'].append(len(g['nodes']));g['nodes'].append({'name':n_,'translation':[-x,y-RISE,z],**({'rotation':q_} if q_ else {}),'extensions':{'ASOBO_unique_id':{'id':n_}}})
    json.dump(g,open(C+'/model/'+f,'w'),separators=(',',':'))
STEER='(A:RUDDER POSITION, position) 50 * 50 +';DOOR='(L:BUS_DoorPos, number)'
drv=open(paths.DRIVETRAIN,encoding='utf-8').read()
# Must be <Behaviors>. <ModelBehaviors> is for template files, and MSFS silently ignores it here.
def model(guid,lods,body): return f'''<?xml version="1.0" encoding="utf-8"?>
<ModelInfo guid="{{{guid}}}" version="1.1">
	<LODS>
'''+''.join(f'\t\t<LOD minSize="{m_}" ModelFile="{f}"/>\n' for f,m_ in lods)+f'''	</LODS>
	<Behaviors>
		<Include ModelBehaviorFile="Asobo\\Generic.xml"/>
{body}	</Behaviors>
</ModelInfo>
'''
# walking around: MSFS only lets a click through while the avatar is inside that click's zone. right, up, forward in feet
w(C+'/navigation_graph/navigation_graph_cargo.cfg',NAV_GRAPH)
nd_=['[VERSION]\nmajor = 1\nminor = 0\n','[MainGraph.0]\nnodes = '+', '.join('BUS_'+k.upper() for k in ZONED)+'\ncoordinate_system = relative\n']
for i,(k,(_,_,_,(x,y,z),vol,kind_)) in enumerate(ZONED.items()):
  nd_.append(f'[Node.{i}]\nname = BUS_{k.upper()}\ncoordinate_system = relative\npos = {x*FT:.3f}, {(y-RISE)*FT:.3f}, {z*FT:.3f}\npbh = 0, 0, 0\ntag = NONE\ninteractiveVolume = {vol[0]}, {vol[1]}, {vol[2]}\ninteractiveVolumeOffset = 0, 0, 0\nmouserectLinked = INTERACTIONS:BUS_{k.upper()}\ninteractionFile.0 = InteractionsPreset\\Asobo\\Preflight\\Simple_preflight_interaction{kind_}\n')
w(C+'/navigation_graph/navigation_graph_preflight.cfg','\n'.join(nd_))
# Getting out of the cab. MSFS places every exit point once, as the bus loads, so a point that moves is no use (tried 31 Dec 23:00), and its own
# seat always leads to SPAWN_EXTERIOR, which is also where a flight starts on foot. So the bus has its own seat with two ways out: the normal one
# (start of a flight, Shift+C) outside the doors, and the cab door's onto the platform. MSFS starts a flight on foot through the seat's normal exit, so
# that one cannot lead to the platform. The first try (31 Dec 19:10) crashed the sim while loading: no marker for the seat and no weight entry.
# If this one ever does the same, deleting navigation_graph_pilot.cfg is enough to go back to MSFS's own seat.
P3=lambda x,y,z:f'{x*FT:.3f}, {(y-RISE)*FT:.3f}, {z*FT:.3f}'
SEATNAME='SEAT_BUS_E200MMC_Cab'
def point(i,name,tag,node,turn,*more): return f'[Node.{i}]\nname = {name}\ntag = {tag}\nmodelNode = {node}\npos = {P3(*MARKERS[node][:3])}\npbh = 0, 0, {turn}\n'+''.join(q+'\n' for q in more)+'\n'
w(C+'/navigation_graph/navigation_graph_pilot.cfg','[VERSION]\nmajor = 1\nminor = 0\n\n[MainGraph.0]\nnodes = BUS_DRIVER, BUS_START, BUS_STEPOUT\ncoordinate_system = relative\n\n'
  +point(0,'BUS_DRIVER','PILOT_SEAT','PILOT_0',0,'massSection = BUS_DRIVER_WEIGHT','interactiveObject = '+SEATNAME)
  +point(1,'BUS_START','SPAWN_EXTERIOR','BUS_Outside',90,'projectOnGround = 0')+point(2,'BUS_STEPOUT','SPAWN_EXTERIOR_SECOND','BUS_Platform',270,'projectOnGround = 0')
  # named but left out of the graph's massSections on purpose: listing it would let MSFS reset the passenger weights
  +'[MassSection.0]\nname = BUS_DRIVER_WEIGHT\nstationLoadName = Front\nmaxMass = 200\nfillProportion = 1\n')
SEATDIR=f'{OUT}/PackageSources/SimObjects/AirplaneParts/{OBJ}_Seat'
w(SEATDIR+'/sim.cfg',f'[version]\nmajor = 1\nminor = 0\n\n[fltsim.0]\ntitle = {SEATNAME}\n\n[interactionmgr.0]\ngraph = navigation_graph_seat_bus.cfg\n\n[general]\ncategory = SimpleObjectSim\n')
w(SEATDIR+'/model/model.cfg','[models]\nnormal=\n')
PRE='FilePath:InteractionsPreset\\Asobo\\Seat\\Seat_pilot_'
w(SEATDIR+'/navigation_graph/navigation_graph_seat_bus.cfg',f'[version]\nmajor = 1\nminor = 0\n\n[maingraph]\nnodes = PILOT\n\n[node.0]\nname = PILOT\npos = 0, 0, 0\ntag = PILOT\n'
  f'interactionFile.0 = {PRE}enter#Param:INTERACTION_NAME:SIT_REMOTELY,VARIABLE_TRIGGER:ENTER_AIRCRAFT,ANIMATION_SIT:IDLES_Leaned\ninteractionFile.1 = {PRE}exit#Param:INTERACTION_NAME:EXIT_REMOTELY,VARIABLE_TRIGGER:EXIT_AIRCRAFT,TAG_TELEPORT:SPAWN_EXTERIOR\n'
  f'interactionFile.2 = {PRE}exit#Param:INTERACTION_NAME:EXIT_REMOTELY_SECOND,VARIABLE_TRIGGER:EXIT_AIRCRAFT_SECOND,TAG_TELEPORT:SPAWN_EXTERIOR_SECOND\n')
s_=open(C+'/config/aircraft.cfg',encoding='utf-8',newline=None).read()
w(C+'/config/aircraft.cfg',s_.rstrip()+'\n\n[INTERACTIONMGR.0]\ngraph = navigation_graph_preflight.cfg\n')
# ------------------------------------------------------------ kneeling: the front sinks 80 mm (Alexander Dennis: first step 320 mm, 240 mm knelt)
# MSFS cannot let air out of a spring, so extra weight is put over the front axle instead: the front passenger area sits right above it.
# 80 mm needs 80/120 of the weight the front axle carries at maximum gross weight. Changes made on the tablet while knelt are kept.
KNEEL_LB=round(.08/SU.STATIC*SU.GROSS_KG*2.20462*(-3.51+12.156)/(9.064+12.156));ST='PAYLOAD STATION WEIGHT:1, pounds'
KNEEL=f'''(E:SIMULATION TIME, second) (L:BUS_KneelLast, number) - 0 max 0.3 min (>L:BUS_KneelDt, number) (E:SIMULATION TIME, second) (>L:BUS_KneelLast, number)
					(L:BUS_Kneel, number) (>L:BUS_KneelWas, number) 0 (>L:BUS_KneelMove, number)
					(A:BRAKE PARKING POSITION, bool) {BAT} and (A:VELOCITY BODY Z, meters per second) abs 0.1 < and if{{
						(L:BUS_KneelBtn, number) 0 < (A:CONTACT POINT COMPRESSION:0, percent) 96 < and (A:CONTACT POINT COMPRESSION:1, percent) 96 < and if{{ (L:BUS_Kneel, number) (L:BUS_KneelDt, number) 5 / + 1 min (>L:BUS_Kneel, number) }}
						(L:BUS_KneelBtn, number) 0 > (L:BUS_Air2, number) 5 > and if{{ (L:BUS_Kneel, number) (L:BUS_KneelDt, number) 2.5 / - 0 max (>L:BUS_Kneel, number) }}
					}}
					(A:BRAKE PARKING POSITION, bool) ! (L:BUS_Air2, number) 5 > and if{{ (L:BUS_Kneel, number) (L:BUS_KneelDt, number) 2.5 / - 0 max (>L:BUS_Kneel, number) }}
					(L:BUS_Kneel, number) (L:BUS_KneelWas, number) > if{{ -1 (>L:BUS_KneelMove, number) }}
					(L:BUS_Kneel, number) (L:BUS_KneelWas, number) < if{{ 1 (>L:BUS_KneelMove, number) (L:BUS_Air2, number) (L:BUS_KneelWas, number) (L:BUS_Kneel, number) - 0.5 * - 0 max (>L:BUS_Air2, number) }}
					(A:{ST}) (>L:BUS_KneelRead, number)
					(L:BUS_KneelRead, number) (L:BUS_KneelPut, number) - abs 2 > (L:BUS_KneelRead, number) (L:BUS_KneelPutOld, number) - abs 2 > and if{{ (L:BUS_KneelRead, number) (>L:BUS_KneelBase, number) (L:BUS_KneelRead, number) (>L:BUS_KneelPut, number) }}
					(L:BUS_KneelPut, number) (>L:BUS_KneelPutOld, number)
					(L:BUS_KneelBase, number) (L:BUS_Kneel, number) {KNEEL_LB} * + (>L:BUS_KneelWant, number)
					(L:BUS_KneelWant, number) (L:BUS_KneelPut, number) - abs 2 > if{{ (L:BUS_KneelWant, number) (>L:BUS_KneelPut, number) (L:BUS_KneelWant, number) (>A:{ST}) }}
'''
KNEEL0=' '.join(f'0 (>L:BUS_Kneel{k}, number)' for k in('','Btn','Was','Move','Dt'))+' (E:SIMULATION TIME, second) (>L:BUS_KneelLast, number) '+' '.join(f'(A:{ST}) (>L:BUS_Kneel{k}, number)' for k in('Base','Put','PutOld'))
KNEELER='\t\t<Component ID="BUS_Kneeling">\n\t\t\t<UseTemplate Name="ASOBO_GT_Update">\n\t\t\t\t<UPDATE_ONCE>True</UPDATE_ONCE>\n\t\t\t\t<UPDATE_CODE>'+esc(KNEEL0)+'</UPDATE_CODE>\n\t\t\t</UseTemplate>\n\t\t\t<UseTemplate Name="ASOBO_GT_Update">\n\t\t\t\t<FREQUENCY>12</FREQUENCY>\n\t\t\t\t<UPDATE_CODE>\n\t\t\t\t\t'+esc(KNEEL)+'\t\t\t\t</UPDATE_CODE>\n\t\t\t</UseTemplate>\n\t\t</Component>\n'
G=lambda n_:str(uuid.uuid5(uuid.NAMESPACE_URL,'enviro200mmc-'+n_))
wheel=lambda side:f'(A:{side} WHEEL ROTATION ANGLE, radians) 15.9155 * 100 %'
ext=CONTROLS+KNEELER+drv+anim('door_front',DOOR)+anim('door_rear',DOOR)+anim('steering_left',STEER)+anim('steering_right',STEER)+''.join(anim('wheel_'+a,wheel(b),True) for a,b in(('front_left','LEFT'),('rear_left','LEFT'),('front_right','RIGHT'),('rear_right','RIGHT')))+''.join(anim('susp_'+a,f'(A:CONTACT POINT COMPRESSION:{i}, percent)') for i,a in enumerate(('front_left','front_right','rear_left','rear_right')))+anim('cab_door','(L:BUS_CabDoorPos, number)')+anim('doorway_barrier','(L:BUS_DoorPos, number) 20 - 2.5 * 0 max 100 min')+anim('wheelchair_ramp','(L:BUS_RampTurn, number)')+anim('cab_window','(L:BUS_WindowPos, number)')+anim('wiper_left','(L:BUS_WipeLPos, number)')+anim('wiper_right','(L:BUS_WipeRPos, number)')+parts('ext',nodes('BUS_E200MMC_LOD0.gltf'))
tacho='(L:BUS_v, number) abs 3.6 * 129 / 100 * 100 min (L:BUS_Sweep, number) max';rev='(L:BUS_RPM, number) 3000 / 100 * 100 min (L:BUS_Sweep, number) max'
inn=anim('stalk_turn','(L:BUS_StalkPos, number)')+anim('stalk_beam','(L:BUS_Main, bool) (L:BUS_FlashT, number) 0 > or 100 *')+anim('door_front',DOOR)+anim('door_rear',DOOR)+anim('steering_wheel',STEER)+anim('needle_speed',tacho)+anim('needle_revs',rev)+anim('needle_air1','(L:BUS_Air1, number) 10 * 0 max 100 min')+anim('needle_air2','(L:BUS_Air2, number) 10 * 0 max 100 min')+anim('light_knob','(L:BUS_LightMode, number) 50 *')+anim('cab_door','(L:BUS_CabDoorPos, number)')+anim('cab_window','(L:BUS_WindowPos, number)')+anim('blind_front','(L:BUS_BlindFrontPos, number)')+anim('blind_side','(L:BUS_BlindSidePos, number)')+anim('light_knob_pull','(L:BUS_Fog, bool) 100 *')+anim('switch_cab_light','(L:BUS_LightCab, bool) 100 *')+anim('switch_lower_saloon','(L:BUS_LightLower, bool) 100 *')+anim('switch_upper_saloon','0')+anim('parking_brake_lever','(A:BRAKE PARKING POSITION, bool) 100 *')+parts('int',nodes('BUS_E200MMC_INT_LOD0.gltf'))
w(C+'/model/BUS_E200MMC.xml',model(G('ext'),[('BUS_E200MMC_LOD0.gltf',25),('BUS_E200MMC_LOD1.gltf',8),('BUS_E200MMC_LOD2.gltf',0.5)],ext))
w(C+'/model/BUS_E200MMC_INT.xml',model(G('int'),[('BUS_E200MMC_INT_LOD0.gltf',20),('BUS_E200MMC_INT_LOD1.gltf',4)],inn))
# ------------------------------------------------------------ thumbnails
src=paths.PREVIEW+'v_front.png'
im=Image.open(src).convert('RGB') if os.path.exists(src) else Image.new('RGB',(1100,680),(70,80,95))
def fit(size,mode='RGB'):
  W2,H2=size;k=max(W2/im.width,H2/im.height);q=im.resize((round(im.width*k),round(im.height*k)));x=(q.width-W2)//2;y=(q.height-H2)//2;return q.crop((x,y,x+W2,y+H2)).convert(mode)
os.makedirs(P+'/thumbnail',exist_ok=True)
fit((720,344)).save(P+'/thumbnail/thumbnail.png');fit((830,260),'RGBA').save(P+'/thumbnail/thumbnail_button.png');fit((930,340),'RGBA').save(P+'/thumbnail/thumbnail_side.png')
os.makedirs(f'{OUT}/PackageDefinitions/{PKG}/ContentInfo',exist_ok=True);fit((412,170)).save(f'{OUT}/PackageDefinitions/{PKG}/ContentInfo/Thumbnail.jpg',quality=90)
print('project written to',OUT)
