import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import axios from 'axios';
import { Wallet, Plus, Trash2, CreditCard, Sparkles, LogOut, UserPlus } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import './style.css';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL
});
const colors = ['#2563eb', '#16a34a', '#dc2626', '#9333ea', '#ea580c', '#0891b2', '#be123c'];
const money = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });

function App() {
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [user, setUser] = useState(JSON.parse(localStorage.getItem('user') || 'null'));
  const [page, setPage] = useState('login');

  function setSession(data) {
    localStorage.setItem('token', data.access_token);
    localStorage.setItem('user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
  }

  function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setToken(null);
    setUser(null);
  }

  if (!token) return <Auth page={page} setPage={setPage} setSession={setSession} />;
  return <Dashboard token={token} user={user} logout={logout} />;
}

function Auth({ page, setPage, setSession }) {
  const [form, setForm] = useState({ name: '', email: '', username: '', password: '' });
  const [error, setError] = useState('');
  const isRegister = page === 'register';

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      const url = isRegister ? '/auth/register' : '/auth/login';
      const payload = isRegister ? form : { username: form.username, password: form.password };
      const { data } = await api.post(url, payload);
      setSession(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Erro ao autenticar');
    }
  }

  return <main className="auth">
    <section className="auth-card">
      <div className="brand"><Wallet size={34}/><div><h1>FinanceApp SaaS</h1><p>Controle financeiro inteligente</p></div></div>
      <h2>{isRegister ? 'Criar conta' : 'Entrar'}</h2>
      <form onSubmit={submit} className="form">
        {isRegister && <input placeholder="Nome" value={form.name} onChange={e=>setForm({...form,name:e.target.value})}/>} 
        {isRegister && <input placeholder="E-mail" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/>} 
        <input placeholder="Usuário" value={form.username} onChange={e=>setForm({...form,username:e.target.value})}/>
        <input placeholder="Senha" type="password" value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/>
        {error && <p className="error">{error}</p>}
        <button>{isRegister ? 'Cadastrar' : 'Entrar'}</button>
      </form>
      <button className="link" onClick={()=>setPage(isRegister ? 'login' : 'register')}>
        {isRegister ? 'Já tenho conta' : 'Criar nova conta'}
      </button>
    </section>
  </main>
}

