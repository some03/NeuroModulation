import * as THREE from './vendor/three.module.js';

// Presentation-only depth for the flat paper graph. Preserve source coordinates
// and any supplied 3D/anatomical positions; this is not anatomical reconstruction.
export function schematicDepthPosition(item, enabled = false) {
  const position = [...item.position];
  if (!enabled || item.positionKind !== 'schematic' || position[2] !== 0) return position;
  let hash = 2166136261;
  for (const character of item.id) hash = Math.imul(hash ^ character.charCodeAt(0), 16777619) >>> 0;
  const phase = hash / 4294967296 * Math.PI * 2;
  position[2] = 6 * Math.sin(phase) + 2 * Math.sin(position[0] * .22 + position[1] * .17);
  return position;
}

// A cell glyph, not reconstructed neuronal morphology.
export function cellGlyphGeometry() {
  const stem = new THREE.CylinderGeometry(.12, .12, 1.65, 6, 1);
  const tip = new THREE.OctahedronGeometry(.22, 0); tip.translate(0, .98, 0);
  const pieces = [stem.toNonIndexed(), tip];
  const merged = new THREE.BufferGeometry();
  for (const name of ['position', 'normal']) {
    const arrays = pieces.map(g => g.getAttribute(name).array);
    const joined = new Float32Array(arrays.reduce((sum, a) => sum + a.length, 0));
    let offset = 0; for (const a of arrays) { joined.set(a, offset); offset += a.length; }
    merged.setAttribute(name, new THREE.BufferAttribute(joined, 3));
  }
  stem.dispose(); pieces.forEach(g => g.dispose());
  merged.computeBoundingSphere(); return merged;
}

// One existing edge becomes one curve; no extra synapses or junctions are added.
export function edgeCurve(source, target, seed = 0, steps = 12) {
  const a = new THREE.Vector3(...source), b = new THREE.Vector3(...target);
  const delta = b.clone().sub(a), length = delta.length();
  if (!length) return [a, b];
  const lateral = new THREE.Vector3(-delta.z, 0, delta.x);
  if (lateral.lengthSq() < .001) lateral.set(1, 0, 0);
  lateral.normalize().multiplyScalar(Math.min(8, length * .14) * (seed % 2 ? 1 : -1));
  const c1 = a.clone().lerp(b, .24).add(lateral);
  const c2 = a.clone().lerp(b, .77).add(lateral.clone().multiplyScalar(.65));
  // Slightly bundle long-range connections toward the shared schematic axis.
  if (Math.abs(delta.y) > 13) { c1.x *= .6; c1.z *= .6; c2.x *= .6; c2.z *= .6; }
  return new THREE.CubicBezierCurve3(a, c1, c2, b).getPoints(steps);
}

export function curveSegments(points) {
  const output = [];
  for (let i = 1; i < points.length; i++) output.push(...points[i - 1].toArray(), ...points[i].toArray());
  return output;
}

