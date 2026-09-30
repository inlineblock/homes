"""Continuous paired gables, honest openings and exact-fit envelope."""
import math
import bpy
from common import geometry as g
from common.geometry import box,rod,F
from common.architecture import mesh,pitched_plate,beam,glass_wall,interior_wall
from common.timber_materials import grain_uv
from assets import put
PLAN_WALLS=[]
POCKETS=[]
import compact_design as design
from compact_design import WIDTH,DEPTH,COURT,EAVE,RIDGE,CEILING_EAVE,CEILING_RIDGE,ROOMS,WALLS

def roof_lining_height(x):
 west, _, east, _ = COURT
 if x <= west:
  center, half_width = west/2, west/2
 elif x >= east:
  center, half_width = (east+WIDTH)/2, (WIDTH-east)/2
 else:
  return 12.0
 return RIDGE-abs(x-center)*(RIDGE-EAVE)/half_width-.775

def wall_segment(name,a,b,start,end,bottom,M,full_height=True,flat_height=10):
 """Closed wall mesh meeting the underside of its actual roof assembly."""
 if end-start<.001:return
 length=math.dist(a,b);ux=(b[0]-a[0])/length;uy=(b[1]-a[1])/length
 positions=[start,end]
 if ux:
  for ridge_x in [COURT[0]/2,(COURT[2]+WIDTH)/2]:
   position=(ridge_x-a[0])/ux
   if start<position<end:positions.append(position)
 positions=sorted(positions)
 upper=[(a[0]+ux*t,a[1]+uy*t,roof_lining_height(a[0]+ux*t) if full_height else flat_height) for t in positions]
 polygon=[(a[0]+ux*start,a[1]+uy*start,bottom),(a[0]+ux*end,a[1]+uy*end,bottom)]+list(reversed(upper))
 normal=(-uy*.25,ux*.25)
 vertices=[(x+normal[0]*side,y+normal[1]*side,z) for side in [-1,1] for x,y,z in polygon]
 count=len(polygon);faces=[tuple(range(count-1,-1,-1)),tuple(range(count,count*2))]
 faces.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
 wall=mesh(name,vertices,faces,M['plaster']);wall['ifc_class']='IfcWall';wall['enclosure_to_roof']=full_height
 return wall

def woodbox(name,loc,size,mat):
 o=box(name,loc,size,mat,.012);grain_uv(o);return o

def facade(name,a,b,openings,M,height=12.2):
 """Openings along an axis wall as (start,end,sill,head), no buried glazing."""
 PLAN_WALLS.append({'name':name,'a':a,'b':b,'openings':[{'offset':q[0],'width':q[1]-q[0],'sill':q[2],'head':q[3],'type':'window'} for q in openings]})
 length=math.dist(a,b);ux=(b[0]-a[0])/length;uy=(b[1]-a[1])/length
 def panel(l,r,z1,z2):
  if r-l<.005 or z2-z1<.005:return
  mid=(l+r)/2;cx=a[0]+ux*mid;cy=a[1]+uy*mid
  box(name+' insulated wall',(cx,cy,(z1+z2)/2),(r-l if ux else .75,r-l if uy else .75,z2-z1),M['plaster'],.009)
  # Outside face on west/east/front; rear wall is mostly glass.
  outside=-1 if name.startswith(('West','Front')) else 1
  count=max(1,math.ceil((r-l)/.48));step=(r-l)/count
  for i in range(count):
   t=l+(i+.5)*step;x=a[0]+ux*t;y=a[1]+uy*t
   if ux:y+=outside*.42
   else:x+=outside*.42
   woodbox(name+' cedar board',(x,y,(z1+z2)/2),(step-.018 if ux else .07,step-.018 if uy else .07,z2-z1),M['cedar'])
 cursor=0
 for lo,hi,sill,head in sorted(openings):
  panel(cursor,lo,0,height);panel(lo,hi,0,sill);panel(lo,hi,head,height)
  glass_wall(name+' window',(a[0]+ux*lo,a[1]+uy*lo),(a[0]+ux*hi,a[1]+uy*hi),head,M['glass'],M['dark'],sill)
  cursor=hi
 panel(cursor,length,0,height)

