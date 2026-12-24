const INDUSTRIES = ['제조', '건설·건자재', '유통', '기타']
const PLACES = ['회사 방문', '렛츠코딩 AI 실습실']
const json = (body, status = 200) =>
  Response.json(body, { status, headers: { 'Cache-Control': 'no-store' } })
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('')
const today = (now = Date.now()) => new Date(now + 9 * 3600000).toISOString().slice(0, 10)

// 입력값을 다듬고 확인한다. 문제가 있으면 { error, field }를 돌려준다.
export function parse(input, now = Date.now()) {
  const line = (key, max) => String(input?.[key] ?? '').replace(/[\u0000-\u001f\u007f\u2028\u2029]+/g, ' ').trim().slice(0, max)
  const row = {
    company: line('company', 60),
    name: line('name', 40),
    phone: line('phone', 20).replace(/\D/g, ''),
    email: line('email', 120),
    industry: line('industry', 20),
    wish_date: line('wish_date', 10),
    place: line('place', 20),
    note: String(input?.note ?? '').trim().slice(0, 1000),
  }
  const bad = (field, error) => ({ field, error })
  if (!row.company) return bad('company', '회사명을 입력해 주세요.')
  if (!row.name) return bad('name', '담당자 이름과 직책을 입력해 주세요.')
  if (!/^01[016789]\d{7,8}$/.test(row.phone)) return bad('phone', '휴대전화 번호를 확인해 주세요.')
  if (!/^[^\s@<>,;]+@[^\s@<>,;]+\.[^\s@<>,;]+$/.test(row.email)) return bad('email', '이메일 주소를 확인해 주세요.')
  if (!INDUSTRIES.includes(row.industry)) return bad('industry', '업종을 골라 주세요.')
  const day = Date.parse(row.wish_date + 'T00:00:00Z')
  if (!/^\d{4}-\d{2}-\d{2}$/.test(row.wish_date) || Number.isNaN(day) || new Date(day).toISOString().slice(0, 10) !== row.wish_date || row.wish_date <= today(now))
    return bad('wish_date', '내일 이후 날짜를 골라 주세요.')
  if (!PLACES.includes(row.place)) return bad('place', '교육 장소를 골라 주세요.')
  if (input?.agree !== true) return bad('agree', '개인정보 수집·이용에 동의해 주세요.')
  return { row }
}

async function mailAdmin(env, a) {
  if (!env.RESEND_API_KEY || !env.MAIL_FROM || !env.ADMIN_EMAIL) return 'off'
  const res = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { Authorization: 'Bearer ' + env.RESEND_API_KEY, 'Content-Type': 'application/json', 'Idempotency-Key': a.id },
    body: JSON.stringify({
      from: env.MAIL_FROM,
      to: [env.ADMIN_EMAIL],
      reply_to: a.email,
      subject: `[ERP 교육 신청] ${a.company} ${a.name}`,
      text: [
        `접수번호: ${a.id}`, `회사명: ${a.company}`, `담당자: ${a.name}`, `연락처: ${a.phone}`, `이메일: ${a.email}`,
        `업종: ${a.industry}`, `희망 날짜: ${a.wish_date}`, `교육 장소: ${a.place}`, '', '지금 쓰는 ERP와 불편한 점:', a.note || '(적지 않음)',
      ].join('\n'),
    }),
    signal: AbortSignal.timeout(10000),
  })
  return res.ok ? 'accepted' : 'failed'
}

