// 예전에 메인에 있던 엑셀 워크숍의 교시별 링크를 새 주소로 보낸다.
if (/^#(lesson|title)/.test(location.hash)) location.replace('/excel/' + location.hash)

const sticky = document.querySelector('.sticky')
const seen = new Set()
const watch = new IntersectionObserver((es) => {
  for (const e of es) e.isIntersecting ? seen.add(e.target) : seen.delete(e.target)
  sticky.classList.toggle('off', seen.size > 0)
})
document.querySelectorAll('.hero .btn, #contact').forEach((el) => watch.observe(el))

const form = document.querySelector('#apply')
const status = form.querySelector('.status')
const button = form.querySelector('button')
const tomorrow = new Date(Date.now() + 33 * 3600000).toISOString().slice(0, 10)
form.wish_date.min = tomorrow

const messages = {
  company: '회사명을 입력해 주세요.', name: '담당자 이름과 직책을 입력해 주세요.', phone: '휴대전화 번호를 확인해 주세요.',
  email: '이메일 주소를 확인해 주세요.', industry: '업종을 골라 주세요.', wish_date: '내일 이후 날짜를 골라 주세요.',
  place: '교육 장소를 골라 주세요.', agree: '개인정보 수집·이용에 동의해 주세요.',
}
const mark = (key, text) => {
  document.getElementById(key + '-e').textContent = text
  form.elements[key].setAttribute('aria-invalid', String(!!text))
}
const valid = (key) => {
  const el = form.elements[key]
  if (!el.checkValidity() || (el.type !== 'checkbox' && !el.value.trim())) return false
  return key !== 'phone' || /^01[016789]\d{7,8}$/.test(el.value.replace(/\D/g, ''))
}
form.addEventListener('input', (e) => { if (messages[e.target.name] && valid(e.target.name)) mark(e.target.name, '') })

form.addEventListener('submit', async (e) => {
  e.preventDefault()
  status.textContent = ''
  const wrong = Object.keys(messages).filter((k) => { const ok = valid(k); mark(k, ok ? '' : messages[k]); return !ok })
  if (wrong.length) return form.elements[wrong[0]].focus()
  const data = Object.fromEntries(new FormData(form))
  data.agree = form.agree.checked
  button.disabled = true
  button.textContent = '보내는 중입니다'
  try {
    const res = await fetch('/api/apply', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) })
    const out = await res.json().catch(() => ({}))
    if (!res.ok || !out.ok) {
      if (out.field) { mark(out.field, out.error); form.elements[out.field].focus() }
      else status.textContent = out.error || '접수하지 못했습니다. 010-5679-0072로 연락해 주세요.'
      return
    }
    document.querySelector('#doneText').textContent = out.notified
      ? '입력하신 번호로 확인 메시지를 보냈습니다. 일정 확인을 위해 곧 연락드리겠습니다.'
      : '일정 확인을 위해 입력하신 번호로 곧 연락드리겠습니다.'
    document.querySelector('#doneId').textContent = out.id || ''
    form.hidden = true
    const done = document.querySelector('#done')
    done.hidden = false
    done.focus()
  } catch {
    status.textContent = '인터넷 연결을 확인하고 다시 눌러 주세요. 계속 안 되면 010-5679-0072로 연락해 주세요.'
  } finally {
    button.disabled = false
    button.textContent = '교육 신청하기'
  }
})
