"""Sounds: converts the OMSI recordings to files MSFS can play, and writes sound.xml and the triggers for them.

MSFS plays plain .wav files when WwiseData="false". Each one needs a slot name from a fixed list (custom_*_sound_01 to 12).
A sound starts from an L:var, but its pitch and volume can only follow a real SimVar. The bus's own engine speed is an L:var,
so it is copied to spare light dimmers, which nothing else on the bus uses.
"""
import math,os,subprocess,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import paths
SRC=paths.VEHICLE+'Sound/'
DIM_RPM,DIM_LOAD,DIM_SPEED=21,22,23          # dimmer numbers
RPM0,RPM1=600,2200                           # engine speed range carried by the dimmer, on a log scale so each step sounds equal
pct=lambda rpm:100*math.log(max(RPM0,min(RPM1,rpm))/RPM0)/math.log(RPM1/RPM0)
E='Cummins ISB/'
# engine loops: recorded rpm, then (rpm, loudness) points from the OMSI sound file
BANDS=((660,((470,0),(486,.7),(660,1),(740,.7),(800,0))),(800,((720,0),(780,.7),(800,1),(860,.7),(1060,0))),(1000,((800,0),(1000,.7),(1060,1),(1110,.7),(1300,0))),
 (1200,((1060,0),(1240,.7),(1300,1),(1360,.7),(1560,0))),(1400,((1300,0),(1500,.7),(1560,1),(1600,.7),(1760,0))),(1700,((1560,0),(1720,.7),(1760,1),(1800,.7),(1940,0))),
 (1900,((1760,0),(1900,.7),(1940,1),(1980,.7),(2100,0))),(2100,((1940,0),(2080,.7),(2150,1),(2200,1))))
LOAD=((1600,((660,0),(1100,.7),(1600,1),(1700,.7),(1800,0))),(1800,((1600,0),(1700,.7),(1800,1),(2100,1),(2125,0))))
# two recordings left out to make room for the bells: the retarder above 50 km/h and the engine at full revs heard from outside. The next one
# down carries on instead, with its pitch still rising
RETARD=(('vlow',15,((0,0),(15,1),(20,0))),('low',20,((15,0),(20,1),(35,0))),('mid',35,((20,0),(35,1),(50,0))),('high',50,((35,0),(50,1))))
loud=lambda g:round(100*g*g,1)               # MSFS volume is a power scale: 50 is -3 dB
def curve(kind,dimmer,points): return f'\t\t\t<{kind}Curve SimVar="LIGHT POTENTIOMETER" Units="PERCENT" Index="{dimmer}">\n'+''.join(f'\t\t\t\t<Point SimValue="{a:.2f}" Output="{b:g}"/>\n' for a,b in points)+f'\t\t\t</{kind}Curve>\n'
rpmpitch=lambda base:curve('Pitch',DIM_RPM,[(pct(r),round(r/base,4)) for r in range(RPM0,RPM1+1,100)])
def rpmvol(pts):
  p=[(pct(r),loud(g)) for r,g in pts if r>=RPM0]
  below=[q for q in pts if q[0]<RPM0]
  if below: p=[(0,loud(.88))]+p               # idle recording also covers starting and stopping
  return curve('Volume',DIM_RPM,p)
LOOPS=[];SHOTS=[]                             # slot, file, source, gain, view, trigger, curves
# places on the bus: right, height above road, forward (metres)
PLACES={'SND_ENGINE':(0,.842,-5.76),'SND_REAR':(.68,.965,-6.04),'SND_AIR':(.75,.52,-1.7),'SND_TYRES':(0,.3,0),'SND_KNEEL':(.97,.478,2.98),'SND_FRONT':(0,1.4,5.3),'SND_BELL':(0,2.2,2),'SND_DOOR':(-.96,1.4,4.09),'SND_DASH':(.73,1.6,4.94),'SND_LEVER':(1.1,1.4,4.4)}
def loop(*a): LOOPS.append(a)
def shot(*a): SHOTS.append(a)                 # slot, file, source, gain, view, trigger name, longest (s)
work=curve('Volume',DIM_LOAD,((0,64),(100,100)))
for i,(b,p) in enumerate(BANDS,1):
  loop(f'custom_ground_sound_{i:02d}',f'bus_engine_in_{b}',f'{E}interior/Cummins_ISB4@{b}.wav',1.2,'Inside','Engine',rpmpitch(b)+rpmvol(p)+work)
  if b==1900: p=((1760,0),(1900,.7),(1940,1),(2200,1))
  if b!=2100: loop(f'custom_misc_sound_{i:02d}',f'bus_engine_out_{b}',f'{E}exterior/Cummins_ISB4@{b}.wav',1,'Outside','Engine',rpmpitch(b)+rpmvol(p))
