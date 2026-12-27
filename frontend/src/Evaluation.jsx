import { useEffect, useState } from 'react'
import './assets/Evaluation.css'

export default function Evaluation({ onBack }) {
  const [report, setReport] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/evaluation')
      .then(async response => {
        const data = await response.json()
        if (!response.ok) throw new Error(data.detail || 'Unable to load report')
        return data
      })
      .then(setReport)
      .catch(e => setError(e.message))
  }, [])

  const percent = value => (value * 100).toFixed(0) + '%'

  return (
    <div className="eval-panel">
      <header className="eval-heading">
        <div>
          <span className="eyebrow">MODEL PERFORMANCE</span>
          <h1>RAG Evaluation</h1>
          <p>Retrieval benchmark on two synthetic PDFs.</p>
        </div>
        <button onClick={onBack}>Back to chat</button>
      </header>
      {error && <p className="eval-error">{error}</p>}
      {!report && !error && <p>Loading evaluation results…</p>}
      {report && <>
        <div className="eval-grid">
          <article><span>Tests passed</span><strong>{report.passed}/{report.questions}</strong><small>All required passages in top 3</small></article>
          <article><span>Hit@1</span><strong>{percent(report.hit_at_1)}</strong><small>Relevant first result</small></article>
          <article><span>Recall@3</span><strong>{percent(report.recall_at_3)}</strong><small>Relevant passages retrieved</small></article>
          <article><span>MRR@3</span><strong>{report.mrr_at_3.toFixed(2)}</strong><small>Mean reciprocal rank</small></article>
          <article><span>Retrieval latency</span><strong>{report.avg_retrieval_ms.toFixed(2)} ms</strong><small>Average search time</small></article>
        </div>
        <div className="eval-table-wrap">
          <h2>Question-level results</h2>
          <table className="eval-table">
            <thead><tr><th>Question</th><th>Expected evidence</th><th>Recall@3</th><th>Latency</th><th>Result</th></tr></thead>
            <tbody>{report.cases.map((item, i) => <tr key={i}>
              <td>{item.question}</td>
              <td>{item.expected.join('; ')}</td>
              <td>{percent(item.recall_at_3)}</td>
              <td>{item.time_ms} ms</td>
              <td><span className={item.passed ? 'eval-pass' : 'eval-fail'}>{item.passed ? 'Pass' : 'Fail'}</span></td>
            </tr>)}</tbody>
          </table>
        </div>
        <p className="eval-note">Small synthetic retrieval benchmark only. These metrics do not measure production accuracy or LLM answer correctness. Evaluated {new Date(report.evaluated_at).toLocaleString()}.</p>
      </>}
    </div>
  )
}