const assert = require('node:assert/strict');
const {version, status, issues, missing} = require('../assets/app.js');
assert.equal(status('8.10','8.9'),0);
assert.equal(status('8.3.1','8.3'),0);
assert.equal(status('8.3','8.3.0'),2);
assert.equal(status('7.4','8.3'),2);
for (const x of ['', '8.x', '8.0+', '8.1.0beta', '8']) {
  assert.equal(version(x),null);
  assert.equal(status(x,'8.3'),1);
}
assert.deepEqual(missing(['PDO','imagick'],['pdo']),['imagick']);
assert.equal(issues('PHP Parse error: x\nPHP Fatal error: y\nPHP Deprecated: z\nPHP Warning: a\nPHP Recoverable fatal error: b\nnotice'),5);
const { report, comparePixels } = require('../assets/app.js');
const example = require('../docs/example.json');
assert.deepEqual(report({...example,demo:true},example.target),example);
assert.throws(()=>report(example,'8.x'));
assert.equal(comparePixels([0,0,0,255,0,0,0,255],[16,0,0,255,0,17,0,255]),1);