for i,(b,p) in enumerate(LOAD,9): loop(f'custom_ground_sound_{i:02d}',f'bus_engine_load_{b}',f'{E}interior/Cummins_ISB_load@{b}.wav',1,'Inside','Engine',rpmpitch(b)+rpmvol(p)+curve('Volume',DIM_LOAD,((0,0),(25,60),(50,100),(100,100))))
for i,(n,v,p) in enumerate(RETARD,1): loop(f'custom_rain_sound_{i:02d}',f'bus_retarder_{n}',f'Voith/retarder-{n}.wav',4,'','Retarder',curve('Pitch',DIM_SPEED,((v*.5,.5),(v,1),(v*2,2)))+curve('Volume',DIM_SPEED,[(a,loud(g)) for a,g in p]))
loop('custom_rain_sound_06','bus_road','Road_Noise.wav',5,'','Rolling',curve('Pitch',DIM_SPEED,((8,.1),(40,.5),(80,1),(100,1.25)))+curve('Volume',DIM_SPEED,[(v,loud(g)) for v,g in((0,0),(5,.12),(15,.3),(30,.55),(50,.8),(80,1))]))
loop('custom_rain_sound_07','bus_reversing','Reverse_beeper.wav',4,'','Reversing','')
loop('custom_rain_sound_08','bus_idle_in_gear','Voith/idle2.wav',2,'','InGear','')
loop('custom_misc_sound_09','bus_starter',E+'exterior/Cummins_ISB4_on_2.wav',3,'','Starter','')
loop('custom_sound_07','bus_window_moving','Cab_Window_mov.wav',1.5,'Inside','Window','')
loop('custom_sound_08','bus_blind_moving','Sunblind_loop.wav',1.5,'Inside','Blind','')
loop('custom_rain_sound_11','bus_horn','Horn_long.wav',2.5,'','Horn','')
shot('custom_rain_sound_12','bus_wipers','Wipers.wav',2,'','Wipe',9)
loop('custom_rain_sound_09','bus_kneel_down','kneel_down_loop.wav',2,'','KneelDown','')
loop('custom_rain_sound_10','bus_kneel_up','kneel_up_loop.wav',1.2,'','KneelUp','')
shot('custom_ground_sound_11','bus_stalk_on','Indicator_Stalk_on.wav',1,'Inside','StalkOn',9)
shot('custom_ground_sound_12','bus_stalk_off','Indicator_Stalk_off.wav',1,'Inside','StalkOff',9)
shot('custom_sound_11','bus_kneel_down_start','kneel_down_start.wav',2,'','KneelDownStart',9)
shot('custom_sound_12','bus_kneel_down_end','kneel_down_end.wav',2,'','KneelDownEnd',9)
shot('custom_instrument_sound_11','bus_kneel_up_start','Kneel_up_start.wav',1.2,'','KneelUpStart',9)
shot('custom_instrument_sound_12','bus_kneel_up_end','kneel_up_end.wav',1.2,'','KneelUpEnd',9)
shot('custom_sound_09','bus_cab_door_open','Cabdoor_open.wav',1,'','CabOpen',9)
shot('custom_sound_10','bus_cab_door_close','Cabdoor_close.wav',1,'','CabClose',9)
shot('custom_instrument_sound_09','bus_panel_key','IBIS_piep.wav',.6,'Inside','PanelKey',9)
shot('custom_instrument_sound_10','bus_sign_change','Matrix_Destination.wav',.5,'','SignChange',12)
shot('custom_misc_sound_10','bus_engine_fires',E+'exterior/Cummins_ISB4_on_3.wav',1.6,'','EngineOn',9)
shot('custom_misc_sound_11','bus_engine_stops_out',E+'exterior/Cummins_ISB4_off.wav',2,'Outside','EngineOff',9)
shot('custom_misc_sound_12','bus_engine_stops_in',E+'interior/Cummins_ISB4_off_int.wav',2.5,'Inside','EngineOff',14)
shot('custom_sound_01','bus_door_open','Door/fdoor_opn.wav',2,'','DoorOpen',9)
shot('custom_sound_02','bus_door_close','Door/fdoor_cls.wav',1.6,'','DoorClose',9)
shot('custom_misc_sound_08','bus_bell','Stopbell_front.wav',1.6,'','Bell',9)
shot('custom_rain_sound_05','bus_bell_chair','Stopbell_disabled.wav',1,'','BellChair',9)
# the thud at the end of each door movement is mixed into the door's own sound, which leaves two slots for the wheelchair ramp
THUD={'bus_bell':('Stopbell_rear.wav',.4,0),   # the original's front and rear bells ring together
 'bus_door_open':('Door/fdoor_opn_hit.wav',.6,100/47),'bus_door_close':('Door/fdoor_cls_hit.wav',.6,100/50)}
