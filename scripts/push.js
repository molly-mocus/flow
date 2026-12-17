const assert = require('node:assert/strict');
const handlers = {};
let shown;
global.self = {
  addEventListener: (name, cb) => handlers[name] = cb,
  registration: {showNotification: (title, options) => shown = {title,...options}}
};
require('../rx-worker.js');
for (const [kind, body, title] of [
  ['rx', 'Chưa xác nhận · 09:00 · A · 1 viên\n09:00 · B · 2 viên','💊 09:00 · A · 1 viên +1'],
  ['meal', 'Đến cữ ăn 10:00. Kiểm tra và ghi lượng thực dùng.', '🍽️ Giờ ăn · 10:00'],
  ['finish', '11:00 · Kiểm tra túi truyền.\nA · 500 ml · dự kiến hết 11:10','💧 A · 500 ml · dự kiến hết 11:10']
]) {
  handlers.push({data:{text:()=>JSON.stringify({kind,body})},waitUntil(){}});
  assert.equal(shown.body, body);
  assert.equal(shown.title, title);
  assert.equal(shown.tag, 'flow-'+kind);
}
// Exercise the actual sender allowlist without issuing network requests.
const source = require('node:fs').readFileSync('supabase/functions/flow-reminder/index.ts','utf8');
const pattern = new RegExp(source.split('if(!/')[1].split('/.test(sub.endpoint)')[0]);
assert(pattern.test('https://web.push.apple.com/test-A'));
assert(pattern.test('https://fcm.googleapis.com/fcm/send/a:b_C-123'));
assert(!pattern.test('https://fcm.googleapis.com.example.com/fcm/send/a:b_C-123'));
assert(!pattern.test('https://fcm.googleapis.com/fcm/send/../../admin'));
