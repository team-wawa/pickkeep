// 픽킵 AI 정확도 평가 (브라우저 콘솔용)
// 사용: https://pickkeep.vercel.app 을 연 탭에서 실행. 로그인 토큰은 앱이 저장한 값을 쓴다.
// 1) 가짜 공지 이미지 30장을 캔버스로 그리고 2) /analyze 로 보낸 뒤 3) 정답과 비교한다.
// 결과는 window.__eval 에 쌓인다.
const API = 'https://pickkeep-api.onrender.com'

// 정답 시트. dt: 'YYYY-MM-DD' (날짜만) 또는 'YYYY-MM-DDTHH:MM'. 날짜 없으면 null
const CASES = [
  { id: 1, category: 'notice', kind: 'notice', lines: ['[컴퓨터공학과] 성적우수 장학금 신청 안내', '신청서는 12/23(수) 17:00까지', '학과 사무실(공대 2관 305호)에 제출해 주세요.', '문의: 학과 사무실 064-754-0000'], actions: [{ type: 'submission', dt: '2026-12-23T17:00' }] },
  { id: 2, category: 'notice', kind: 'notice', lines: ['졸업작품 계획서 제출 안내', '계획서 파일(pdf)을 12월 28일(월) 23:59까지', 'cs.project@jnu.ac.kr 로 보내 주세요.'], actions: [{ type: 'submission', dt: '2026-12-28T23:59' }] },
  { id: 3, category: 'notice', kind: 'notice', lines: ['독서동아리 신입 부원 모집', '지원은 구글폼으로 받습니다.', '마감: 12/22(화) 18시', 'https://forms.gle/abc123'], actions: [{ type: 'submission', dt: '2026-12-22T18:00' }] },
  { id: 4, category: 'notice', kind: 'notice', lines: ['제5회 교내 아이디어 공모전', '접수 마감은 12월 30일 오후 3시입니다.', '접수처: 창업지원센터 온라인 접수'], actions: [{ type: 'submission', dt: '2026-12-30T15:00' }] },
  { id: 5, category: 'notice', kind: 'notice', lines: ['근로장학생 서류 제출 안내', '12/24(목) 오전 10시까지 통장 사본과', '근로계약서를 행정실에 제출하세요.'], actions: [{ type: 'submission', dt: '2026-12-24T10:00' }] },
  { id: 6, category: 'notice', kind: 'notice', lines: ['송년회 회비 안내', '회비 2만원은 12/21(월)까지 입금해 주세요.', '국민은행 123-45-678901 (예금주 학생회)'], actions: [{ type: 'payment', dt: '2026-12-21', account: '123-45-678901' }] },
  { id: 7, category: 'notice', kind: 'notice', lines: ['MT 참가비 입금 안내', '참가비 30,000원', '12/26(토) 23:59까지', '신한은행 110-123-456789 김하늘'], actions: [{ type: 'payment', dt: '2026-12-26T23:59', account: '110-123-456789' }] },
  { id: 8, category: 'notice', kind: 'notice', lines: ['전공 교재 공동구매', '입금 기한: 12/22(화) 20:00', '카카오뱅크 3333-01-1234567 박서준', '입금자명에 학번을 적어 주세요.'], actions: [{ type: 'payment', dt: '2026-12-22T20:00', account: '3333-01-1234567' }] },
  { id: 9, category: 'notice', kind: 'notice', lines: ['스터디룸 보증금 안내', '보증금 1만원을 12월 29일까지', '우리은행 1002-123-456789 으로 보내 주세요.'], actions: [{ type: 'payment', dt: '2026-12-29', account: '1002-123-456789' }] },
  { id: 10, category: 'notice', kind: 'notice', lines: ['공연 티켓 취소·환불 안내', '12/25(금) 18:00까지 취소하면', '수수료 없이 전액 환불됩니다.'], actions: [{ type: 'refund', dt: '2026-12-25T18:00' }] },
  { id: 11, category: 'notice', kind: 'notice', lines: ['온라인 강의 환불 신청 안내', '환불 신청은 12/24(목)까지 가능합니다.', '이후에는 환불이 어렵습니다.'], actions: [{ type: 'refund', dt: '2026-12-24' }] },
  { id: 12, category: 'ticket', kind: 'notice', lines: ['[공연] 겨울 콘서트 티켓 오픈', '12/22(화) 20:00 예매 오픈', '1인 2매 선착순'], actions: [{ type: 'ticketing', dt: '2026-12-22T20:00' }] },
  { id: 13, category: 'notice', kind: 'notice', lines: ['2027학년도 1학기 수강신청 안내', '수강신청 시작: 12월 28일(월) 10:00', '학번 끝자리별 시간 확인'], actions: [{ type: 'ticketing', dt: '2026-12-28T10:00' }] },
  { id: 14, category: 'ticket', kind: 'notice', lines: ['학생회 굿즈 선착순 판매', '12/23(수) 정오 12시 오픈', '선착순 100명, 현장 수령'], actions: [{ type: 'ticketing', dt: '2026-12-23T12:00' }] },
  { id: 15, category: 'notice', kind: 'notice', lines: ['연말 학술제 안내', '일시: 12/27(일) 14:00', '장소: 공대 3관 201호', '참석 자유'], actions: [{ type: 'event', dt: '2026-12-27T14:00', loc: '201' }] },
  { id: 16, category: 'notice', kind: 'notice', lines: ['신입생 오리엔테이션', '2027년 1월 5일(화) 오전 9시', '장소: 대강당', '신분증 지참'], actions: [{ type: 'event', dt: '2027-01-05T09:00', loc: '대강당' }] },
  { id: 17, category: 'notice', kind: 'notice', lines: ['기말고사 시간표', '컴퓨터구조: 12/22(화) 13:00', '공대 1관 101호, 학생증 지참'], actions: [{ type: 'event', dt: '2026-12-22T13:00', loc: '101' }] },
  { id: 18, category: 'notice', kind: 'notice', lines: ['연말 봉사활동 참가자 안내', '12/26(토) 10:00 제주시청 앞 집합', '장갑과 물을 챙겨 오세요.'], actions: [{ type: 'event', dt: '2026-12-26T10:00', loc: '제주시청' }] },
  { id: 19, category: 'chat', kind: 'chat', lines: ['지민', '나', '지민|12/26 토요일 저녁 7시에 성수에서 볼래?', '나|좋아! 어디서 볼까', '지민|성수역 3번 출구 앞에서 보자'], actions: [{ type: 'appointment', dt: '2026-12-26T19:00' }] },
  { id: 20, category: 'chat', kind: 'chat', lines: ['도윤', '나', '도윤|우리 12/23 점심 12시반에 학식 앞에서 만나', '나|ㅇㅋ 그때 봐'], actions: [{ type: 'appointment', dt: '2026-12-23T12:30' }] },
  { id: 21, category: 'chat', kind: 'chat', lines: ['수아', '나', '수아|크리스마스 이브 12/24 저녁 6시에 홍대입구역 어때?', '나|좋아 2번 출구에서 보자'], actions: [{ type: 'appointment', dt: '2026-12-24T18:00' }] },
  { id: 22, category: 'chat', kind: 'chat', lines: ['동아리 단톡', '나', '선배|12/30 오후 2시에 카페에서 모임 합니다', '나|참석할게요!'], actions: [{ type: 'appointment', dt: '2026-12-30T14:00' }] },
  { id: 23, category: 'gifticon', kind: 'gifticon', lines: ['스타벅스', '아이스 카페 아메리카노 T', '유효기간 2026.12.31', '교환처: 스타벅스 전 매장'], actions: [{ type: 'expiry', dt: '2026-12-31' }] },
  { id: 24, category: 'gifticon', kind: 'gifticon', lines: ['BHC', '뿌링클 + 콜라 1.25L', '유효기간 2027.01.15', '교환처: 전국 BHC 매장'], actions: [{ type: 'expiry', dt: '2027-01-15' }] },
  { id: 25, category: 'gifticon', kind: 'gifticon', lines: ['GS25', '모바일 상품권 5,000원', '유효기간 2026.12.28', '사용처: 전국 GS25'], actions: [{ type: 'expiry', dt: '2026-12-28' }] },
  { id: 26, category: 'gifticon', kind: 'gifticon', lines: ['베스킨라빈스', '파인트 아이스크림 1개', '유효기간 2027.02.03', '교환처: 배스킨라빈스 매장'], actions: [{ type: 'expiry', dt: '2027-02-03' }] },
  { id: 27, category: 'place', kind: 'place', lines: ['성수 감성 카페 모노랩', '서울 성동구 성수동2가', '시그니처: 크림 라떼, 소금빵', '웨이팅이 있어 평일 오후 추천'], actions: [{ type: 'visit', dt: null }] },
  { id: 28, category: 'place', kind: 'place', lines: ['연남동 맛집 면식당', '서울 마포구 연남동', '수제 우동과 튀김이 유명한 곳', '저장해 두고 가보기'], actions: [{ type: 'visit', dt: null }] },
  { id: 29, category: 'notice', kind: 'notice', lines: ['겨울 캠프 참가자 모집', '1) 참가 신청: 12/22(화) 18:00까지 구글폼', '2) 참가비 3만원: 12/24(목)까지 입금', '   제주은행 111-22-333333 학생회', '3) 캠프 당일: 12/28(월) 09:00 학교 정문 집합'], actions: [{ type: 'submission', dt: '2026-12-22T18:00' }, { type: 'payment', dt: '2026-12-24', account: '111-22-333333' }, { type: 'event', dt: '2026-12-28T09:00' }] },
  { id: 30, category: 'notice', kind: 'notice', lines: ['동아리 정기총회 안내', '참석 신청서는 12/21(월) 21:00까지 제출', '총회: 12/23(수) 19:00 학생회관 2층', '불참 시 사전 연락 필수'], actions: [{ type: 'submission', dt: '2026-12-21T21:00' }, { type: 'event', dt: '2026-12-23T19:00', loc: '학생회관' }] },
]