def door(name,a,b,M,spec,height=8.5):
 ax,ay=a;bx,by=b;dx=bx-ax;dy=by-ay;width=math.hypot(dx,dy);ux,uy=dx/width,dy/width
 kind=spec['type'];identity=spec['id']
 if kind=='cased opening':return
 if kind=='removable panels':
  for offset in [-width/4,width/4]:woodbox(name+' removable service panel',((ax+bx)/2+ux*offset,(ay+by)/2+uy*offset,height/2),(width/2-.06,.10,height),M['oak'])
  return
 if kind=='pocket':
  direction=spec['pocket_direction'];length=width+.08;exposed=2.5/12
  t=(width if direction==1 else 0)+direction*(length/2-exposed)
  leaf=woodbox(identity+' recessed sliding leaf',(ax+ux*t,ay+uy*t,height/2),(length,.12,height),M['oak']);leaf.rotation_euler.z=math.atan2(uy,ux)
  leaf['opening_id']=identity;leaf['door_operation']='pocket';leaf['pocket_direction']=direction;leaf['door_width_ft']=length
  leaf['opening_a_ft']=[ax,ay];leaf['opening_b_ft']=[bx,by];leaf['parked_exposed_ft']=exposed;leaf['privacy_latch_required']=spec.get('privacy',False);leaf['ifc_class']='IfcDoor'
  leaf['host_wall_name']=name
  POCKETS.append(leaf)
  # Finger recesses on both faces. The leading2.5in nose remains accessible whenparked.
  pull_t=t-direction*(length/2-1.15/12);normal=(-uy,ux)
  for side in [-1,1]:
   px=ax+ux*pull_t+normal[0]*side*.06;py=ay+uy*pull_t+normal[1]*side*.06
   cutter=box('Temporary flush pull rebate',(px-normal[0]*side*.65/24,py-normal[1]*side*.65/24,3.15),(1.45/12,.65/12,4.7/12));cutter.rotation_euler.z=math.atan2(uy,ux)
   m=leaf.modifiers.new('Real recessed pull cavity','BOOLEAN');m.operation='DIFFERENCE';m.object=cutter;bpy.context.view_layer.objects.active=leaf;bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(cutter,do_unlink=True)
   pull=put(identity+' recessed finger pull','hardware','flush-pull-satin-bronze',(px,py,3.15),math.atan2(uy,ux)+(math.pi if side==1 else 0));pull['door_owner']=leaf.name
  return
 if kind!='door':raise ValueError(spec)
 if spec['hinge']=='end':ax,ay,bx,by=bx,by,ax,ay;dx,dy=bx-ax,by-ay
 closed=math.atan2(dy,dx);ang=closed+spec['swing_sign']*math.radians(spec['angle_degrees'])
 cx=ax+math.cos(ang)*width/2;cy=ay+math.sin(ang)*width/2
 o=woodbox(identity+' open door',(cx,cy,height/2),(width-.08,.13,height),M['oak']);o.rotation_euler.z=ang;o['ifc_class']='IfcDoor';o['opening_id']=identity
 o['hinge_xy_ft']=[ax,ay];o['door_width_ft']=width-.08;o['closed_angle']=closed;o['swing_sign']=spec['swing_sign']
 hx=ax+math.cos(ang)*(width-.3);hy=ay+math.sin(ang)*(width-.3);normal=(-math.sin(ang),math.cos(ang))
 front=put(identity+' lever','hardware','door-lever-satin-bronze',(hx-normal[0]*.07,hy-normal[1]*.07,3.15),ang);front.rotation_euler.y=math.pi;front['door_owner']=o.name
 back=put(identity+' opposite lever','hardware','door-lever-satin-bronze',(hx+normal[0]*.07,hy+normal[1]*.07,3.15),ang+math.pi);back['door_owner']=o.name
 spindle=rod(identity+' conceptual latch spindle',(hx-normal[0]*.07,hy-normal[1]*.07,3.15),(hx+normal[0]*.07,hy+normal[1]*.07,3.15),.022,M['dark']);spindle['door_owner']=o.name

def partition(name,a,b,openings,M,specs=None,full_height=True):
 from compact_design import DOORS
 specs=specs if specs is not None else [DOORS[(name,i)] for i in range(len(openings))]
 entries=[]
 for (off,w),spec in zip(openings,specs):
  record=dict(spec,offset=off,width=w,state='open')
  if spec['type']=='door':record['angle_degrees']=spec['swing_sign']*spec['angle_degrees']
  if spec['type']=='pocket':record['clear_passage_ft']=w-2.5/12;record['parked_exposed_ft']=2.5/12
  entries.append(record)
 PLAN_WALLS.append({'name':name,'a':a,'b':b,'openings':entries})
 length=math.dist(a,b);ux=(b[0]-a[0])/length;uy=(b[1]-a[1])/length;cursor=0
 for i,(off,w) in enumerate(openings+[(length,0)]):
  if off>cursor:
   wall_segment(name,a,b,cursor,off,0,M,full_height)
  if w:
   wall_segment(name+' closed upper lintel',a,b,off,off+w,8.5,M,full_height)
   door(name,(a[0]+ux*off,a[1]+uy*off),(a[0]+ux*(off+w),a[1]+uy*(off+w)),M,specs[i])
  cursor=off+w

