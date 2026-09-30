"""Draw compact plans from shared dimensions or an actual native export receipt."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import compact_design
import draw_plan

OUTPUT = draw_plan.ROOT / 'homes' / compact_design.SLUG / 'outputs/work/compact-review'
BASE_ROOM_LABELS = draw_plan.room_labels
BASE_HEADER = draw_plan.header
BASE_SITE_INSET = draw_plan.draw_site_inset


def finished_room_labels(data):
    labels = BASE_ROOM_LABELS(data)
    dimensions = []
    for label, room in zip(labels, data['rooms']):
        name, rectangle, ceiling = room
        if 'Primary suite' in name:
            label['text'] = 'PRIMARY WEST' if 'west' in name else 'PRIMARY EAST'
        elif name == 'Office closet / study alcove':
            label.update(text='GUEST CLOSET / DESK', size=8)
        elif 'dressing' in name.lower():
            label.update(text='WALK-IN / 8 x 9 FT CLEAR', size=9)
        elif 'ensuite' in name.lower():
            bath_center = (rectangle[0]+4.5) if name.startswith('West') else (rectangle[2]-4.5)
            label.update(text='ENSUITE', size=9, at=[bath_center,21.2])
            dimensions.append(dict(text='10 x 12 FT CLEAR',size=7,at=[bath_center,20.6]))
        elif 'gallery' in name:
            label.update(text='GALLERY / 5 FT CLEAR', size=8)
    return labels + dimensions


def draw_enclosure_section(output, data):
    """Diagram the exported datums; never substitute it for engineering details."""
    drawing = draw_plan.Drawing(1700,1500,output/'enclosure-and-crawlspace.pdf',
                                output/'enclosure-and-crawlspace.svg','Twin Gables | Enclosure and raised floor')
    draw_plan.header(drawing,'Room enclosure + raised framed floor',
                     'Dimensioned concept sections / native datum reservations; construction assemblies remain unengineered.')
    foundation = data.get('foundation', {})
    required = ['finished_floor_ft','exterior_grade_ft','crawl_base_ft','frame_underside_ft']
    if not all(key in foundation for key in required):
        drawing.text(100,220,'Foundation datums are absent from this native receipt; section awaits export.',18,draw_plan.INK)
    else:
        floor = foundation['finished_floor_ft']
        grade = foundation['exterior_grade_ft']
        base = foundation['crawl_base_ft']
        underside = foundation['frame_underside_ft']
        view = draw_plan.Plan(drawing,(125,700),25)
        view.rect((0,base,compact_design.DEPTH,floor),'#e7e5da')
        view.rect((0,base,compact_design.DEPTH,underside),'#e0e8de')
        view.line((0,floor),(compact_design.DEPTH,floor),draw_plan.INK,4)
        view.line((0,underside),(compact_design.DEPTH,underside),draw_plan.WOOD,4)
        view.line((-3,grade),(0,grade),draw_plan.MUTED,3)
        view.line((compact_design.DEPTH,grade),(compact_design.DEPTH+3,grade),draw_plan.MUTED,3)
        for wall in (0,14,26.5,36,compact_design.DEPTH):
            top = compact_design.CEILING_RIDGE if wall in (14,36) else compact_design.FLAT_HEIGHT
            view.line((wall,floor),(wall,top),draw_plan.INK,3)
        view.line((0,compact_design.CEILING_RIDGE),(compact_design.DEPTH,compact_design.CEILING_RIDGE),draw_plan.WOOD,3)
        view.line((14,10),(36,10),draw_plan.WOOD,4)
        view.text(7,5,'BEDROOM VAULT',11,True)
        view.text(25,5,'ENCLOSED SUPPORT',11,True)
        view.text(43,5,'PUBLIC VAULT',11,True)
        view.text(25,12.5,'FULL-HEIGHT SEPARATION AT VAULT BOUNDARIES',11,True)
        view.dimension((-2,base),(-2,underside),draw_plan.ft(underside-base))
        view.text(25,base+.9,'CRAWLSPACE / PLUMBING + DUCT COORDINATION',11,True)
        drawing.text(125,875,'LONGITUDINAL RIDGE SECTION / DIAGRAM',16,draw_plan.INK,bold=True)
        notes=[f"Finished floor {floor:g} ft; illustrative exterior grade {grade:g} ft; crawl ground {base:g} ft.",
               f"Floor frame underside {underside:g} ft; clear crawl height {underside-base:g} ft before services.",
               'Raised-floor access, partial excavation and sealed ground are concept reservations.',
               'Entry approach/ramp and crawl hatch geometry are shown in the native site views.',
               'Private bedroom vaults and rear public vaults terminate at full-height separating walls.',
               'Ten-foot support ceilings enclose their rooms; roof voids do not join occupied bedroom volumes.',
               'Motorized gable shades serve each room; hardware and service access remain product-dependent.',
               'Drainage, footings, loads, moisture control, sound isolation and installation remain unverified.']
        for index, note in enumerate(notes):
            drawing.text(125,930+index*39,note,15,draw_plan.MUTED)
    draw_plan.footer(drawing,'04 / ENCLOSURE + CRAWLSPACE')
    drawing.save()



def draw_native_arrival(drawing, data):
    foundation = data.get('foundation', {})
    ramp = foundation.get('entry_ramp_rect')
    if not ramp:
        BASE_SITE_INSET(drawing,data)
        return
    drawing.text(110,1015,'ARRIVAL / EXPORTED RAISED-FLOOR APPROACH',16,draw_plan.INK,bold=True)
    view = draw_plan.Plan(drawing,(250,1450),5.5)
    view.rect((0,0,compact_design.WIDTH,compact_design.DEPTH),'#d9d7cb',draw_plan.INK,1)
    view.rect(compact_design.COURT,'#d0dcbd',draw_plan.GLASS,1)
    view.rect(ramp,'#e6e1d4',draw_plan.INK,1)
    if foundation.get('entry_landing_rect'):
        view.rect(foundation['entry_landing_rect'],'#e6e1d4',draw_plan.INK,1)
    view.text((ramp[0]+ramp[2])/2,(ramp[1]+ramp[3])/2,'RAMP',9,True)
    auxiliary = data.get('auxiliary_service_enclosure', {})
    if auxiliary.get('gross_rect_ft'):
        view.rect(auxiliary['gross_rect_ft'],'#bbc7bf',draw_plan.INK,1)
    hatch = foundation.get('service_hatch_rect')
    if hatch:
        view.line((hatch[0],hatch[1]),(hatch[2],hatch[3]),'#a07750',4)
    notes=['Front is below; no surveyed north is implied.',
           'Ramp and utility enclosure derive from the native datum export.',
           'Illustrative exterior grade: -1.5 ft; dwelling finish: 0 ft.',
           'Entry approach rises to -0.06 ft; threshold detail remains unverified.',
           'Service hatch is on the west side, with a lowered access court.',
           'Utility allowance: 16 sq ft gross, outside the main dwelling.',
           'Site grading, drainage, support and local compliance remain unverified.']
    for index,note in enumerate(notes):
        drawing.text(880,1170+index*38,note,13,draw_plan.MUTED)


def render_compact_plan(data_path=None, output_dir=OUTPUT):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    draw_plan.design = compact_design
    draw_plan.room_labels = finished_room_labels
    draw_plan.draw_site_inset = draw_native_arrival
    data_path = Path(data_path) if data_path else None
    data = json.loads(data_path.read_text()) if data_path else compact_design.plan_data()
    if data.get('footprint') != [0,0,compact_design.WIDTH,compact_design.DEPTH]:
        raise ValueError('Native receipt does not match compact dimensions')
    auxiliary_area = data.get('auxiliary_service_enclosure', {}).get('gross_area_sqft', 0)
    def measured_header(drawing, title, subtitle):
        BASE_HEADER(drawing,title,subtitle)
        drawing.text(75,172,f'AREA / dwelling {compact_design.AREA:,.0f} sq ft + nonoccupied utility {auxiliary_area:g} sq ft = {compact_design.AREA+auxiliary_area:,.0f} sq ft; open court 280 sq ft excluded.',13,draw_plan.MUTED)
    draw_plan.header = measured_header
    data['dimension_convention'] = 'finished_faces'
    data['selected_direction'] = True
    living_bounds = next(rect for name,rect,height in data['rooms'] if name == 'Living')
    for furnishing in data.get('furnishings', []):
        if 'rug' not in furnishing.get('name', '').lower():
            continue
        footprint = furnishing.get('footprint')
        if not footprint or furnishing.get('rotation',0) != 0:
            continue
        furnishing['native_footprint'] = footprint
        x1,y1,x2,y2 = living_bounds
        furnishing['footprint'] = [[min(x2,max(x1,x)),min(y2,max(y1,y))] for x,y in footprint]
        furnishing['plan_display_note'] = 'Decorative rug symbol clipped to finished living-room bounds; native geometry unchanged.'
    data['proposed'] = data_path is None
    data['title'] = 'Compact A / furnished native concept' if data_path else 'Compact A / dimensional coordination draft'
    data.setdefault('detail_views', compact_design.plan_data()['detail_views'])
    (output_dir/'compact-plan-data.json').write_text(json.dumps(data,indent=2)+'\n')
    draw_plan.draw_floor(output_dir,data)
    draw_plan.draw_details(output_dir,data)
    draw_plan.draw_roof(output_dir,data if 'roof' in data else None)
    draw_enclosure_section(output_dir,data)
    environment = os.environ.copy()
    environment.setdefault('FONTCONFIG_FILE','/opt/homebrew/etc/fonts/fonts.conf')
    for pdf in output_dir.glob('*.pdf'):
        subprocess.run(['pdftoppm','-png','-r','144','-singlefile',str(pdf),str(pdf.with_suffix(''))],
                       check=True,env=environment,capture_output=True)
    receipt = {'status':'unreviewed native-derived drawing candidates' if data_path else 'unreviewed dimensional drafts',
               'units':'feet','dimension_convention':'finished_faces','gross_enclosed_sqft':compact_design.AREA,
               'native_plan_data':str(data_path) if data_path else None,
               'native_plan_data_sha256':hashlib.sha256(data_path.read_bytes()).hexdigest() if data_path else None,
               'design_sha256':hashlib.sha256(Path(compact_design.__file__).read_bytes()).hexdigest(),
               'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'native_sha256':data.get('native_sha256'),
               'auxiliary_service_enclosure_sqft':auxiliary_area,
               'combined_enclosed_sqft':compact_design.AREA+auxiliary_area,
               'files':[{'path':file.name,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()} for file in sorted(output_dir.iterdir()) if file.suffix in ('.pdf','.svg','.png')]}
    (output_dir/'plan-source.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(output_dir)
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,help='Actual rebuilt native plan-data receipt.')
    parser.add_argument('--output-dir',type=Path,default=OUTPUT)
    arguments = parser.parse_args(argv)
    render_compact_plan(arguments.data,arguments.output_dir)


if __name__ == '__main__':
    main()
