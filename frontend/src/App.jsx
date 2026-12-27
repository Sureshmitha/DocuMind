import { useEffect, useRef, useState } from 'react'
import { BookOpen, FileText, Upload, Sparkles, Send, ShieldCheck, CheckCircle, Loader, ArrowUpRight, Plus, MessageSquare, Database, AlertCircle } from 'lucide-react'

import Evaluation from './Evaluation'

const STORAGE_KEY = 'documind-chats-v2'

async function api(path, options = {}) {
  const response = await fetch('/api' + path, options)
  const data = await response.json()
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed')
  return data
}

function newChat() {
  return { id: Date.now() + '-' + Math.random(), messages: [] }
}

function loadChats() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY))
    if (Array.isArray(saved) && saved.length) return saved
  } catch {}
  return [newChat()]
}

export default function App() {
  const [files, setFiles] = useState([])
  const [docs, setDocs] = useState([])
  const [selected, setSelected] = useState([])
  const [chats, setChats] = useState(loadChats)
  const [chatId, setChatId] = useState(chats[0].id)
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [online, setOnline] = useState(false)
  const [showEvaluation, setShowEvaluation] = useState(false)
  const [retrievalMode, setRetrievalMode] = useState('hybrid')
  const [followUp, setFollowUp] = useState(false)
  const bottom = useRef(null)

  const messages = chats.find(c => c.id === chatId)?.messages || []
  const latest = [...messages].reverse().find(m => m.sources)

  useEffect(() => {
    api('/documents').then(data => {
      setDocs(data.documents)
      setSelected(data.documents.map(d => d.document_id))
      setOnline(true)
    }).catch(() => setOnline(false))
  }, [])

  useEffect(() => {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(chats)) } catch {}
  }, [chats])

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: 'nearest' })
  }, [messages.length, busy])

  function append(message) {
    setChats(old => old.map(c => c.id === chatId
      ? { ...c, messages: [...c.messages, message] } : c))
  }

  function startChat() {
    setShowEvaluation(false)
    setFollowUp(false)
    const chat = newChat()
    setChats(old => [chat, ...old.filter(c => c.messages.length)])
    setChatId(chat.id)
    setQuestion('')
    setError('')
  }

  function clearHistory() {
    if (!window.confirm('Clear saved chat history in this browser?')) return
    const chat = newChat()
    setChats([chat])
    setChatId(chat.id)
    setQuestion('')
    setError('')
  }

  function chooseFiles(items) {
    if (busy) return
    const list = Array.from(items)
    if (list.some(f => !f.name.toLowerCase().endsWith('.pdf') || f.size > 10485760)) {
      setError('Choose PDF files under 10 MB each.')
      return
    }
    setFiles(list)
    setError('')
  }

  async function indexDocuments() {
    if (!files.length || busy) return
    setBusy('indexing')
    setError('')
    const errors = []
    for (const file of files) {
      try {
        const form = new FormData()
        form.append('file', file)
        const data = await api('/documents', { method: 'POST', body: form })
        setDocs(old => [...old, data])
        setSelected(old => [...old, data.document_id])
        setOnline(true)
      } catch (err) {
        errors.push(file.name + ': ' + err.message)
      }
    }
    setFiles([])
    setError(errors.join(' | '))
    setBusy('')
  }

  function toggleDocument(id) {
    setSelected(old => old.includes(id)
      ? old.filter(x => x !== id) : [...old, id])
  }

  async function removeDocument(id) {
    setBusy('removing')
    setError('')
    try {
      await api('/documents/' + id, { method: 'DELETE' })
      setDocs(old => old.filter(d => d.document_id !== id))
      setSelected(old => old.filter(x => x !== id))
    } catch (err) { setError(err.message) }
    finally { setBusy('') }
  }

  async function ask(text = question) {
    const value = text.trim()
    if (!value || !selected.length || busy) return
    setQuestion('')
    setError('')
    setBusy('answering')
    const scope = [...selected].sort().join(',')
    const previous = [...messages].reverse().find(m =>
      m.role === 'user' && (m.documentIds || []).slice().sort().join(',') === scope
    )
    append({ role: 'user', text: value, documentIds: [...selected] })
    try {
      const data = await api('/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ document_ids: selected, question: value, retrieval_mode: retrievalMode, previous_question: followUp ? previous?.text : undefined })
      })
      append({ role: 'assistant', text: data.answer, sources: data.sources, elapsed: data.elapsed_ms, mode: data.retrieval_mode, resolvedQuestion: data.resolved_question, rewriteStatus: data.rewrite_status })
    } catch (err) {
      setError(err.message)
      append({ role: 'assistant', text: 'Unable to answer this question. Please try again.' })
    } finally { setBusy('') }
  }

  function exportChat() {
    const lines = messages.map(m => {
      const sources = (m.sources || []).map(s =>
        s.source + ', page ' + s.page + ' (score ' + s.score.toFixed(3) + ')'
      ).join('\n')
      return (m.role === 'user' ? 'You' : 'DocuMind') + ': ' + m.text +
        (m.rewriteStatus === 'rewritten' ? '\nRewritten search query: ' + m.resolvedQuestion : '') +
        (sources ? '\nRetrieved evidence:\n' + sources : '')
    }).join('\n\n')
    const url = URL.createObjectURL(new Blob([lines], { type: 'text/plain' }))
    const link = document.createElement('a')
    link.href = url
    link.download = 'DocuMind_Conversation.txt'
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  const suggestions = [
    ['Summarize', 'Summarize the main points supported by the retrieved evidence.'],
    ['Key details', 'What are the most important details?'],
    ['Compare', 'Compare the information in the selected documents.']
  ]

  return (
    <div className="workspace">
      <aside className="sidebar">
        <div className="brand"><div className="logo"><BookOpen size={25}/></div><div><strong>DocuMind</strong><small>DOCUMENT INTELLIGENCE</small></div></div>
        <button className="new-chat" disabled={!!busy} onClick={startChat}><Plus size={17}/> New conversation</button>
        <button className="new-chat" disabled={!!busy} onClick={() => setShowEvaluation(value => !value)}>{showEvaluation ? 'Back to document chat' : 'RAG Evaluation Dashboard'}</button>
        <div className="side-label">DOCUMENT LIBRARY</div>
        <label className="dropzone" onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); chooseFiles(e.dataTransfer.files) }}>
          <Upload size={23}/><strong>Upload PDFs</strong><span>Drag and drop or browse</span><small>Up to 10 MB per PDF</small>
          <input type="file" accept=".pdf" multiple disabled={!!busy} onChange={e => { chooseFiles(e.target.files); e.target.value = '' }}/>
        </label>
        {files.map((f, i) => <div className="file-selected" key={i}><FileText size={16}/><span>{f.name}</span></div>)}
        <button className="index-button" disabled={!files.length || !!busy} onClick={indexDocuments}><Database size={17}/>{busy === 'indexing' ? 'Indexing…' : 'Index documents'}</button>
        <div className="library-count">{selected.length} of {docs.length} selected</div>
        {docs.map(d => (
          <div className="document-card" key={d.document_id}>
            <label className="doc-select">
              <input type="checkbox" disabled={!!busy} checked={selected.includes(d.document_id)} onChange={() => toggleDocument(d.document_id)}/>
              <strong>{d.filename}</strong>
            </label>
            <small className="doc-meta">{d.pages} pages · {d.chunks} chunks</small>
            <div className="doc-actions">
              <a href={'/api/documents/' + d.document_id + '/pdf'} target="_blank" rel="noreferrer">View PDF ↗</a>
              <button disabled={!!busy} onClick={() => removeDocument(d.document_id)}>Remove</button>
            </div>
          </div>
        ))}
        <div className="side-label">CHAT HISTORY</div>
        <div className="history-list">
          {chats.map(c => <button key={c.id} disabled={!!busy} className={'history-button ' + (chatId === c.id ? 'active' : '')} onClick={() => { setChatId(c.id); setShowEvaluation(false); setError(''); setQuestion('') }}><MessageSquare size={15}/><span>{c.messages.find(m => m.role === 'user')?.text || 'New conversation'}</span></button>)}
        </div>
        <button className="clear-history" disabled={!!busy} onClick={clearHistory}>Clear history</button>
        <div className="sidebar-footer"><ShieldCheck size={17}/><span>Use public or synthetic PDFs. Retrieved text goes to Gemini. History is saved in this browser.</span></div>
      </aside>
      <section className="main">
        <header className="topbar"><div><span className="eyebrow">WORKSPACE / DOCUMENT CHAT</span><h2>Intelligence, grounded in your documents.</h2></div><span className={'status ' + (online ? 'online' : '')}><i/>{online ? 'API connected' : 'API offline'}</span></header>
        {showEvaluation ? <Evaluation onBack={() => setShowEvaluation(false)}/> : <div className="content-grid">
          <div className="chat-panel">
            <div className="chat-heading"><div><h3>Conversation</h3><p>Searching {selected.length} selected document(s)</p></div><div className="header-actions"><select className="retrieval-select" aria-label="Retrieval mode" disabled={!!busy} value={retrievalMode} onChange={e => setRetrievalMode(e.target.value)}><option value="hybrid">Hybrid: FAISS + BM25</option><option value="semantic">Semantic: FAISS</option></select><label className="followup-toggle" title="Uses an additional Gemini request to rewrite a follow-up"><input type="checkbox" checked={followUp} disabled={!!busy} onChange={e => setFollowUp(e.target.checked)}/> Follow-up</label><button className="export-btn" disabled={!messages.length || !!busy} onClick={exportChat}>Export chat</button><span className="model"><Sparkles size={14}/> Gemini + RAG</span></div></div>
            <div className="chat-scroll">
              {!messages.length && <div className="welcome"><div className="hero-icon"><Sparkles size={32}/></div><span className="eyebrow">YOUR AI RESEARCH COMPANION</span><h1>Give your documents a voice.</h1><p>Upload PDFs, select documents and explore grounded answers across your library.</p><div className="suggestions">{suggestions.map(([label, text]) => <button key={label} disabled={!selected.length || !!busy} onClick={() => ask(text)}><span>{label}</span><ArrowUpRight size={17}/><small>{text}</small></button>)}</div></div>}
              {messages.map((m, i) => <div key={i} className={'message ' + m.role}><div className="avatar">{m.role === 'assistant' ? <Sparkles size={19}/> : 'YOU'}</div><div className="bubble"><strong>{m.role === 'assistant' ? 'DocuMind' : 'You'}</strong><p>{m.text}</p>{m.rewriteStatus === 'rewritten' && <small className="query-note">Search query: {m.resolvedQuestion}</small>}{m.rewriteStatus === 'failed' && <small className="query-note">Query rewriting unavailable; searched the original question.</small>}{m.sources && <span className="citation-tag"><FileText size={13}/> {m.sources.length} retrieved passages · {(m.elapsed / 1000).toFixed(2)}s · {m.mode === 'hybrid' ? 'Hybrid RRF' : 'Semantic'}</span>}</div></div>)}
              {busy === 'answering' && <div className="loading"><Loader className="spin" size={18}/> Retrieving evidence…</div>}
              <div ref={bottom}/>
            </div>
            {error && <div className="error"><AlertCircle size={17}/> {error}</div>}
            <form className="composer" onSubmit={e => { e.preventDefault(); ask() }}><input value={question} maxLength={1000} onChange={e => setQuestion(e.target.value)} disabled={!selected.length || !!busy} placeholder={selected.length ? 'Ask your selected documents…' : 'Upload and select PDFs to begin…'}/><button aria-label="Send question" disabled={!selected.length || !question.trim() || !!busy}><Send size={20}/></button></form>
            <div className="chat-footer">Verify answers against the source citations.</div>
          </div>
          <aside className="evidence"><div className="evidence-header"><FileText size={19}/><h3>Source evidence</h3></div><p>Retrieved context for the latest answer.</p>{latest ? latest.sources.map((source, i) => <details key={i} open={i === 0} className="source-card"><summary>Page {source.page}<b>{source.score_type === 'hybrid_rrf' ? 'RRF ' : ''}{source.score.toFixed(3)}</b></summary><small>{source.source}</small><p>{source.text}</p>{docs.some(d => d.document_id === source.document_id) && <a className="preview-link" href={'/api/documents/' + source.document_id + '/pdf#page=' + source.page} target="_blank" rel="noreferrer">Open cited page ↗</a>}</details>) : <div className="evidence-empty"><BookOpen size={27}/><strong>No sources yet</strong><span>Relevant passages appear after your first question.</span></div>}<div className="evidence-note"><ShieldCheck size={17}/><span>Ranking scores indicate retrieval relevance, not answer certainty. Hybrid RRF and semantic scores use different scales.</span></div></aside>
        </div>}
      </section>
    </div>
  )
}