def sliding(name,a,b,head,M,panels=5,open_panel=None):
 """One sliding leaf is parked over its adjacent fixed leaf; frame gap stays open."""
 PLAN_WALLS.append({'name':name,'a':a,'b':b,'openings':[{'offset':0,'width':math.dist(a,b),'type':'sliding glazing'}]})
 length=math.dist(a,b);ux=(b[0]-a[0])/length;uy=(b[1]-a[1])/length;step=length/panels
 chosen=panels//2 if open_panel is None else open_panel
 PLAN_WALLS[-1]['open_interval_ft']=[chosen*step,(chosen+1)*step]
 for i in range(panels):
  start=i*step
  if i==chosen:start-=step
  # Parked moving leaf has separate track depth, no coincident panes.
  track_side=-1 if 'West gallery' in name else 1
  depth=.16*track_side if i==chosen else 0
  aa=(a[0]+ux*start-uy*depth,a[1]+uy*start+ux*depth)
  bb=(aa[0]+ux*step,aa[1]+uy*step)
  glass_wall(name+(' open parked leaf' if i==chosen else ' fixed glazed leaf'),aa,bb,head,M['glass'],M['dark'],.08,panels=1)
  if i==chosen:
   hx=aa[0]+ux*(step-.25);hy=aa[1]+uy*(step-.25)
   rod(name+' sliding handle',(hx,hy,3),(hx,hy,4.2),.025,M['dark'])
 beam(name+' continuous upper track',(*a,head+.08),(*b,head+.08),.20,.12,M['dark'])
 # Architectural concept threshold, drainage selection unresolved.
 beam(name+' recessed lower track',(*a,.02),(*b,.02),.12,.04,M['dark'])
 if 'gallery' in name.lower():
  for frame in bpy.context.scene.objects:
   if frame.name.startswith(name) and 'mullion' in frame.name:
    # The finished passage is measured to this physical .5-ft casing face.
    frame.dimensions.x=.5*F

def cut_pocket_cavities():
 from mathutils import Vector
 for leaf in POCKETS:
  length=leaf['door_width_ft']
  cutter=box('Temporary door pocket cavity',(leaf.location.x/F,leaf.location.y/F,4.325),(length+.10,.16,8.65))
  cutter.rotation_euler.z=leaf.rotation_euler.z
  for wall in list(bpy.context.scene.objects):
   if wall.type!='MESH' or not wall.name.startswith(leaf['host_wall_name']):continue
   if wall.get('ifc_class')!='IfcWall':continue
   modifier=wall.modifiers.new('Actual unobstructed pocket reservation','BOOLEAN')
   modifier.operation='DIFFERENCE';modifier.object=cutter
   bpy.context.view_layer.objects.active=wall
   bpy.ops.object.modifier_apply(modifier=modifier.name)
  bpy.data.objects.remove(cutter,do_unlink=True)


