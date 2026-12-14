import { useEffect, useState } from 'react'
import './App.css'

const API = import.meta.env.VITE_API_URL || 'http://localhost:5000'

type User = {
  id: number
  name: string
  email: string
  role: string
  branch_name?: string
}

type Product = {
  id: number
  name: string
  barcode?: string
  price: string
  category_name?: string
}

async function api(path: string, options: RequestInit = {}) {
  const token = localStorage.getItem('pos_token')
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.message || data.error || 'Request failed')
  return data
}

function Icon({ name }: { name: string }) {
  const icons: Record<string, string> = {
    grid: '▦', pos: '▣', stock: '◫', products: '◈', reports: '▤', users: '♙', branches: '⌂', logout: '↪', search: '⌕', cart: '🛒', plus: '+', bell: '♢', menu: '☰', chevron: '›', arrow: '↗', box: '□', alert: '!',
  }
  return <span className="icon" aria-hidden="true">{icons[name] || '•'}</span>
}

function Login({ onLogin }: { onLogin: (token: string, user: User) => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const data = await api('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) })
      onLogin(data.token, data.user)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to sign in')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-brand">
        <div className="brand-mark"><span>POS</span></div>
        <p>Point of sale management</p>
      </section>
      <section className="login-panel">
        <form className="login-card" onSubmit={submit}>
          <div className="login-heading"><span className="mini-mark">P</span><span>Welcome back</span></div>
          <h1>Sign in to your account</h1>
          {error && <div className="alert error">{error}</div>}
          <label>Email address<input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@company.com" required /></label>
          <label>Password<div className="password-wrap"><input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Enter your password" required /><button type="button" aria-label="Show password">◉</button></div></label>
          <button className="primary login-button" disabled={loading}>{loading ? 'Signing in…' : 'Sign in'} <span>→</span></button>
        </form>
      </section>
    </main>
  )
}

function Dashboard({ user }: { user: User }) {
  const [summary, setSummary] = useState<any>(null)
  const [batches, setBatches] = useState<any[]>([])
  useEffect(() => {
    Promise.all([api('/api/reports/summary'), api('/api/stock/batches?per_page=5')])
      .then(([report, batchPage]) => { setSummary(report); setBatches(batchPage.items || []) })
      .catch(() => undefined)
  }, [])

  const sales = summary?.sales?.completed?.total || '0.00'
  const stock = summary?.stock_on_hand?.quantity ?? '—'
  const movements = summary?.stock_movement || {}
  const alerts = summary?.expiry_alerts?.count ?? 0

  return <>
    <header className="page-header"><div><p className="eyebrow">Overview</p><h1>Good morning, {user.name.split(' ')[0]}</h1></div><div className="header-actions"><button className="icon-button"><Icon name="bell" /></button><button className="primary"><Icon name="plus" /> New sale</button></div></header>
    <section className="metrics">
      <article className="metric"><div className="metric-label"><span>Revenue today</span><span className="metric-icon green">↗</span></div><strong>KSh {Number(sales).toLocaleString()}</strong><small><b>Today</b></small></article>
      <article className="metric"><div className="metric-label"><span>Stock on hand</span><span className="metric-icon blue">□</span></div><strong>{stock}</strong><small>Units across all branches</small></article>
      <article className="metric"><div className="metric-label"><span>Stock received</span><span className="metric-icon purple">↗</span></div><strong>{movements.receive ?? 0}</strong><small>Units in selected period</small></article>
      <article className="metric"><div className="metric-label"><span>Expiry alerts</span><span className="metric-icon amber">!</span></div><strong>{alerts}</strong><small>{alerts ? 'Requires attention' : 'No active alerts'}</small></article>
    </section>
    <section className="dashboard-grid">
      <article className="panel revenue-panel"><div className="panel-header"><div><p className="eyebrow">Sales</p><h2>Revenue overview</h2></div><button className="select-button">This week⌄</button></div><div className="chart"><div className="chart-y"><span>120k</span><span>90k</span><span>60k</span><span>30k</span><span>0</span></div><div className="chart-area"><div className="grid-lines"><i/><i/><i/><i/><i/></div><svg viewBox="0 0 600 220" preserveAspectRatio="none"><defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ff8a00" stopOpacity=".18"/><stop offset="1" stopColor="#ff8a00" stopOpacity="0"/></linearGradient></defs><path d="M0 182 C55 170 70 160 105 168 S170 120 220 132 S290 70 330 86 S390 130 430 112 S510 45 600 62 L600 220 L0 220 Z" fill="url(#fill)"/><path d="M0 182 C55 170 70 160 105 168 S170 120 220 132 S290 70 330 86 S390 130 430 112 S510 45 600 62" fill="none" stroke="#ff7a00" strokeWidth="4"/></svg><div className="chart-x"><span>Mon</span><span>Tue</span><span>Wed</span><span>Thu</span><span>Fri</span><span>Sat</span><span>Sun</span></div></div></div></article>
      <article className="panel stock-panel"><div className="panel-header"><div><p className="eyebrow">Inventory</p><h2>Low stock</h2></div><button className="text-button">View all <span>›</span></button></div><div className="stock-list">{batches.length ? batches.map((b, i) => <div className="stock-row" key={b.id}><span className={`product-thumb thumb-${i % 4}`}>{b.product_name?.[0]}</span><div><b>{b.product_name}</b><small>{b.quantity} units remaining</small></div><span className={`tier ${b.tier || 'none'}`}>{b.tier === 'red' ? 'Low' : b.tier || 'Stock'}</span></div>) : <div className="empty-inline">No stock batches found</div>}</div></article>
    </section>
  </>
}

function POS() {
  const [products, setProducts] = useState<Product[]>([])
  const [search, setSearch] = useState('')
  const [cart, setCart] = useState<Record<number, number>>({})
  const [payment, setPayment] = useState<'cash' | 'mpesa'>('cash')

  useEffect(() => { api('/api/products?per_page=100').then(d => setProducts(d.items || [])).catch(() => undefined) }, [])
  const filtered = products.filter(p => `${p.name} ${p.barcode || ''}`.toLowerCase().includes(search.toLowerCase()))
  const cartItems = products.filter(p => cart[p.id]).map(p => ({ ...p, quantity: cart[p.id], line: Number(p.price) * cart[p.id] }))
  const total = cartItems.reduce((sum, p) => sum + p.line, 0)

  async function checkout() {
    if (!cartItems.length) return
    try {
      await api('/api/sales', { method: 'POST', body: JSON.stringify({ client_sale_id: crypto.randomUUID(), items: cartItems.map(p => ({ product_id: p.id, quantity: p.quantity })), payments: [{ method: payment, amount: total.toFixed(2) }] }) })
      setCart({})
    } catch (err) { alert(err instanceof Error ? err.message : 'Checkout failed') }
  }

  return <div className="pos-layout"><section className="pos-catalog"><header className="page-header compact"><div><p className="eyebrow">Checkout</p><h1>Point of sale</h1></div></header><div className="search-box"><Icon name="search" /><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search products or scan barcode" /></div><div className="product-grid">{filtered.map(p => <button className="product-card" key={p.id} onClick={() => setCart(c => ({ ...c, [p.id]: (c[p.id] || 0) + 1 }))}><span className="product-art">{p.name[0]}</span><div><b>{p.name}</b><small>{p.category_name || 'Uncategorised'}</small></div><strong>KSh {Number(p.price).toLocaleString()}</strong></button>)}</div></section><aside className="cart-panel"><div className="cart-heading"><div><p className="eyebrow">Current order</p><h2>Cart <span>{cartItems.reduce((n, p) => n + p.quantity, 0)}</span></h2></div><button onClick={() => setCart({})}>Clear</button></div><div className="cart-items">{cartItems.length ? cartItems.map(p => <div className="cart-item" key={p.id}><span className="cart-thumb">{p.name[0]}</span><div className="cart-info"><b>{p.name}</b><small>KSh {Number(p.price).toLocaleString()}</small></div><div className="quantity"><button onClick={() => setCart(c => ({ ...c, [p.id]: Math.max(0, c[p.id] - 1) }))}>−</button><span>{p.quantity}</span><button onClick={() => setCart(c => ({ ...c, [p.id]: c[p.id] + 1 }))}>+</button></div></div>) : <div className="empty-cart"><span>🛒</span><b>Your cart is empty</b><p>Scan or select products to add them</p></div>}</div><div className="cart-footer"><div className="payment-options"><button className={payment === 'cash' ? 'active' : ''} onClick={() => setPayment('cash')}>Cash</button><button className={payment === 'mpesa' ? 'active' : ''} onClick={() => setPayment('mpesa')}>M-Pesa</button></div><div className="total-row"><span>Total</span><strong>KSh {total.toLocaleString()}</strong></div><button className="checkout-button" onClick={checkout} disabled={!cartItems.length}>Complete sale <span>→</span></button></div></aside></div>
}

function Stock() {
  const [batches, setBatches] = useState<any[]>([])
  const [levels, setLevels] = useState<any[]>([])
  const [tab, setTab] = useState<'batches' | 'levels'>('batches')
  useEffect(() => { Promise.all([api('/api/stock/batches?per_page=50'), api('/api/stock?per_page=50')]).then(([b, l]) => { setBatches(b.items || []); setLevels(l.items || l.rows || []) }).catch(() => undefined) }, [])
  return <><header className="page-header"><div><p className="eyebrow">Inventory</p><h1>Stock management</h1></div><button className="primary"><Icon name="plus" /> Receive stock</button></header><div className="tabs"><button className={tab === 'batches' ? 'active' : ''} onClick={() => setTab('batches')}>Batches</button><button className={tab === 'levels' ? 'active' : ''} onClick={() => setTab('levels')}>Stock levels</button></div><section className="panel table-panel"><table><thead><tr>{tab === 'batches' ? <><th>Product</th><th>Batch</th><th>Expiry</th><th>Quantity</th><th>Status</th></> : <><th>Product</th><th>Barcode</th><th>Branch</th><th>Quantity</th></>}</tr></thead><tbody>{tab === 'batches' ? batches.map(b => <tr key={b.id}><td><b>{b.product_name}</b></td><td>#{b.id}</td><td>{b.expiry_date || 'No expiry'}</td><td>{b.quantity}</td><td><span className={`status ${b.tier || 'none'}`}>{b.tier || 'Available'}</span></td></tr>) : levels.map((l, i) => <tr key={i}><td><b>{l.product_name}</b></td><td>{l.barcode || '—'}</td><td>{l.branch_id || 'All branches'}</td><td>{l.quantity}</td></tr>)}</tbody></table></section></>
}

function GenericPage({ title, subtitle }: { title: string; subtitle: string }) { return <><header className="page-header"><div><p className="eyebrow">Management</p><h1>{title}</h1></div></header><section className="panel placeholder"><span>◈</span><h2>{title}</h2><p>{subtitle}</p></section></> }

function App() {
  const [token, setToken] = useState(localStorage.getItem('pos_token'))
  const [user, setUser] = useState<User | null>(() => { try { return JSON.parse(localStorage.getItem('pos_user') || 'null') } catch { return null } })
  const [page, setPage] = useState('Dashboard')

  useEffect(() => { if (token && !user) api('/api/auth/me').then(setUser).catch(() => logout()) }, [token])

  function logout() { localStorage.removeItem('pos_token'); localStorage.removeItem('pos_user'); setToken(null); setUser(null) }
  function login(newToken: string, newUser: User) { localStorage.setItem('pos_token', newToken); localStorage.setItem('pos_user', JSON.stringify(newUser)); setToken(newToken); setUser(newUser) }

  if (!token || !user) return <Login onLogin={login} />

  const navigation = [{ label: 'Overview', items: ['Dashboard'] }, { label: 'Operations', items: ['Point of sale', 'Stock', 'Products'] }, ...(user.role === 'general_manager' ? [{ label: 'Management', items: ['Reports', 'Branches', 'Users'] }] : [])]

  return <div className="app-shell"><aside className="sidebar"><div className="sidebar-brand"><span className="brand-mark small"><b>POS</b></span><strong>Point of Sale</strong></div><nav>{navigation.map(group => <div className="nav-group" key={group.label}><p>{group.label}</p>{group.items.map(item => { const iconName = item === 'Dashboard' ? 'grid' : item === 'Point of sale' ? 'pos' : item === 'Stock' ? 'stock' : item === 'Products' ? 'products' : item === 'Reports' ? 'reports' : item === 'Branches' ? 'branches' : 'users'; return <button key={item} className={page === item ? 'active' : ''} onClick={() => setPage(item)}><Icon name={iconName} /><span>{item}</span>{page === item && <span className="nav-active-dot" />}</button> })}</div>)}</nav><div className="sidebar-user"><span className="avatar">{user.name[0]}</span><div><b>{user.name}</b><small>{user.role.replaceAll('_', ' ')}</small></div><button onClick={logout}><Icon name="logout" /></button></div></aside><main className="main-content">{page === 'Dashboard' ? <Dashboard user={user} /> : page === 'Point of sale' ? <POS /> : page === 'Stock' ? <Stock /> : page === 'Products' ? <GenericPage title="Products" subtitle="Browse and manage the product catalogue." /> : page === 'Reports' ? <GenericPage title="Reports" subtitle="Revenue, stock movement and branch performance." /> : page === 'Branches' ? <GenericPage title="Branches" subtitle="Manage locations and operational settings." /> : <GenericPage title="Users" subtitle="Invite staff and manage permissions." />}</main></div>
}

export default App
