"""Build a reference-only view from authors' SI4/SI5 and Fig.1 interactive PDF.

Usage: python scripts/import-cook2019.py <SI4.xlsx> <SI5.xlsx> <PDF> <output.json>
Requires openpyxl and PyMuPDF. No simulated activity or movement is generated.
"""
from pathlib import Path
import collections, hashlib, json, re, sys
import fitz
import openpyxl

si4, si5, pdf, output = map(Path, sys.argv[1:])
lists = openpyxl.load_workbook(si4, read_only=True, data_only=True)
neurons, body_muscles = {}, {}
for sheet in ['pharynx', 'sex-shared', 'hermaphrodite specific']:
    for row in lists[sheet].iter_rows(values_only=True):
        if len(row) < 2 or not row[0] or not row[1]: continue
        cell_id, cell_type = str(row[0]).strip(), str(row[1]).strip()
        category = str(row[2] or '') if len(row) > 2 else ''
        if 'neuron' in cell_type or cell_type == 'sensory':
            neurons[cell_id] = {'type': cell_type, 'category': category}
        if re.fullmatch(r'[dv]BWM[LR]\d+', cell_id): body_muscles[cell_id] = {}
assert len(neurons) == 302 and len(body_muscles) == 95

document = fitz.open(pdf)
widgets = [{'name': widget.field_name, 'rect': list(widget.rect)} for widget in document[0].widgets()]
positions = {}
for widget in widgets:
    match = re.fullmatch(r'(.+)node(1|HL|L)', widget['name'])
    if not match: continue
    cell_id, suffix = match.groups()
    priority = {'1': 3, 'HL': 2, 'L': 1}[suffix]
    if cell_id in positions and positions[cell_id][0] >= priority: continue
    x0, y0, x1, y1 = widget['rect']
    positions[cell_id] = (priority, [(x0+x1)/2, (y0+y1)/2])
def normalize_id(cell_id): return str(cell_id).strip().lower().replace(' ', '')
position_ids = {normalize_id(k): k for k in positions}
text_positions={}
for word in document[0].get_text('words'):
    x0,y0,x1,y1,label=word[:5]
    text_positions.setdefault(normalize_id(label),[(x0+x1)/2,(y0+y1)/2])
def figure_position(cell_id):
    key=normalize_id(cell_id)
    raw = positions[position_ids[key]][1] if key in position_ids else text_positions[key]
    return [round((raw[0]-820)/16, 5), round((680-raw[1])/16, 5), 0]

cells = []
for cell_id, meta in neurons.items():
    kind = {'sensory': '感覚', 'interneuron': '介在', 'motorneuron': '運動'}.get(meta['type'], '神経')
    cells.append({'id':cell_id, 'kind':kind, 'sourceType':meta['type'], 'category':meta['category'], 'position':figure_position(cell_id), 'positionKind':'schematic'})
muscles = [{'id':cell_id,'position':figure_position(cell_id),'positionKind':'schematic'} for cell_id in body_muscles]

centerline = [[173,382,2],[225,408,11],[350,443,25],[480,442,28],[605,402,27],[748,333,32],[880,289,34],[1028,279,37],[1177,317,43],[1295,401,44],[1363,518,42],[1380,659,36],[1344,800,28],[1260,910,20],[1160,956,12],[1075,995,0]]
def in_body(x, y):
    # The PDF also has obsolete duplicate widgets over the graph. Keep only
    # nuclei within the main illustrated body; the pharynx inset is excluded.
    for (ax,ay,ar),(bx,by,br) in zip(centerline,centerline[1:]):
        dx,dy=bx-ax,by-ay
        t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
        if (x-ax-t*dx)**2+(y-ay-t*dy)**2 <= (ar+(br-ar)*t+12)**2: return True
    return False
body_points = []
for widget in widgets:
    match = re.fullmatch(r'(.+)neuron1', widget['name'])
    if not match: continue
    cell_id = match[1]
    # Fig.1 explicitly shows left/midline nuclei, omitting right homologues.
    # An unqualified paired label maps only to its left-side representative.
    represented = cell_id if cell_id in neurons else cell_id+'L' if cell_id+'L' in neurons else None
    if not represented: continue
    x0,y0,x1,y1=widget['rect']; x,y=(x0+x1)/2,(y0+y1)/2
    if not in_body(x,y): continue
    body_points.append({'id':represented, 'figurePosition':[round(x,4),round(y,4)], 'position':[round((x-820)/16,5),round((680-y)/16,5),0], 'sourceLabel':cell_id})