shot('custom_sound_03','bus_ramp_down','Ramp_open.wav',2,'','RampDown',9)
shot('custom_sound_04','bus_ramp_stowed','Ramp_close.wav',2,'','RampStowed',9)
# all 60 slots are in use, so the parking brake has one sound for inside and out, and the washer pump has the slot that saved
loop('custom_sound_05','bus_washer','Wiper_Washer_loop.wav',2,'','Washer','')
shot('custom_instrument_sound_01','bus_handbrake_on','Handbrake_on.wav',1,'','ParkOn2',9)
shot('custom_instrument_sound_02','bus_handbrake_off','Handbrake_off.wav',1,'Inside','ParkOff',9)
shot('custom_instrument_sound_03','bus_gear_button','Gear_Selector.wav',.9,'Inside','GearButton',9)
shot('custom_instrument_sound_04','bus_gear_neutral','Gear_Selector_N.wav',.9,'Inside','GearNeutral',9)
shot('custom_instrument_sound_05','bus_switch_on','dashboard_switch_on.wav',1.5,'Inside','SwitchOn',9)
shot('custom_instrument_sound_06','bus_switch_off','dashboard_switch_off.wav',1.8,'Inside','SwitchOff',9)
shot('custom_instrument_sound_07','bus_indicator','indicator_on.wav',.6,'Inside','Tick',.67)
shot('custom_instrument_sound_08','bus_ignition','Ignition.wav',1.5,'Inside','PowerOn',10)
shot('custom_sound_06','bus_air_release','Air_Release_ext.wav',.7,'Outside','AirOff',9)
def place(f):
  for key,node,near in(('bell','SND_BELL',7),('ramp','SND_DOOR',5),('horn','SND_FRONT',12),('wipers','SND_FRONT',3),('washer','SND_FRONT',3),('kneel','SND_KNEEL',5),('cab_door','SND_LEVER',4),('window','SND_LEVER',2),('engine','SND_ENGINE',6),('starter','SND_ENGINE',6),('retarder','SND_ENGINE',8),('idle_in_gear','SND_ENGINE',8),('reversing','SND_REAR',12),('air','SND_AIR',8),('road','SND_TYRES',10),('door','SND_DOOR',5),('handbrake_on_out','SND_AIR',8),('handbrake','SND_LEVER',2)):
    if key in f: return node,near
  return 'SND_DASH',2
