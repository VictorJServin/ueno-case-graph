/* Run with node tests/test_network_physics.cjs. Uses the shipped d3, no packages. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const d3 = require('../site/js/vendor/d3.min.js');
const UC = {views: {}};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../site/js/network.js'), 'utf8'), {window: {UC}, d3});
const defaults = () => ({gravity: 0.055, repulsion: 1, distance: 65, collision: 12, damping: 0.45});
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
const pair = () => [{id: 'a', deg: 1, r: 10, x: -30, y: 20}, {id: 'b', deg: 1, r: 10, x: 35, y: -25}];
const edges = [{source: 'a', target: 'b'}];
const position = nodes => nodes.map(n => [n.x, n.y]);

(async () => {
  let ticks = 0;
  const nodes = pair(), settings = defaults();
  const engine = UC.networkPhysics(nodes, edges, settings, 900, 600, () => ticks++);
  engine.pin(nodes[0], 43, -27);
  engine.play();
  await wait(110);
  assert.ok(ticks > 0, 'Play advances the live simulation');
  assert.deepEqual([nodes[0].x, nodes[0].y], [43, -27], 'Pinned node stays exactly in place');
  engine.pause();
  const paused = position(nodes), pausedTicks = ticks;
  settings.repulsion = 2.5; engine.configure(); engine.reheat();
  await wait(90);
  assert.deepEqual(position(nodes), paused, 'Force adjustments do not move a paused graph');
  assert.equal(ticks, pausedTicks, 'Paused timer does not dispatch ticks');
  engine.unpin(nodes[0]); engine.play();
  await wait(90);
  assert.notDeepEqual([nodes[0].x, nodes[0].y], [43, -27], 'Unpinned node responds to forces');
  engine.dispose();
  const finalPositions = position(nodes), finalTicks = ticks;
  engine.play(); engine.reheat();
  await wait(90);
  assert.deepEqual(position(nodes), finalPositions, 'Disposed simulation cannot restart');
  assert.equal(ticks, finalTicks, 'Navigation teardown stops callbacks');

  function settledDistance(distance) {
    const list = pair(), config = defaults(); config.distance = distance; config.repulsion = 0;
    const physics = UC.networkPhysics(list, edges, config, 800, 600);
    physics.settle(220); physics.dispose();
    return Math.hypot(list[0].x - list[1].x, list[0].y - list[1].y);
  }
  assert.ok(settledDistance(180) > settledDistance(30) * 2, 'Link-distance control changes the resulting layout');

  const large = Array.from({length: 245}, (_, i) => ({id: String(i), deg: i ? 1 : 244, r: 22, x: Math.cos(i * 2.4) * 20 * Math.sqrt(i), y: Math.sin(i * 2.4) * 20 * Math.sqrt(i)}));
  const star = large.slice(1).map(n => ({source: '0', target: n.id}));
  const start = Date.now(), largeEngine = UC.networkPhysics(large, star, defaults(), 1000, 650);
  largeEngine.pin(large[10], 170, -100); largeEngine.settle(220); largeEngine.dispose();
  assert.ok(large.every(n => Number.isFinite(n.x) && Number.isFinite(n.y)), '245-node graph remains finite');
  assert.deepEqual([large[10].x, large[10].y], [170, -100], 'Static/reduced-motion settling also preserves pins');
  console.log('PASS: live movement, pause, force adjustment, pin/unpin, teardown and 245-node layout (' + (Date.now() - start) + 'ms).');
})().catch(error => { console.error(error); process.exitCode = 1; });