def build_roof_and_structure(M):
 from mathutils import Vector,Matrix
 west,_,east,_=COURT
 wings=[(0,west),(east,WIDTH)]
 g.collection('09 Roof | continuous twin gables')
 for left,right in wings:
  center=(left+right)/2;half=(right-left)/2;slope=(RIDGE-EAVE)/half
  for x1,x2,z1,z2 in [(left-1.5,center,EAVE-1.5*slope,RIDGE),(center,right+1.5,RIDGE,EAVE-1.5*slope)]:
   pitched_plate('Continuous standing seam roof',x1,x2,-2.5,DEPTH+2.5,z1,z2,M['roof'],.26)
   seam_count=math.ceil((DEPTH+5)/1.5)
   for index in range(seam_count+1):
    y=-2.5+(DEPTH+5)*index/seam_count
    beam('Roof standing seam',(x1,y,z1+.045),(x2,y,z2+.045),.048,.065,M['roof'])
   for y in [-2.5,DEPTH+2.5]:beam('Gable dark fascia',(x1,y,z1-.08),(x2,y,z2-.08),.16,.37,M['roof'])
   lining_count=math.ceil((DEPTH+5)/.5)
   for index in range(lining_count):
    ya=-2.5+(DEPTH+5)*index/lining_count;yb=-2.5+(DEPTH+5)*(index+1)/lining_count-.012
    lining=pitched_plate('Continuous cedar roof lining',x1,x2,ya,yb,z1-.70,z2-.70,M['cedar'],.075)
    grain_uv(lining)
  for x in [left-1.25,right+1.25]:
   box('External eave gutter',(x,DEPTH/2,EAVE-1.0),(.35,DEPTH+5,.28),M['roof'],.03)
   for y in [1,DEPTH-1]:rod('Rainwater downpipe',(x,y,-1.5),(x,y,EAVE-1.05),.085,M['roof'])
 for south,north in [(-2.5,COURT[1]+.5),(COURT[3]-.5,DEPTH+2.5)]:
  pitched_plate('Positively pitched low link roof',west-.2,east+.2,south,north,12.6,12.9,M['roof'],.3)
  box('Low link cedar ceiling',((west+east)/2,(south+north)/2,12.09),(east-west+.4,north-south,.18),M['cedar'])
  for y in [south,north]:box('Link roof fascia',((west+east)/2,y,12.55),(east-west+.6,.15,.40),M['roof'])
 for name,(x1,y1,x2,y2),height in ROOMS:
  if isinstance(height,str):continue
  ceiling=box(name+' finished flat ceiling',((x1+x2)/2,(y1+y2)/2,height+.12),(x2-x1,y2-y1,.24),M['plaster'])
  ceiling['finished_clear_height_ft']=height
 g.collection('08 Structure | concealed steel concept with wood covers')
 def covered(name,start,end):
  direction=Vector(end)-Vector(start);length_m=direction.length*F
  cover=put(name,'assemblies','cedar-steel-beam-cover-300x400',tuple((Vector(start)+Vector(end))/2))
  cover.scale=(length_m,1,1);cover.rotation_euler=direction.to_track_quat('X','Z').to_euler();cover['ifc_class']='IfcCovering'
  steel=box(name+' concealed steel assumption',(0,0,0),(direction.length,.20/F,.29/F),M['dark'])
  steel.matrix_world=cover.matrix_world.normalized()@Matrix.Translation((0,0,.195))
  steel['engineering_status']='Unselected steel visual envelope inside a nonstructural wood-look cover'
  for side in [-1,1]:
   cap=woodbox(name+' fitted end closure',(0,0,0),(.02/F,.30/F,.40/F),M['cedar'])
   cap.matrix_world=cover.matrix_world.normalized()@Matrix.Translation((side*length_m/2,0,.20))
  return cover
 for left,right in wings:
  center=(left+right)/2
  for y in [-1.5,8,18,28,38,DEPTH-1]:
   for start,end in [((left-.5,y,10.35),(center,y,16.20)),((center,y,16.20),(right+.5,y,10.35))]:covered('Cedar cover on assumed steel rafter',start,end)
   for x in [left-.45,right+.45]:
    woodbox('Concept exterior post finish',(x,y,5.2),(.45,.45,10.4),M['cedar'])
    support=box('Exterior column plinth concept',(x,y,-.75),(.7,.7,1.5),M['foundation'],.03);support['ifc_class']='IfcColumn'
  for ya,yb in [(-2.5,18),(18,35),(35,DEPTH+2.5)]:covered('Cedar cover on assumed ridge steel',(center,ya,16.35),(center,yb,16.35))


def facades():
 """Opening coordinates agree with finished room faces and fixture privacy."""
 def offsets(intervals,start=.375):return [(low-start,high-start,sill,head) for low,high,sill,head in intervals]
 return [
  ('West side',(.375,.375),(.375,DEPTH-.375),offsets([(3,11,5,10),(16,24,8.5,9.75),(28,31,7.5,9.5),(37.5,DEPTH-1,.2,10)])),
  ('East side',(WIDTH-.375,.375),(WIDTH-.375,DEPTH-.375),offsets([(3,11,5,10),(16,24,8.5,9.75),(28,33,8.5,9.75),(38.25,40,7,10),(45.5,DEPTH-1,7,10)])),
  ('Front west',(.375,.375),(COURT[0],.375),[(8.825,15.425,.2,9.4)]),
  ('Front east',(COURT[2],.375),(WIDTH-.375,.375),[(9.2,15.8,.2,9.4)]),
 ]