weights = openpyxl.load_workbook(si5, read_only=True, data_only=True)
id_lookup = {normalize_id(k):k for k in [*neurons,*body_muscles]}
neural_edges, nmj, muscle_gaps = [], [], []
for kind, sheet_name in [('chemical','hermaphrodite chemical'),('gap','hermaphrodite gap jn symmetric')]:
    rows=list(weights[sheet_name].iter_rows(values_only=True))
    columns={j:id_lookup.get(normalize_id(v)) for j,v in enumerate(rows[2]) if j>=3 and v is not None}
    for row in rows[3:]:
        if len(row)<3 or row[2] is None: continue
        a=id_lookup.get(normalize_id(row[2]))
        if not a: continue
        for j,b in columns.items():
            if not b or j>=len(row) or not isinstance(row[j],(int,float)) or row[j]<=0: continue
            w=row[j]
            edge={'id':f'{kind}:{a}:{b}','source':a,'target':b,'kind':kind,'weight':w,'weightUnit':'serial EM sections'}
            if a in neurons and b in neurons:
                if kind=='chemical' or a<=b: neural_edges.append(edge)
            elif kind=='chemical' and a in neurons and b in body_muscles: nmj.append(edge)
            elif kind=='gap' and a in body_muscles and b in body_muscles and a<=b: muscle_gaps.append(edge)

assert len({c['id'] for c in cells}) == 302
assert all(m['position'] for m in muscles)
reference={
 'format':'yaminabe-replay/1','paperReference':True,
 'title':'Cook 2019 / 雌雄同体・構造参照', 'layoutKind':'schematic',
 'cells':cells,'edges':neural_edges,'muscles':muscles,'neuromuscularEdges':nmj,'muscleGapEdges':muscle_gaps,
 'modules':[], 'units':{'voltage':'mV','inputs':'pA','muscles':'未記録','body':'図上座標'},
 'runs':[{'id':'cook-structure','label':'構造参照（活動未記録）','times':[0], 'controller':{'state':'unrecorded'},'evaluation':'運動記録なし'}],
 'anatomy':{
  'nuclei':body_points,'coordinateKind':'paper-illustration-2d','missingRightHomologues':True,
  'note':'Fig.1の左側・中央の核。右側相同細胞は原図で省略。形状は図を基にした模式外形。',
  'centerline':centerline,
  'centerlineSource':'hand-traced schematic from Cook et al. 2019 interactive Fig.1, not measured body coordinates'
 },
 'provenance':{
  'citation':'Cook et al. (2019), Nature 571, 63–71', 'doi':'10.1038/s41586-019-1352-7',
  'paperUrl':'https://www.nature.com/articles/s41586-019-1352-7',
  'matrixUrl':'https://wormwiring.org/si/SI%205%20Connectome%20adjacency%20matrices%2C%20corrected%20July%202020.xlsx',
  'cellListUrl':'https://wormwiring.org/si/SI%204%20Cell%20lists.xlsx',
  'figureUrl':'https://wormwiring.org/papers/Interactive-Diagram.pdf',
  'matrixVersion':'corrected July 2020',
  'networkPositionMeaning':'Coordinates of cell-node annotation rectangles in interactive Fig.1 (force-directed schematic). z=0; not reconstructed 3D anatomy.',
  'scope':'302 neurons and 95 body-wall muscles. Other muscles and non-muscle end organs excluded.',
  'reconstructionNote':'Author adjacency data combine animals and include extrapolated connections; individual extrapolation flags are not present in this matrix.',
  'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [si4,si5,pdf]}
 }
}
Path(output).write_text(json.dumps(reference,ensure_ascii=False,separators=(',',':')))
print(json.dumps({'neurons':len(cells),'bodyWallMuscles':len(muscles),'neuralEdges':dict(collections.Counter(e['kind'] for e in neural_edges)),'neuromuscularEdges':len(nmj),'muscleGapEdges':len(muscle_gaps),'nucleiShown':len(body_points),'output':str(output)},ensure_ascii=False))