function draw(c) {
  const W = 720
  const cv = document.createElement('canvas')
  const font = '"Malgun Gothic","Apple SD Gothic Neo","Noto Sans CJK KR",sans-serif'
  const ctx = cv.getContext('2d')
  const wrap = (text, max, size) => {
    ctx.font = `${size}px ${font}`
    const out = []
    let line = ''
    for (const ch of text) {
      if (ctx.measureText(line + ch).width > max) { out.push(line); line = ch } else line += ch
    }
    out.push(line)
    return out
  }
  let H = 0
  const items = []
  if (c.kind === 'chat') {
    const [, , ...msgs] = c.lines
    let y = 110
    for (const m of msgs) {
      const [who, text] = m.split('|')
      const ls = wrap(text, 420, 28)
      const h = ls.length * 40 + 30
      items.push({ who, ls, y, h })
      y += h + 24
    }
    H = y + 40
  } else {
    let y = 70
    c.lines.forEach((t, i) => {
      const size = i === 0 ? 36 : 28
      const ls = wrap(t, W - 120, size)
      items.push({ ls, size, y, bold: i === 0 })
      y += ls.length * (size + 16) + (i === 0 ? 24 : 8)
    })
    H = y + 50
  }
  cv.width = W
  cv.height = Math.max(H, 420)
  const bg = { notice: '#ffffff', chat: '#b2c7da', gifticon: '#f4f1ea', place: '#ffffff' }[c.kind]
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, W, cv.height)
  ctx.textBaseline = 'top'
  if (c.kind === 'chat') {
    ctx.fillStyle = '#333'; ctx.font = `bold 30px ${font}`
    ctx.fillText(c.lines[0], 40, 40)
    for (const it of items) {
      const mine = it.who === c.lines[1]
      const bw = 460
      const x = mine ? W - bw - 30 : 30
      ctx.fillStyle = mine ? '#fee500' : '#fff'
      ctx.fillRect(x, it.y, bw, it.h)
      ctx.fillStyle = '#222'; ctx.font = `28px ${font}`
      it.ls.forEach((l, i) => ctx.fillText(l, x + 20, it.y + 15 + i * 40))
      if (!mine) { ctx.fillStyle = '#555'; ctx.font = `20px ${font}`; ctx.fillText(it.who, x, it.y - 24) }
    }
  } else {
    if (c.kind === 'gifticon') { ctx.fillStyle = '#e8e2d2'; ctx.fillRect(0, 0, W, 16) }
    for (const it of items) {
      ctx.fillStyle = '#1a1a1a'
      ctx.font = `${it.bold ? 'bold ' : ''}${it.size}px ${font}`
      it.ls.forEach((l, i) => ctx.fillText(l, 60, it.y + i * (it.size + 16)))
    }
  }
  return cv
}