// 알림톡 템플릿이 등록되기 전에는 같은 내용을 문자로 보낸다.
async function talk(env, to, templateId, text, variables) {
  if (!env.SOLAPI_API_KEY || !env.SOLAPI_API_SECRET || !env.SOLAPI_SENDER || !to) return 'off'
  const date = new Date().toISOString()
  const salt = crypto.randomUUID().replaceAll('-', '')
  const enc = new TextEncoder()
  const key = await crypto.subtle.importKey('raw', enc.encode(env.SOLAPI_API_SECRET), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign'])
  const signature = hex(await crypto.subtle.sign('HMAC', key, enc.encode(date + salt)))
  const message = { to, from: env.SOLAPI_SENDER, text }
  if (env.SOLAPI_PF_ID && templateId) {
    message.type = 'ATA'
    message.kakaoOptions = { pfId: env.SOLAPI_PF_ID, templateId, disableSms: false, variables }
  }
  const res = await fetch('https://api.solapi.com/messages/v4/send-many/detail', {
    method: 'POST',
    headers: {
      Authorization: `HMAC-SHA256 apiKey=${env.SOLAPI_API_KEY}, date=${date}, salt=${salt}, signature=${signature}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ messages: [message] }),
    signal: AbortSignal.timeout(10000),
  })
  if (!res.ok) return 'failed'
  const result = await res.json()
  return result.failedMessageList?.length || !result.groupInfo ? 'failed' : 'accepted'
}

const attempt = (label, work) => work.catch((e) => (console.error(label, e?.name, e?.message), 'failed'))

async function apply(request, env) {
  if (request.headers.get('Origin') !== new URL(request.url).origin) return json({ error: '잘못된 요청입니다.' }, 403)
  if (env.LIMITER) {
    const { success } = await env.LIMITER.limit({ key: request.headers.get('CF-Connecting-IP') ?? 'unknown' })
    if (!success) return json({ error: '잠시 뒤에 다시 신청해 주세요.' }, 429)
  }
  const raw = await request.text()
  if (raw.length > 8000) return json({ error: '입력한 내용이 너무 깁니다.' }, 413)
  let input
  try { input = JSON.parse(raw) } catch { return json({ error: '잘못된 요청입니다.' }, 400) }
  if (input?.website) return json({ ok: true }) // 사람에게는 보이지 않는 칸. 자동 등록 프로그램만 채운다.
  const { row, ...problem } = parse(input)
  if (!row) return json(problem, 400)

  const id = 'ERP-' + today().replaceAll('-', '').slice(2) + '-' + crypto.randomUUID().slice(0, 6).toUpperCase()
  const a = { id, ...row }
  let saved = false
  if (env.DB) {
    const recent = await env.DB.prepare('SELECT count(*) AS n FROM applications WHERE phone=? AND created_at>?')
      .bind(a.phone, new Date(Date.now() - 86400000).toISOString()).first().catch(() => null)
    if (recent?.n >= 3) return json({ error: '이미 접수된 신청이 있습니다. 010-5679-0072로 연락해 주세요.' }, 429)
    saved = 'ok' === await attempt('save', env.DB.prepare(
      'INSERT INTO applications(id,created_at,company,name,phone,email,industry,wish_date,place,note) VALUES(?,?,?,?,?,?,?,?,?,?)',
    ).bind(id, new Date().toISOString(), a.company, a.name, a.phone, a.email, a.industry, a.wish_date, a.place, a.note).run().then(() => 'ok'))
  }
  const common = { '#{접수번호}': id, '#{회사명}': a.company, '#{담당자}': a.name, '#{희망날짜}': a.wish_date, '#{교육장소}': a.place }
  const [mail, adminTalk] = await Promise.all([
    attempt('mail', mailAdmin(env, a)),
    attempt('admin talk', talk(env, env.ADMIN_PHONE, env.SOLAPI_ADMIN_TEMPLATE_ID,
      `[ERP 교육 신청]\n${a.company} ${a.name}\n연락처 ${a.phone}\n희망 날짜 ${a.wish_date}\n장소 ${a.place}\n접수번호 ${id}`,
      { ...common, '#{연락처}': a.phone })),
  ])
  // 저장도, 관리자 알림도 되지 않았으면 접수됐다고 말하지 않는다.
  const received = saved || mail === 'accepted' || adminTalk === 'accepted'
  const customerTalk = received
    ? await attempt('customer talk', talk(env, a.phone, env.SOLAPI_APPLY_TEMPLATE_ID,
        `[렛츠코딩] ERP 직접 구축 교육 신청이 접수되었습니다.\n${a.company} ${a.name}님\n희망 날짜 ${a.wish_date}\n교육 장소 ${a.place}\n접수번호 ${id}\n일정 확인을 위해 곧 연락드리겠습니다.\n문의 010-5679-0072`,
        common))
    : 'off'
  if (saved)
    await env.DB.prepare('UPDATE applications SET mail_state=?,admin_talk_state=?,customer_talk_state=? WHERE id=?')
      .bind(mail, adminTalk, customerTalk, id).run().catch((e) => console.error('state', e?.message))
  console.log(JSON.stringify({ id, saved, mail, adminTalk, customerTalk }))
  if (!received) return json({ error: '지금은 접수가 되지 않습니다. 010-5679-0072로 연락해 주세요.' }, 503)
  return json({ ok: true, id, notified: customerTalk === 'accepted' })
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url)
    if (pathname === '/api/apply')
      return request.method === 'POST' ? apply(request, env) : json({ error: '잘못된 요청입니다.' }, 405)
    if (pathname.startsWith('/api/')) return json({ error: '없는 주소입니다.' }, 404)
    return env.ASSETS.fetch(request)
  },
}
