"""Linked motorized gable and lower blackout shades, with reachable controls."""
from common import geometry as g
from common.geometry import box
from assets import put
from compact_design import WIDTH,DEPTH,COURT


def build(materials):
    g.collection('01 Architecture | motorized gable shading')
    for left,right in [(0,COURT[0]),(COURT[2],WIDTH)]:
        center=(left+right)/2
        for y,label,rotation in [(.12,'Front',0),(DEPTH-.12,'Rear',0)]:
            for x,state in [(left+.4,'left-open'),(center+.05,'right-open')]:
                shade=put(label+' motorized gable shade','openings','twin-gable-half-shade-144p6in',(x,y,10.3),rotation,state=state)
                shade['shading_group']='gable';shade['closed_state']=state.replace('open','closed')
                shade['shade_service_access']='Demountable sill cassette; safe portable service platform needed'
        lower=put('Front lower blackout shade','openings','roller-79p2in-110p4in',(center,.85,9.4),state='open')
        lower['shading_group']='lower';lower['closed_state']='closed'
        # Wall-control reservaton is bespoke to the room's actual electrical layout.
        for location in ([ (.82,3.1,3.15),(19.18,10,3.6)] if left==0 else [(WIDTH-.82,3.1,3.15),(44.82,10,3.6)]):
            control=box('Motorized shade reachable wall control reservation',location,(.12,.25,.35),materials['dark'],.02)
            control['control_height_ft']=location[2]
            control['equipment_status']='Control and power position; selected switch/product unresolved'
    for location in [(19.18,36.6,3.6),(55.6,36.6,3.6)]:
        control=box('Rear public motorized shade control reservation',location,(.12,.25,.35),materials['dark'],.02)
        control['control_height_ft']=location[2]
    # Service platforms are brought in through full-size room doors; no ceiling
    # ladder or permanent inaccessible control is implied by the visualization.