def convert(out):
  os.makedirs(out,exist_ok=True)
  for r in LOOPS+SHOTS:
    trim=['-t',str(r[6])] if r in SHOTS else []
    how=['-af',f'volume={r[3]},alimiter=limit=0.97:level=false']
    if r[1] in THUD:
      f2,g2,at=THUD[r[1]];how=['-i',SRC+f2,'-filter_complex',f'[0:a]aformat=channel_layouts=mono,aresample=44100,volume={r[3]}[a];[1:a]aformat=channel_layouts=mono,aresample=44100,volume={g2},adelay={round(at*1000)}[b];[a][b]amix=2:duration=longest:normalize=0,alimiter=limit=0.97:level=false']
    subprocess.run(['ffmpeg','-v','error','-y','-i',SRC+r[2],*how,'-ac','1','-ar','44100','-c:a','pcm_s16le','-map_metadata','-1',*trim,out+r[1]+'.wav'],check=True)
def xml():
  o='<?xml version="1.0" encoding="utf-8"?>\n<SoundInfo Version="0.1">\n\t<SimVarSounds>\n'
  for kind,rows in(('loop',LOOPS),('shot',SHOTS)):
    for r in rows:
      view=f' ViewPoint="{r[4]}"' if r[4] else '';node,near=place(r[1]);far=f' NodeName="{node}" FullScaleDistance="{near*2 if r[4]=="Outside" else near}"'
      o+=f'\t\t<Sound WwiseData="false" WwiseEvent="{r[0]}" FileName="{r[1]}"{view}{far} Continuous="{"true" if kind=="loop" else "false"}" LocalVar="BUS_Snd{r[5]}" Units="number" Index="0">\n'
      o+='\t\t\t<Range LowerBound="0.5"/>\n'+(r[6] if kind=='loop' else '')+'\t\t</Sound>\n'
  return o+'\t</SimVarSounds>\n</SoundInfo>\n'
