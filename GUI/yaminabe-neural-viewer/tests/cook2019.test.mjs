import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validateRecording} from '../dist/data.js';
import {anatomyGeometry,paperGlyph} from '../dist/paper-anatomy.js';
const reference=JSON.parse(readFileSync(new URL('../dist/data/cook2019-herm.json',import.meta.url)));

test('Cook reference preserves all 302 neurons and 95 actual body-wall muscle IDs',()=>{
 const d=validateRecording(structuredClone(reference));
 assert.equal(d.cells.length,302);assert.equal(d.muscles.length,95);
 assert.equal(new Set(d.cells.map(c=>c.id)).size,302);
 assert.ok(d.cells.some(c=>c.id==='CANL'));assert.ok(d.cells.some(c=>c.id==='VC06'));
 assert.ok(d.muscles.some(m=>m.id==='vBWMR24'));assert.ok(!d.muscles.some(m=>m.id==='vBWML24'));
 assert.ok(d.cells.every(c=>c.positionKind==='schematic'&&c.position[2]===0));
});
test('Cook edges preserve direction, matrix weights and single gap pairs',()=>{
 assert.equal(reference.edges.filter(e=>e.kind==='chemical').length,3709);
 const gaps=reference.edges.filter(e=>e.kind==='gap');assert.equal(gaps.length,1105);
 assert.ok(gaps.every(e=>e.source<=e.target));
 assert.equal(new Set(gaps.map(e=>[e.source,e.target].sort().join(':'))).size,gaps.length);
 assert.equal(reference.edges.find(e=>e.source==='I1L'&&e.target==='I2L'&&e.kind==='chemical').weight,10);
 assert.equal(reference.neuromuscularEdges.length,956);assert.equal(reference.muscleGapEdges.length,96);
 assert.ok(reference.neuromuscularEdges.every(e=>e.kind==='chemical'&&e.weightUnit==='serial EM sections'));
});
test('paper structure never fabricates activity, movement or module effects',()=>{
 assert.deepEqual(reference.modules,[]);
 assert.deepEqual(reference.runs[0].times,[0]);
 for(const key of ['voltage','inputs','muscles','body','effects'])assert.equal(reference.runs[0][key],undefined);
 assert.equal(reference.provenance.sha256['cook-si5.xlsx'],'1f4fdbf84746b69b49a8da0816f52787860ce349b638dce37924ba80f90c70c9');
 assert.equal(reference.provenance.matrixVersion,'corrected July 2020');
});
test('body nuclei remain illustration coordinates without mirrored right homologues',()=>{
 const nuclei=reference.anatomy.nuclei;
 assert.equal(nuclei.length,new Set(nuclei.map(n=>n.id)).size);
 assert.ok(nuclei.some(n=>n.id==='ASHL'));assert.ok(!nuclei.some(n=>n.id==='ASHR'));
 assert.equal(reference.anatomy.coordinateKind,'paper-illustration-2d');
 const {outline}=anatomyGeometry(reference.anatomy);
 assert.ok(outline.every(p=>[p.x,p.y,p.z].every(Number.isFinite)));
 assert.ok(outline[0].distanceTo(outline.at(-1))<1e-10);
 for(const kind of ['感覚','介在','運動']){const g=paperGlyph(kind);g.computeBoundingBox();assert.ok(g.boundingBox.max.x>g.boundingBox.min.x);g.dispose();}
});
test('import rejects invalid anatomical and neuromuscular extensions before display',()=>{
 for(const mutate of [d=>d.neuromuscularEdges[0].target='absent',d=>d.muscles[0].position=[0,null,0],d=>d.anatomy.centerline[0][2]=-1,d=>d.anatomy.nuclei[0].id='absent',d=>delete d.anatomy]){
  const d=structuredClone(reference);mutate(d);assert.throws(()=>validateRecording(d));
 }
});