def sliders():
 west,south,east,north=COURT
 return [
  ('West gallery court slider',(west,south),(west,north),10.2,5),
  ('East gallery court slider',(east,south),(east,north),10.2,5),
  ('Entry court reveal',(west,south),(east,south),10.8,4),
  ('Dining court opening',(west,north),(east,north),10.8,4),
  ('West rear garden slider',(.375,DEPTH-.375),(west,DEPTH-.375),10.2,5),
  ('East rear garden slider',(east,DEPTH-.375),(WIDTH-.375,DEPTH-.375),10.2,5),
  ('Dining rear garden slider',(west,DEPTH-.375),(east,DEPTH-.375),10.8,4),
 ]


def build(M):
 import foundation
 PLAN_WALLS.clear();POCKETS.clear()
 foundation.build(M)
 g.collection('01 Architecture | walls and glazing')
 # A fixed external wall build-up gives the interior faces specified by the plan.
 for name,start,end,openings in facades():
  facade(name,start,end,openings,M,height=10.2 if name.startswith('Front') else 12.2)
 for name,start,end,head,panels in sliders():
  sliding(name,start,end,head,M,panels=panels,open_panel=1 if name.startswith('East gallery') else None)
 for name,start,end,openings in WALLS:partition(name,start,end,openings,M)
 for room in design.WC_ROOMS:
  x1,y1,x2,y2=room['wall_rect'];side=room['name'].split()[0]
  partition(side+' WC front',(x1,y1),(x2,y1),[],M,[],full_height=False)
  x=x1 if side=='West' else x2
  spec=dict(id=side.lower()+'-wc-entry',type='pocket',pocket_direction=1,privacy=True)
  partition(side+' WC side',(x,y1),(x,y2),[(.25,2.75)],M,[spec],full_height=False)

 cut_pocket_cavities()
 for x1,x2 in [(COURT[0],(COURT[0]+COURT[2])/2-2),( (COURT[0]+COURT[2])/2+2,COURT[2])]:
  facade('Front entry',(x1,.375),(x2,.375),[],M,height=12)
 center=(COURT[0]+COURT[2])/2
 entry=woodbox('Opaque entry pivot door',(center,.32,4.5),(3.94,.24,9),M['cedar'])
 entry['ifc_class']='IfcDoor'
 woodbox('Entry timber header',(center,.35,10.5),(4,.75,3),M['cedar'])
 rod('Entry bronze pull',(center+1.2,.12,3),(center+1.2,.12,4.8),.035,M['dark'])
 PLAN_WALLS.append({'name':'Opaque entry pivot door','a':(center-2,0),'b':(center+2,0),'openings':[{'offset':0,'width':4,'type':'door','state':'closed'}]})
 for left,right in [(0,COURT[0]),(COURT[2],WIDTH)]:
  center=(left+right)/2
  for y,label in [(0,'Front'),(DEPTH,'Rear')]:
   vertices=[(left+.4,y,10.3),(right-.4,y,10.3),(right-.4,y,12.0),(center,y,17.3),(left+.4,y,12.0)]
   glass=mesh(label+' gable clerestory glass',vertices,[(0,1,2,3,4)],M['glass'])
   glass['ifc_class']='IfcWindow'
   header=[(left+.4,y,12.0),(center,y,17.3),(right-.4,y,12.0),(right-.4,y,roof_lining_height(right-.4)),(center,y,roof_lining_height(center)),(left+.4,y,roof_lining_height(left+.4))]
   closure=mesh(label+' sealed gable head infill',header,[(0,1,2,3,4,5)],M['cedar'])
   closure['ifc_class']='IfcWall'
   for start,end in [((left+.35,y,10.25),(right-.35,y,10.25)),((left+.35,y,12.05),(center,y,17.4)),((center,y,17.4),(right-.35,y,12.05)),((center,y,10.25),(center,y,17.4))]:beam(label+' gable bronze frame',start,end,.15,.15,M['dark'])
   for x in [left+(right-left)/4,left+3*(right-left)/4]:beam(label+' clerestory vertical',(x,y,10.25),(x,y,14.65),.11,.11,M['dark'])
  put('Fixed front privacy screen','openings','angled-cedar-privacy-screen-2000x2800',(center,-1.2,.2))
 build_roof_and_structure(M)
