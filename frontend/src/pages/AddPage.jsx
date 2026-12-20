import { useState } from 'react'
import { Link } from 'react-router-dom'
import { MAX_FILES } from '../hooks/useBatchAnalyze'
import { SLOW_SECONDS, useElapsedSeconds } from '../hooks/useElapsedSeconds'
import { useUploads } from '../hooks/uploadsContext'
import { paths } from '../routes'
import './AddPage.css'

// + 탭 (US-01 캡처 여러 장 올리기, US-02 텍스트 붙여넣기). 모양은 docs/design/screens/03-add.png
// - 사진을 고르면 최대 3장씩 동시에 분석. 장마다 대기 / 분석 중(지난 초) / 완료 / 실패
// - 목록 위에 "N장 중 M장 완료 · K장 실패". 실패한 사진은 완료에 넣지 않는다
// - 분석이 SLOW_SECONDS 넘게 걸리면 "다른 화면에 다녀와도 계속된다"고 안내한다
// - 사진 목록과 붙여넣은 글 분석은 UploadsProvider 에 있어서 다른 탭에 갔다 와도 이어진다
// - 완료를 누르면 원본 상세, 실패를 누르면 직접 입력(실패한 사진을 같이 보여 줌), 실패에는 [다시 시도]
// - 직접 등록: 버튼 하나로 직접 입력 화면. 그 안에서 종류를 "약속"으로 고르면 약속 칸이 나온다
export default function AddPage() {
  const { items, addFiles } = useUploads()
  const [overNotice, setOverNotice] = useState('')
  // 실패한 사진은 완료로 세지 않고 따로 알려 준다
  const doneCount = items.filter((it) => it.status === 'done').length
  const failedCount = items.filter((it) => it.status === 'failed').length

  return (
    <div className="add">
      <h1 className="page-title">추가하기</h1>

      <section className="add-section">
        <h2 className="section-title">캡처 올리기</h2>
        <label className="btn btn-ghost add-picker">
          <span>사진 선택하기</span>
          <span className="muted">한 번에 최대 {MAX_FILES}장</span>
          <input
            type="file"
            accept="image/*"
            multiple
            hidden
            onChange={(e) => {
              const skipped = addFiles(e.target.files)
              setOverNotice(
                skipped > 0
                  ? `${MAX_FILES}장까지만 올렸어요. 나머지 ${skipped}장은 다시 골라 주세요`
                  : '',
              )
              e.target.value = '' // 같은 사진을 다시 골라도 동작하게
            }}
          />
        </label>
        {overNotice && <div className="add-notice">{overNotice}</div>}
        {items.length > 0 && (
          <div className="muted">
            {items.length}장 중 {doneCount}장 완료
            {failedCount > 0 && ` · ${failedCount}장 실패`}
          </div>
        )}
        {items.map((it) => (
          <UploadItem key={it.id} item={it} />
        ))}
      </section>

      <TextPaste />

      <section className="add-section">
        <h2 className="section-title">직접 등록</h2>
        <Link to={paths.manualEntry} className="add-item add-item-big">
          <div className="add-item-text">
            <div className="add-item-title">직접 등록하기 ›</div>
            <div className="muted">캡처 없이 할 일이나 약속을 바로 적어요</div>
          </div>
        </Link>
      </section>
    </div>
  )
}

const STATUS = {
  waiting: { label: '대기', cls: 'is-waiting' },
  analyzing: { label: '분석 중', cls: 'is-analyzing' },
  done: { label: '완료', cls: 'is-done' },
  failed: { label: '실패', cls: 'is-failed' },
}

// 올린 캡처 한 장
function UploadItem({ item }) {
  const { retry } = useUploads()
  const status = STATUS[item.status]
  const analyzing = item.status === 'analyzing'
  const elapsed = useElapsedSeconds(analyzing ? item.startedAt : null)
  const body = (
    <>
      <img className="add-thumb" src={item.preview} alt="" />
      <div className="add-item-text">
        <div className="add-item-title">{item.title || item.name}</div>
        {analyzing && elapsed >= SLOW_SECONDS && (
          <div className="muted">오래 걸리고 있어요 · 다른 화면에 가도 계속돼요</div>
        )}
        {item.status === 'done' && (
          <div className="muted">
            할 일 {item.actionCount}개{item.captureId && ' · 결과 보기 ›'}
          </div>
        )}
        {item.status === 'failed' && (
          <div className="muted add-failed">분석에 실패했어요 · 직접 입력 ›</div>
        )}
      </div>
      <span className={`add-status ${status.cls}`}>
        {analyzing && <span className="spinner" aria-hidden="true" />}
        {status.label}
        {analyzing && ` ${elapsed}초`}
      </span>
    </>
  )

  if (item.status === 'done' && item.captureId) {
    return (
      <Link to={paths.capture(item.captureId)} className="add-item">
        {body}
      </Link>
    )
  }
  if (item.status === 'failed') {
    return (
      <div className="add-item add-item-failed">
        <Link
          to={paths.manualEntry}
          state={{ imageUrl: item.preview, uploadId: item.id }}
          className="add-item-link"
        >
          {body}
        </Link>
        <button type="button" className="btn btn-ghost add-retry" onClick={() => retry(item.id)}>
          다시 시도
        </button>
      </div>
    )
  }
  return <div className="add-item">{body}</div>
}

// 텍스트 붙여넣기 (US-02)
// 글·진행·결과는 UploadsProvider(useTextAnalyze)에 있어서 다른 탭에 갔다 와도 그대로 보인다
function TextPaste() {
  const { text, setText, status, startedAt, result, error, analyze } = useUploads().text
  const loading = status === 'analyzing'
  const elapsed = useElapsedSeconds(startedAt)

  const resultBody = result && (
    <>
      <div className="add-thumb add-thumb-text">텍스트</div>
      <div className="add-item-text">
        <div className="add-item-title">{result.source?.title || '제목 없음'}</div>
        <div className="muted">
          할 일 {result.actions?.length ?? 0}개{result.capture_id && ' · 결과 보기 ›'}
        </div>
      </div>
      <span className="add-status is-done">완료</span>
    </>
  )

  return (
    <section className="add-section">
      <h2 className="section-title">텍스트 붙여넣기</h2>
      <label htmlFor="add-paste" className="muted">
        카톡 공지를 복사해 붙여넣으면 캡처처럼 정리해 드려요
      </label>
      <textarea
        id="add-paste"
        className="input add-paste"
        rows={4}
        value={text}
        onChange={(e) => setText(e.target.value)}
        readOnly={loading} // 분석 중에 고치면 끝날 때 고친 글까지 지워지므로 막아 둔다
      />
      <button
        type="button"
        className={`btn btn-primary${loading ? ' is-loading' : ''}`}
        disabled={!text.trim() || loading}
        onClick={analyze}
      >
        {loading ? (
          <>
            <span className="spinner" aria-hidden="true" />
            분석 중… {elapsed}초
          </>
        ) : (
          '분석하기'
        )}
      </button>
      {loading && elapsed >= SLOW_SECONDS && (
        <div className="add-notice">
          평소보다 오래 걸리고 있어요. 다른 화면에 다녀와도 분석은 계속되고, 끝나면 자동으로
          저장돼요.
        </div>
      )}
      {status === 'failed' && error && <div className="error add-small">{error}</div>}
      {result && (
        <>
          <div className="add-result-title">정리한 공지</div>
          {result.capture_id ? (
            <Link to={paths.capture(result.capture_id)} className="add-item">
              {resultBody}
            </Link>
          ) : (
            <div className="add-item">{resultBody}</div>
          )}
        </>
      )}
    </section>
  )
}