function Dashboard({ token, user, logout }) {
  const [transactions, setTransactions] = useState([]);
  const [cards, setCards] = useState([]);
  const [summary, setSummary] = useState({ income: 0, expense: 0, balance: 0, by_category: [] });
  const [form, setForm] = useState({ type:'saida', category:'Alimentação', description:'', amount:'', payment_method:'PIX', card_name:'' });
  const [smartText, setSmartText] = useState('');
  const auth = { headers: { Authorization: `Bearer ${token}` } };

  async function load() {
    const [t, c, s] = await Promise.all([
      api.get('/api/transactions', auth), api.get('/api/cards', auth), api.get('/api/summary', auth)
    ]);
    setTransactions(t.data); setCards(c.data); setSummary(s.data);
  }
  useEffect(()=>{ load().catch(()=>logout()); }, []);

  async function save(e) {
    e.preventDefault();
    await api.post('/api/transactions', { ...form, amount: Number(String(form.amount).replace(',','.')) }, auth);
    setForm({ ...form, description:'', amount:'' });
    load();
  }

  async function parseSmart() {
    const { data } = await api.post('/api/smart-parse', { text: smartText }, auth);
    setForm({ ...data, amount: String(data.amount) });
  }

  async function remove(id) { await api.delete(`/api/transactions/${id}`, auth); load(); }

  const dayData = useMemo(() => {
    const map = {};
    transactions.filter(t=>t.type==='saida').forEach(t=>{ const d=t.transaction_date.slice(0,10); map[d]=(map[d]||0)+Number(t.amount); });
    return Object.entries(map).map(([date, amount])=>({date, amount}));
  }, [transactions]);

  return <main className="app">
    <header className="topbar"><div className="brand small"><Wallet/><div><h1>FinanceApp SaaS</h1><p>Olá, {user?.name || user?.username}</p></div></div><button className="ghost" onClick={logout}><LogOut size={18}/> Sair</button></header>
    <section className="cards">
      <Kpi title="Entradas" value={summary.income}/><Kpi title="Saídas" value={summary.expense}/><Kpi title="Saldo" value={summary.balance}/><Kpi title="Cartões" value={cards.length} raw/>
    </section>
    <section className="grid two">
      <div className="panel"><h2><Sparkles/> Lançamento inteligente</h2><p>Exemplo: mercado 230 no crédito nubank</p><div className="row"><input value={smartText} onChange={e=>setSmartText(e.target.value)} placeholder="Escreva o que comprou..."/><button onClick={parseSmart}>Interpretar</button></div></div>
      <div className="panel"><h2><Plus/> Novo lançamento</h2><form className="form grid-form" onSubmit={save}>
        <select value={form.type} onChange={e=>setForm({...form,type:e.target.value})}><option value="saida">Saída</option><option value="entrada">Entrada</option></select>
        <select value={form.category} onChange={e=>setForm({...form,category:e.target.value})}>{['Alimentação','Educação','Transporte','Cartão','Moradia','Saúde','Lazer','Receita','Outros'].map(x=><option key={x}>{x}</option>)}</select>
        <input placeholder="Descrição" value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/>
        <input placeholder="Valor" value={form.amount} onChange={e=>setForm({...form,amount:e.target.value})}/>
        <select value={form.payment_method} onChange={e=>setForm({...form,payment_method:e.target.value})}>{['PIX','Dinheiro','Débito','Crédito'].map(x=><option key={x}>{x}</option>)}</select>
        <select value={form.card_name || ''} onChange={e=>setForm({...form,card_name:e.target.value})}><option value="">Sem cartão</option>{cards.map(c=><option key={c.id}>{c.name}</option>)}</select>
        <button>Salvar</button>
      </form></div>
    </section>
    <section className="grid two"><ChartCategory data={summary.by_category}/><ChartDays data={dayData}/></section>
    <section className="panel"><h2><CreditCard/> Cartões</h2><div className="card-list">{cards.map(c=><div className="mini-card" key={c.id}><b>{c.name}</b><span>Vence dia {c.due_day}</span></div>)}</div></section>
    <section className="panel"><h2>Lançamentos</h2><table><thead><tr><th>Data</th><th>Tipo</th><th>Descrição</th><th>Categoria</th><th>Pagamento</th><th>Valor</th><th></th></tr></thead><tbody>{transactions.map(t=><tr key={t.id}><td>{t.transaction_date.slice(0,10)}</td><td>{t.type}</td><td>{t.description}</td><td>{t.category}</td><td>{t.payment_method} {t.card_name ? `- ${t.card_name}`:''}</td><td>{money.format(Number(t.amount))}</td><td><button className="icon" onClick={()=>remove(t.id)}><Trash2 size={16}/></button></td></tr>)}</tbody></table></section>
  </main>
}
function Kpi({title,value,raw}) { return <div className="kpi"><span>{title}</span><b>{raw ? value : money.format(Number(value||0))}</b></div> }
function ChartCategory({data}) { return <div className="panel"><h2>Gastos por categoria</h2><div className="chart"><ResponsiveContainer><PieChart><Pie data={data} dataKey="amount" nameKey="category" outerRadius={95} label>{data.map((_,i)=><Cell key={i} fill={colors[i%colors.length]}/>)}</Pie><Tooltip formatter={v=>money.format(Number(v))}/></PieChart></ResponsiveContainer></div></div> }
function ChartDays({data}) { return <div className="panel"><h2>Gastos por dia</h2><div className="chart"><ResponsiveContainer><BarChart data={data}><XAxis dataKey="date"/><YAxis/><Tooltip formatter={v=>money.format(Number(v))}/><Bar dataKey="amount" fill="#2563eb" radius={[8,8,0,0]}/></BarChart></ResponsiveContainer></div></div> }
createRoot(document.getElementById('root')).render(<App/>);