const token = () => {
  const k = Object.keys(localStorage).find((x) => x.startsWith('sb-') && x.endsWith('-auth-token'))
  return JSON.parse(localStorage.getItem(k)).access_token
}

async function analyze(blob) {
  const fd = new FormData()
  fd.append('file', blob, 'test.png')
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const ctl = new AbortController()
      const t = setTimeout(() => ctl.abort(), 150000)
      const res = await fetch(API + '/analyze', { method: 'POST', headers: { Authorization: 'Bearer ' + token() }, body: fd, signal: ctl.signal })
      clearTimeout(t)
      const body = await res.json().catch(() => null)
      if (res.ok) return { ok: true, body }
      if (attempt === 1 || res.status < 500) return { ok: false, status: res.status, body }
    } catch (e) {
      if (attempt === 1) return { ok: false, error: String(e) }
    }
  }
}

const sameDate = (pred, dt) => {
  if (dt === null) return pred.datetime === null || pred.datetime === undefined
  if (!pred.datetime) return false
  const p = pred.datetime.slice(0, 16)
  if (dt.length === 10) return p.slice(0, 10) === dt
  return !pred.all_day && p === dt
}

function score(c, r) {
  const out = { id: c.id, truth: c.actions.length }
  if (!r.ok) return { ...out, error: r.error || 'HTTP ' + r.status }
  const src = r.body.source || {}
  const preds = r.body.actions || []
  out.category_ok = src.category === c.category
  out.category = src.category
  out.pred_count = preds.length
  out.count_ok = preds.length === c.actions.length
  const used = new Set()
  let type_hit = 0, date_hit = 0, both_hit = 0, acct_total = 0, acct_hit = 0, loc_total = 0, loc_hit = 0
  const detail = []
  for (const t of c.actions) {
    // 종류가 같은 예측 중 아직 안 쓴 것 우선, 없으면 날짜가 같은 것
    let idx = preds.findIndex((p, i) => !used.has(i) && p.action_type === t.type && sameDate(p, t.dt))
    if (idx < 0) idx = preds.findIndex((p, i) => !used.has(i) && p.action_type === t.type)
    if (idx < 0) idx = preds.findIndex((p, i) => !used.has(i) && sameDate(p, t.dt))
    const p = idx >= 0 ? preds[idx] : null
    if (idx >= 0) used.add(idx)
    const th = !!p && p.action_type === t.type
    const dh = !!p && sameDate(p, t.dt)
    if (th) type_hit++
    if (dh) date_hit++
    if (th && dh) both_hit++
    if (t.account) {
      acct_total++
      const vals = (p?.quick_actions || []).filter((q) => q.type === 'copy').map((q) => q.value || '')
      if (vals.some((v) => v.includes(t.account))) acct_hit++
    }
    if (t.loc) {
      loc_total++
      if (p && (p.location || '').includes(t.loc)) loc_hit++
    }
    detail.push({ want: t.type + ' ' + t.dt, got: p ? p.action_type + ' ' + p.datetime + (p.all_day ? ' (종일)' : '') : '없음' })
  }
  return { ...out, type_hit, date_hit, both_hit, acct_total, acct_hit, loc_total, loc_hit, extra: preds.length - used.size, detail, capture_id: r.body.capture_id }
}

window.__eval = { results: [], done: false, startedAt: Date.now() }
window.__runEval = async function (ids) {
  for (const c of CASES) {
    if (ids && !ids.includes(c.id)) continue
    const blob = await new Promise((res) => draw(c).toBlob(res, 'image/png'))
    const t0 = Date.now()
    const r = await analyze(blob)
    const s = score(c, r)
    s.sec = Math.round((Date.now() - t0) / 1000)
    window.__eval.results.push(s)
  }
  window.__eval.done = true
}
window.__CASES = CASES
