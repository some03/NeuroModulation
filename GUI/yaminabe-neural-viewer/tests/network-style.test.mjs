import { test } from 'node:test';
import assert from 'node:assert/strict';
import { edgeCurve, curveSegments, cellGlyphGeometry } from '../dist/network-style.js';

test('a curved connection preserves both original endpoints and has finite coordinates', () => {
  const a = [-9, 22, 3], b = [17, -14, 8], points = edgeCurve(a, b, 12);
  assert.deepEqual(points[0].toArray(), a); assert.deepEqual(points.at(-1).toArray(), b);
  assert.ok(points.every(p => p.toArray().every(Number.isFinite)));
  assert.equal(curveSegments(points).length, (points.length - 1) * 6);
  assert.deepEqual(edgeCurve(a, b, 12).map(p => p.toArray()), points.map(p => p.toArray()));
});
test('self loops do not produce invalid control coordinates', () => {
  const points = edgeCurve([1, 2, 3], [1, 2, 3]);
  assert.equal(points.length, 2); assert.ok(curveSegments(points).every(Number.isFinite));
});
test('glyph is a small vertical symbol with a valid bounding volume', () => {
  const g = cellGlyphGeometry(); g.computeBoundingBox();
  const box = g.boundingBox; assert.ok(box.max.y - box.min.y > 1.5);
  assert.ok(box.max.x - box.min.x < .6); assert.ok(Number.isFinite(g.boundingSphere.radius)); g.dispose();
});
