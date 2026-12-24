import test from 'node:test'
import assert from 'node:assert/strict'
import worker, { parse } from '../worker/index.js'

const now = Date.parse('2026-12-25T00:00:00Z')
const good = { company: '가나 제조', name: '홍길동 대표', phone: '010-1234-5678', email: 'a@example.com', industry: '제조', wish_date: '2099-01-05', place: '회사 방문', note: '', agree: true }
const env = { ADMIN_EMAIL: 'admin@example.com', ADMIN_PHONE: '01000000000', RESEND_API_KEY: 'r', MAIL_FROM: 'x@example.com', SOLAPI_API_KEY: 'k', SOLAPI_API_SECRET: 's', SOLAPI_SENDER: '0630000000' }
const post = (body, e, origin = 'https://ai.letscoding.kr') =>
  worker.fetch(new Request('https://ai.letscoding.kr/api/apply', { method: 'POST', headers: { Origin: origin }, body: JSON.stringify(body) }), e)
function mock(t, handler) {
  const calls = []
  t.mock.method(globalThis, 'fetch', async (url, init) => { calls.push({ url, body: JSON.parse(init.body), headers: init.headers }); return handler(url, calls.length) })
  return calls
}
const okFetch = (url) => Response.json(url.includes('resend') ? { id: '1' } : { groupInfo: { groupId: 'g' }, failedMessageList: [] })

test('입력값 확인', () => {
  assert.equal(parse(good, now).row.phone, '01012345678')
  for (const [k, v] of [['company', ' '], ['phone', '02-123-4567'], ['email', 'a@b'], ['industry', 'x'], ['wish_date', '2026-12-25'], ['wish_date', '2027-02-30'], ['place', ''], ['agree', 'true']])
    assert.equal(parse({ ...good, [k]: v }, now).field, k)
  assert.equal(parse({ ...good, name: '홍\r\nBcc: x' }, now).row.name, '홍 Bcc: x')
})
test('관리자 이메일, 관리자 문자, 고객 문자를 보낸다', async (t) => {
  const calls = mock(t, okFetch)
  const out = await (await post(good, env)).json()
  assert.equal(out.ok, true); assert.equal(out.notified, true)
  assert.equal(calls.length, 3)
  assert.deepEqual(calls.filter((c) => c.url.includes('solapi')).map((c) => c.body.messages[0].to), ['01000000000', '01012345678'])
  assert.equal(calls.some((c) => c.body.messages?.[0].kakaoOptions), false)
})
test('템플릿이 있으면 알림톡으로 보낸다', async (t) => {
  const calls = mock(t, okFetch)
  await post(good, { ...env, SOLAPI_PF_ID: 'PF', SOLAPI_APPLY_TEMPLATE_ID: 'A', SOLAPI_ADMIN_TEMPLATE_ID: 'B' })
  const m = calls.filter((c) => c.url.includes('solapi')).map((c) => c.body.messages[0])
  assert.deepEqual(m.map((x) => x.kakaoOptions.templateId), ['B', 'A'])
  assert.equal(m[1].kakaoOptions.variables['#{회사명}'], '가나 제조')
})
test('아무 곳에도 전달되지 않으면 접수됐다고 하지 않고, 고객에게도 보내지 않는다', async (t) => {
  assert.equal((await post(good, {})).status, 503)
  const calls = mock(t, () => new Response('', { status: 500 }))
  assert.equal((await post(good, env)).status, 503)
  assert.equal(calls.length, 2)
})
test('메일이 실패해도 문자가 가면 접수한다', async (t) => {
  mock(t, (url) => (url.includes('resend') ? new Response('', { status: 500 }) : okFetch(url)))
  assert.equal((await post(good, env)).status, 200)
})
test('다른 사이트, 잦은 요청, 자동 등록을 막는다', async (t) => {
  const calls = mock(t, okFetch)
  assert.equal((await post(good, env, 'https://evil.example')).status, 403)
  assert.equal((await post(good, { ...env, LIMITER: { limit: async () => ({ success: false }) } })).status, 429)
  assert.equal((await post({ ...good, website: 'x' }, env)).status, 200)
  assert.equal(calls.length, 0)
})