# ---- triggers. Single sounds: (what to watch, sounds when it becomes true, sounds when it becomes false)
BAT='(A:ELECTRICAL MASTER BATTERY:1, bool)';ENG='(A:GENERAL ENG COMBUSTION:1, bool)'
def triggers(blink):
  sw=lambda c:(c,['SwitchOn'],['SwitchOff'])
  WATCH=[(ENG,['EngineOn'],['EngineOff']),(BAT,['PowerOn'],[]),
   ('(L:BUS_DoorTarget, bool) (L:BUS_DoorPos, number) 0 > and',['DoorOpen'],[]),('(L:BUS_DoorTarget, bool) ! (L:BUS_DoorPos, number) 0 > and',['DoorClose'],[]),
   ('(L:BUS_BellN, bool)',['Bell'],['Bell']),('(L:BUS_BellChairN, bool)',['BellChair'],['BellChair']),('(L:BUS_RampPos, number) 1 >=',['RampDown'],[]),('(L:BUS_RampPos, number) 0 <=',['RampStowed'],[]),
   ('(A:BRAKE PARKING POSITION, bool)',['ParkOn2'],['ParkOff']),('(L:BUS_Selector, number) 1 ==',['GearButton'],[]),('(L:BUS_Selector, number) 2 ==',['GearButton'],[]),('(L:BUS_Selector, number) 0 ==',['GearNeutral'],[]),
   sw('(L:BUS_LightMode, number) 0 >'),sw('(L:BUS_LightMode, number) 1 >'),sw('(L:BUS_Fog, bool)'),sw('(L:BUS_LightCab, bool)'),sw('(L:BUS_LightLower, bool)'),sw('(L:BUS_Hazard, bool)'),('(L:BUS_Signal, number) 0 >',['StalkOn'],['StalkOff']),('(L:BUS_Main, bool) (L:BUS_FlashT, number) 0 > or',['StalkOn'],['StalkOff']),sw('(L:BUS_KneelBtn, number) 0 == !'),('(L:BUS_KneelMove, number) 0 <',['KneelDownStart'],['KneelDownEnd']),('(L:BUS_KneelMove, number) 0 >',['KneelUpStart'],['KneelUpEnd']),(blink,['Tick'],[]),('(L:BUS_CabDoor, bool)',['CabOpen'],['CabClose']),('(L:BUS_WipeN, bool)',['Wipe'],['Wipe']),('(L:BUS_Key, bool)',['PanelKey'],['PanelKey']),('(L:BUS_Sent, bool)',['SignChange'],['SignChange']),('(L:BUS_Compressor, bool)',[],['AirOff'])]
  names=list(dict.fromkeys(n for _,a,b in WATCH for n in a+b))
  first='0 (>L:BUS_SndReady, number) '+' '.join(f'0 (>L:BUS_Snd{n}, number)' for n in names+['Engine','Retarder','Rolling','Reversing','Starter','Window','Blind','InGear','KneelDown','KneelUp','Horn','Washer'])+' '+' '.join(f'-1 (>L:BUS_Dim{d}, number)' for d in(DIM_RPM,DIM_LOAD,DIM_SPEED))
  run=['(L:BUS_SndReady, number) 1 + 60 min (>L:BUS_SndReady, number)']          # nothing clicks while the bus is loading
  run+=[f'(L:BUS_Snd{n}, number) 1 - 0 max (>L:BUS_Snd{n}, number)' for n in names]
  for i,(c,up,down) in enumerate(WATCH):
    on=' '.join(f'6 (>L:BUS_Snd{n}, number)' for n in up);off=' '.join(f'6 (>L:BUS_Snd{n}, number)' for n in down)
    fire=f'(L:BUS_SndReady, number) 60 == if{{ {c} if{{ {on} }}'+(f' els{{ {off} }}' if off else '')+' }'
    run.append(f'{c} (L:BUS_SndWas{i}, bool) == ! if{{ {c} (>L:BUS_SndWas{i}, bool) {fire} }}')
  run+=['(L:BUS_RPM, number) 250 > (>L:BUS_SndEngine, number)',f'(A:GENERAL ENG STARTER:1, bool) {ENG} ! and (>L:BUS_SndStarter, number)',
   f'(L:BUS_Selector, number) 2 == {BAT} and (>L:BUS_SndReversing, number)','(L:BUS_v, number) abs 1 > (>L:BUS_SndRolling, number)',
   '(A:BRAKE LEFT POSITION, position) (A:BRAKE RIGHT POSITION, position) max 0.05 > (L:BUS_v, number) 3 > and (L:BUS_Selector, number) 1 == and (L:BUS_Gear, number) 1 > and (>L:BUS_SndRetarder, number)']
  # gearbox hum while stopped in gear; the Voith lets go by itself when held on the foot brake
  run+=['(L:BUS_RPM, number) 400 > (L:BUS_Selector, number) 0 > and (L:BUS_v, number) abs 1.5 < and (A:BRAKE LEFT POSITION, position) (A:BRAKE RIGHT POSITION, position) max 0.2 < and (>L:BUS_SndInGear, number)']
  run+=['(L:BUS_WindowT, number) (L:BUS_WindowPos, number) - abs 1 > (>L:BUS_SndWindow, number)','(L:BUS_BlindFrontT, number) (L:BUS_BlindFrontPos, number) - abs 1 > (L:BUS_BlindSideT, number) (L:BUS_BlindSidePos, number) - abs 1 > or (>L:BUS_SndBlind, number)']
  run+=[f'(L:BUS_WashT, number) 0 > {BAT} and (>L:BUS_SndWasher, number)']
  run+=[f'(L:BUS_Horn, bool) {BAT} and (>L:BUS_SndHorn, number)']
  run+=['(L:BUS_KneelMove, number) 0 < (>L:BUS_SndKneelDown, number)','(L:BUS_KneelMove, number) 0 > (>L:BUS_SndKneelUp, number)']
  for d,c in((DIM_RPM,f'(L:BUS_RPM, number) {RPM0} max {RPM1} min {RPM0} / ln {100/math.log(RPM1/RPM0):.3f} *'),(DIM_LOAD,'(L:BUS_Pedal, number) 100 *'),(DIM_SPEED,'(L:BUS_v, number) abs 3.6 * 100 min')):
    run.append(f'{c} (L:BUS_Dim{d}, number) - abs 0.4 > if{{ {c} (>L:BUS_Dim{d}, number) (L:BUS_Dim{d}, number) {d} (>K:2:LIGHT_POTENTIOMETER_SET) }}')
  return first,'\n\t\t\t\t\t'.join(run)
