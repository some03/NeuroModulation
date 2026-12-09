import * as THREE from './vendor/three.module.js';

export function paperGlyph(kind) {
  if (kind === '感覚' || kind === '介在') {
    const geometry = new THREE.CylinderGeometry(.43, .43, .16, kind === '感覚' ? 3 : 6);
    geometry.rotateX(Math.PI / 2); return geometry;
  }
  const geometry = new THREE.SphereGeometry(.38, 10, 6); geometry.scale(1, .7, .3); return geometry;
}

export function anatomyGeometry(anatomy) {
  const points = anatomy.centerline.map(([x,y]) => new THREE.Vector3((x-820)/16,(680-y)/16,-.3));
  const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal');
  const left=[], right=[];
  for(let i=0;i<=100;i++) {
    const t=i/100,p=curve.getPoint(t),tangent=curve.getTangent(t);
    const j=t*(anatomy.centerline.length-1), k=Math.min(Math.floor(j),anatomy.centerline.length-2),u=j-k;
    const radius=THREE.MathUtils.lerp(anatomy.centerline[k][2],anatomy.centerline[k+1][2],u)/16;
    const normal=new THREE.Vector3(-tangent.y,tangent.x,0).normalize().multiplyScalar(radius);
    left.push(p.clone().add(normal));right.push(p.clone().sub(normal));
  }
  return {outline:[...left,...right.reverse(),left[0]],centerline:curve.getPoints(100)};
}

export function makeAnatomyGroup(data) {
  const group=new THREE.Group(),shape=anatomyGeometry(data.anatomy);
  const contour=new THREE.Line(new THREE.BufferGeometry().setFromPoints(shape.outline),new THREE.LineBasicMaterial({color:0xa4abad,transparent:true,opacity:.62}));
  group.add(contour);
  const path=new THREE.Shape(shape.outline.map(p=>new THREE.Vector2(p.x,p.y)));
  const surface=new THREE.Mesh(new THREE.ShapeGeometry(path),new THREE.MeshBasicMaterial({color:0x89979b,transparent:true,opacity:.07,side:THREE.DoubleSide,depthWrite:false}));
  surface.position.z=-.35;group.add(surface);
  const nuclei=new THREE.Group();nuclei.name='nuclei';
  const geometry=new THREE.SphereGeometry(.15,7,5);
  for(const cell of data.anatomy.nuclei){const node=new THREE.Mesh(geometry,new THREE.MeshBasicMaterial({color:0xadb3b5}));node.position.set(...cell.position);node.userData.cellId=cell.id;nuclei.add(node);}
  group.add(nuclei);return group;
}

export function drawPaperBody(ctx,w,h,data,selectedId,highlightedCells=null){
  const {outline}=anatomyGeometry(data.anatomy);
  const extent=[...outline,...data.anatomy.nuclei.map(c=>new THREE.Vector3(...c.position))];
  const bounds=new THREE.Box3().setFromPoints(extent),size=bounds.getSize(new THREE.Vector3()),center=bounds.getCenter(new THREE.Vector3());
  const scale=Math.min((w-24)/size.x,(h-36)/size.y);
  const project=p=>[w/2+(p.x-center.x)*scale,h/2-3-(p.y-center.y)*scale];
  ctx.lineWidth=1;ctx.strokeStyle='#acb4b6';ctx.fillStyle='rgba(174,181,182,.08)';ctx.beginPath();
  outline.forEach((p,i)=>{const[x,y]=project(p);if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y);});ctx.fill();ctx.stroke();
  for(const cell of data.anatomy.nuclei){const[x,y]=project(new THREE.Vector3(...cell.position));const lit=highlightedCells?highlightedCells.has(cell.id):cell.id===selectedId;ctx.fillStyle=lit?'#ef943d':'#a8afb1';ctx.beginPath();ctx.arc(x,y,lit?3:1.2,0,Math.PI*2);ctx.fill();}
  const[x,y]=project(new THREE.Vector3((173-820)/16,(680-382)/16,0));ctx.fillStyle='#ef943d';ctx.font='10px ui-monospace,monospace';ctx.fillText('頭',x-5,y-9);
  ctx.fillStyle='#b5bfc2';ctx.fillText('Fig.1 · 左側／中央の核 · 模式外形',7,h-7);
}
