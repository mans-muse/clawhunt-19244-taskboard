import {useEffect,useState,useCallback} from 'react'
const STATUSES=[['','全部'],['todo','待办'],['in_progress','进行中'],['done','已完成']]
export default function App(){
  const [items,setItems]=useState([]); const [total,setTotal]=useState(0)
  const [status,setStatus]=useState(''); const [q,setQ]=useState('')
  const [page,setPage]=useState(1); const pageSize=5
  const [error,setError]=useState(''); const [loading,setLoading]=useState(false)
  const [form,setForm]=useState({title:'',status:'todo',priority:'medium',assignee:'',due:''})
  const [formError,setFormError]=useState('')
  const load=useCallback(async()=>{
    setLoading(true); setError('')
    try{
      const p=new URLSearchParams({page,page_size:pageSize})
      if(status)p.set('status',status); if(q)p.set('q',q)
      const r=await fetch(`/api/tasks?${p}`)
      if(!r.ok) throw new Error(`加载失败 HTTP ${r.status}`)
      const d=await r.json(); setItems(d.items); setTotal(d.total)
    }catch(e){ setError(e.message) } finally{ setLoading(false) }
  },[status,q,page])
  useEffect(()=>{load()},[load])
  async function create(e){
    e.preventDefault()
    if(!form.title.trim()){ setFormError('标题必填'); return }
    if(form.title.length>120){ setFormError('标题不超过120字'); return }
    setFormError('')
    const r=await fetch('/api/tasks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(form)})
    if(!r.ok){ setFormError(`创建失败 HTTP ${r.status}`); return }
    setForm({title:'',status:'todo',priority:'medium',assignee:'',due:''}); load()
  }
  async function toggle(t){
    const next=t.status==='done'?'todo':'done'
    await fetch(`/api/tasks/${t.id}`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:next})}); load()
  }
  async function remove(t){
    if(!confirm(`删除「${t.title}」？`))return
    await fetch(`/api/tasks/${t.id}`,{method:'DELETE'}); load()
  }
  const pages=Math.max(1,Math.ceil(total/pageSize))
  return (<main className="board">
    <h1>任务看板</h1>
    <div className="toolbar">
      <select value={status} onChange={e=>{setStatus(e.target.value);setPage(1)}}>
        {STATUSES.map(([v,l])=><option key={v} value={v}>{l}</option>)}
      </select>
      <input placeholder="搜索标题" value={q} onChange={e=>{setQ(e.target.value);setPage(1)}}/>
    </div>
    {error&&<p className="error" role="alert">{error} <button onClick={load}>重试</button></p>}
    {loading?<p>加载中…</p>:items.length===0?<p className="empty">暂无任务，调整筛选或新建一条。</p>:
    <ul className="tasks">{items.map(t=>(
      <li key={t.id}><span className={`badge ${t.status}`}>{t.status}</span>
      <span className="title">{t.title}</span>
      <span className="meta">{t.priority} · {t.assignee||'未指派'} · {t.due||'无截止'}</span>
      <button onClick={()=>toggle(t)}>{t.status==='done'?'重开':'完成'}</button>
      <button onClick={()=>remove(t)}>删除</button></li>))}</ul>}
    <div className="pager"><button disabled={page<=1} onClick={()=>setPage(page-1)}>上一页</button>
      <span>{page} / {pages}（共{total}条）</span>
      <button disabled={page>=pages} onClick={()=>setPage(page+1)}>下一页</button></div>
    <form onSubmit={create} className="create">
      <h2>新建任务</h2>
      <input placeholder="标题（必填，≤120字）" value={form.title}
        onChange={e=>setForm({...form,title:e.target.value})}/>
      <select value={form.priority} onChange={e=>setForm({...form,priority:e.target.value})}>
        <option value="low">低</option><option value="medium">中</option><option value="high">高</option>
      </select>
      <input placeholder="负责人" value={form.assignee} onChange={e=>setForm({...form,assignee:e.target.value})}/>
      <input type="date" value={form.due} onChange={e=>setForm({...form,due:e.target.value})}/>
      {formError&&<p className="error" role="alert">{formError}</p>}
      <button type="submit">创建</button>
    </form></main>)
}
