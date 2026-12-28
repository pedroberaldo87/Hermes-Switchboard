// A tela de verdade num DOM, com peças simples no lugar das do Desktop e rotas falsas.
import assert from 'node:assert/strict'
import { readFileSync, writeFileSync } from 'node:fs'
import { test } from 'node:test'
import { JSDOM } from 'jsdom'

const dom = new JSDOM('<div id="r"></div>', { url: 'http://localhost' })
Object.assign(globalThis, { window: dom.window, document: dom.window.document, HTMLElement: dom.window.HTMLElement, IS_REACT_ACT_ENVIRONMENT: true })

writeFileSync('sdk.mjs', `
import { createElement as h, useSyncExternalStore } from 'react'
export { useQuery, useQueryClient } from '@tanstack/react-query'
export const abertos = []
const passa = t => ({ children, variant, size, className, ...p }) => h(t, p, children)
export const Skeleton = () => h('i', null, 'carregando'), Input = p => h('input', p)
export const SegmentedControl = ({ options, value, onChange }) => h('div', null, options.map(o =>
  h('button', { key: o.id, 'aria-pressed': o.id === value, onClick: () => onChange(o.id) }, o.label)))
export const atom = v => { const f = new Set(); return { get: () => v, set: x => { v = x; f.forEach(g => g()) }, subscribe: g => { f.add(g); return () => f.delete(g) } } }
export const painel = {}
const so = ({ children }) => children
export const Popover = p => { Object.assign(painel, { aberto: p.open, muda: p.onOpenChange }); return p.children }
export const PopoverTrigger = so, Tooltip = so, TooltipProvider = so, TooltipTrigger = ({ children }) => h('nav', null, children)
export const TooltipContent = ({ children }) => h('aside', null, children)
export const PopoverContent = ({ children, ...p }) => { painel.regras = p; return h('main', null, children) }
export const useValue = a => useSyncExternalStore(a.subscribe, a.get)
export const STATUSBAR_AREAS = { right: 'statusbar.right' }
export const openExternalLink = u => abertos.push(u)
export const avisos = [], idas = []
export const rede = { lista: [], rotas: [], aqui: atom(null), pede: null }
export const host = { notify: x => { avisos.push(x) }, navigate: x => { idas.push(x) },
  state: { connectionId: rede.aqui }, connections: async () => rede.lista, profileRoutes: async () => rede.rotas, requestProfile: (...a) => rede.pede(...a) }
export const Switch = ({ checked, onCheckedChange, ...p }) => h('input', { type: 'checkbox', role: 'switch', checked, onChange: e => onCheckedChange(e.target.checked), ...p })
`)
writeFileSync('tela.mjs', readFileSync('../plugin/desktop/plugin.js', 'utf8').replace("'@hermes/plugin-sdk'", "'./sdk.mjs'"))

const { act, createElement: h } = await import('react')
const { createRoot } = await import('react-dom/client')
const { QueryClient, QueryClientProvider } = await import('@tanstack/react-query')
const sdk = await import('./sdk.mjs')
const tela = await import('./tela.mjs')
const textos = tela.WORDS

const CLAUDE = 'claude-subscription-directsdk-experimental'
const PT = { language: 'pt' }
const daqui = h => Date.now() / 1000 + h * 3600
const conta = (id, name, extra = {}) => ({ id, name, email: '', signed_in: true, in_use: false, profiles: 0, rests_until: null, only: null, ...extra })
const bloco = (id, name, accounts, extra = {}) => ({ id, name, join: '', accounts, total: 28, auto: false, error: null, live: false, ...extra })
const base = () => ({
  ok: true, notice: null, sign_in: { phase: 'none' },
  providers: [
    bloco(CLAUDE, 'Claude', [conta('p', 'pessoal@falso.test', { email: 'pessoal@falso.test', in_use: true, profiles: 28 }), conta('t', 'Trabalho')], { join: 'page', live: true }),
    bloco('openai-codex', 'OpenAI', [conta('o', 'Codex', { in_use: true, profiles: 28 })], { join: 'code' }),
    bloco('xai-oauth', 'Grok', [conta('x', '', { in_use: true, profiles: 28 })], { join: 'code' })
  ]
})
const LEITURAS = {
  p: [{ label: 'Current week', used: 60, resets: daqui(84) }, { label: 'Fable week', used: 12, resets: daqui(84) }],
  t: [{ label: 'Current week', used: 10, resets: daqui(100) }, { label: 'Fable week', used: 3, resets: daqui(100) }],
  o: [{ label: 'Weekly', used: 34, resets: daqui(120) }], x: []
}
const espera = () => act(() => new Promise(r => setTimeout(r, 40)))
const botoes = t => [...document.querySelectorAll('main button')].filter(b => [b.textContent, b.closest('.tdc-mac')?.querySelector('b').textContent, b.getAttribute('aria-label')].includes(t))
const vivos = t => botoes(t).filter(b => !b.closest('[aria-hidden=true]'))
const cartao = t => [...document.querySelectorAll('main article')].find(a => a.getAttribute('aria-label') === t)
const rodape = () => document.querySelector('main .tdc-msg').textContent
const digita = async (rotulo, v) => {
  const i = document.querySelector(`main input[aria-label="${rotulo}"]`)
  await act(async () => { Object.getOwnPropertyDescriptor(dom.window.HTMLInputElement.prototype, 'value').set.call(i, v); i.dispatchEvent(new dom.window.Event('input', { bubbles: true })) })
}
const clica = async (t, i = 0) => { const b = vivos(t)[i]; assert.ok(b, `botão ${t}`); await act(async () => b.click()); await espera() }
const liga = async t => { const b = document.querySelector(`main [role=switch][aria-label="${t}"]`); assert.ok(b, t); await act(async () => b.click()); await espera() }
const em = t => { const e = document.querySelector(t).cloneNode(true); e.querySelectorAll('style').forEach(x => x.remove()); return e.textContent }

async function monta(estado, { responde = () => ({ ok: true }), guardado = { prefs: PT }, leituras = LEITURAS, foraDe = '' } = {}) {
  const pedidos = [], reg = [], lidas = []
  sdk.avisos.length = sdk.idas.length = 0
  tela.default.register({
    rest: async (caminho, o = {}) => {
      if (o.method === 'POST') { pedidos.push([caminho, o.body]); return responde(caminho, o.body, estado) }
      lidas.push(caminho)
      if (caminho === '/look' && estado.velho) return { ok: false, error: { key: 'no_plugin' } }
      if (caminho === '/state' || caminho === '/look') return estado.mudo ? { ok: false, error: { key: 'unexpected', cause: 'M' } } : structuredClone(estado)
      if (caminho === '/stuck') return estado.cego ? { ok: false, error: { key: 'unexpected', cause: 'Z' } } : { ok: true, stuck: estado.parados || [], machine: estado.machine, changes: estado.mudou || [] }
      if (caminho.startsWith('/spend')) return { ok: true, profiles: [{ profile: 'loja', tokens: 2500000, sessions: 3 }, { profile: 'default', tokens: 900, sessions: 1 }] }
      const quem = new URL('http://x' + caminho).searchParams.get('account')
      return { ok: true, plan: '', reason: '', signed_out: quem === foraDe, windows: quem === foraDe ? [] : leituras[quem] || [] }
    },
    storage: { get: (k, f) => (k in guardado ? guardado[k] : f), set: (k, v) => { guardado[k] = v } },
    register: c => reg.push(c)
  })
  document.body.innerHTML = '<div id="r"></div>'
  const raiz = createRoot(document.getElementById('r'))
  await act(async () => raiz.render(h(QueryClientProvider, { client: new QueryClient() }, h(reg[0].data.render))))
  await espera(); await espera()
  return { pedidos, reg, lidas, guardado, fecha: () => act(async () => raiz.unmount()) }
}

test('barra e mouse em cima: só o que está em uso e tem limite', async () => {
  const m = await monta(base())
  assert.equal(em('nav'), 'Claude 60%OpenAI 34%')
  for (const x of ['pessoal@falso.test', 'Semana', 'Fable', '12%', 'Codex', 'Clique para trocar']) assert.ok(em('aside').includes(x) || x === 'Semana', x)
  assert.ok(!em('aside').includes('Trabalho') && !em('aside').includes('Grok'))
  assert.equal(typeof m.reg[0].data.render, 'function')
  assert.deepEqual(m.pedidos, [])
  await m.fecha()
})

test('central: todos os limites em cada conta, e quem não tem limite vai para o rodapé', async () => {
  const m = await monta(base())
  const guardada = cartao('Trabalho'), uso = cartao('pessoal@falso.test')
  for (const x of ['10%', 'usados', 'Fable 3%', 'renova ']) assert.ok(guardada.textContent.includes(x), x)
  for (const x of ['28 perfis', '60%', 'Fable 12%', 'Em uso']) assert.ok(uso.textContent.includes(x), x)
  assert.ok(uso.classList.contains('tdc-held') && !guardada.classList.contains('tdc-held'))
  assert.equal(rodape(), 'Também conectados: Grok')
  assert.deepEqual([vivos('Usar').length, document.querySelectorAll('main .tdc-mac').length], [1, 0])
  await clica('Ver todos')
  assert.ok(cartao('Conta 1').textContent.includes('Sem leitura de limite agora.'))
  await clica('Mostrar menos')
  assert.equal(cartao('Conta 1'), undefined)
  await m.fecha()
})

test('a troca vale na hora e tem Desfazer; o erro aparece no rodapé, sem Desfazer', async () => {
  let ok = false
  const m = await monta(base(), { responde: (c, corpo, e) => {
    if (!ok) return { ok: false, error: { key: 'signed_out' } }
    for (const a of e.providers[0].accounts) Object.assign(a, { in_use: a.id === corpo.account, profiles: a.id === corpo.account ? 28 : 0 })
    return { ok: true, changed: 28, apart: [] }
  } })
  await clica('Usar')
  assert.ok(rodape().includes('Essa conta está deslogada.') && !vivos('Desfazer').length)
  ok = true
  await clica('Usar')
  assert.deepEqual(m.pedidos.at(-1), ['/use', { provider: CLAUDE, account: 't', auto: false }])
  assert.equal(rodape(), 'Trabalho está em uso.')
  assert.ok(cartao('Trabalho').textContent.includes('Em uso'))
  await clica('Desfazer')
  assert.deepEqual(m.pedidos.at(-1), ['/use', { provider: CLAUDE, account: 'p', auto: false }])
  assert.ok(rodape() === 'Desfeito.' && cartao('pessoal@falso.test').textContent.includes('Em uso'))
  await m.fecha()
})

test('troca automática: mora nos detalhes da conta em uso, e a troca respeita a escolha', async () => {
  const e = base()
  const m = await monta(e)
  assert.equal(document.querySelector('main [role=switch]'), null)
  await clica('pessoal@falso.test')
  assert.ok(em('main .tdc-page').includes('No limite, o Hermes para e espera você.'))
  await liga('Trocar sozinho no limite')
  assert.deepEqual(m.pedidos.at(-1), ['/use', { provider: CLAUDE, account: 'p', auto: true }])
  await m.fecha()
  e.providers[0].auto = true
  const n = await monta(e)
  await clica('Usar')
  assert.equal(n.pedidos.at(-1)[1].auto, true)
  await n.fecha()
})

test('perfis divididos: completa a troca sem oferecer Desfazer; login de um perfil só não prende o botão', async () => {
  const e = base()
  e.providers[0].accounts = [conta('p', 'Pessoal', { in_use: true, profiles: 20 }), conta('t', 'Leo', { profiles: 7 }), conta('s', 'Só', { profiles: 1, only: 'gama' })]
  let m = await monta(e, { responde: () => ({ ok: true, changed: 27, apart: ['gama'] }) })
  assert.ok(cartao('Pessoal').textContent.includes('Em 20 de 28 perfis') && cartao('Só').textContent.includes('Logada só no perfil gama'))
  assert.equal(vivos('Usar').length, 2)
  await clica('Usar', 1)
  assert.ok(rodape().startsWith('Leo está em uso.') && rodape().includes('login próprio: gama') && !vivos('Desfazer').length)
  await m.fecha()
  e.providers[0].accounts = [conta('p', 'Pessoal', { in_use: true, profiles: 27 }), conta('s', 'Só', { profiles: 1, only: 'gama' })]
  m = await monta(e)
  assert.ok(cartao('Pessoal').textContent.includes('Em uso') && !vivos('Usar').length)
  await m.fecha()
})

test('lápis no cartão: Enter salva em todos os Macs da conta, Esc desiste, e a falha aparece', async () => {
  let falha = false
  const m = await monta(base(), { responde: () => (falha ? { ok: false, error: { key: 'busy' } } : { ok: true }) })
  const tecla = async key => { await act(async () => document.querySelector('main .tdc-ren input').dispatchEvent(new dom.window.KeyboardEvent('keydown', { key, bubbles: true }))); await espera() }
  await clica('Renomear pessoal@falso.test')
  assert.equal(document.querySelector('main .tdc-ren input').value, '')
  await digita('Nome da conta', 'Casa'); await tecla('Escape')
  assert.ok(!document.querySelector('main .tdc-ren') && !m.pedidos.length)
  await clica('Renomear Trabalho')
  assert.equal(document.querySelector('main .tdc-ren input').value, 'Trabalho')
  await digita('Nome da conta', 'Empresa'); await tecla('Enter')
  assert.deepEqual(m.pedidos, [['/name', { provider: CLAUDE, account: 't', name: 'Empresa' }]])
  assert.ok(!document.querySelector('main .tdc-ren'))
  falha = true
  await clica('Renomear Trabalho'); await clica('Salvar')
  assert.equal(rodape(), 'Outra troca está em andamento. Tente daqui a pouco.')
  await m.fecha()
})

test('o painel só fecha com clique fora ou Esc, e no meio de um login nem com clique fora', async () => {
  const barra = (regra, alvo) => { let n = 0; sdk.painel.regras[regra]({ target: alvo, preventDefault: () => { n++ } }); return n === 1 }
  const e = base()
  let m = await monta(e)
  assert.ok(barra('onFocusOutside') && !barra('onPointerDownOutside') && !barra('onEscapeKeyDown', document.body))
  await clica('Renomear Trabalho')
  assert.ok(barra('onEscapeKeyDown', document.querySelector('main .tdc-ren input')))
  await m.fecha()
  e.sign_in = { provider: CLAUDE, phase: 'waiting', url: 'https://falso.test/a', code: null }
  m = await monta(e)
  assert.ok(barra('onFocusOutside') && barra('onPointerDownOutside') && !barra('onEscapeKeyDown', document.body))
  await m.fecha()
  assert.ok(!barra('onPointerDownOutside'))
})

test('detalhes: renomear, descansar até renovar e tirar do descanso', async () => {
  const e = base()
  e.providers[0].auto = true
  let m = await monta(e)
  await clica('Trabalho'); await clica('Descansar até renovar')
  assert.deepEqual(m.pedidos.at(-1), ['/rest', { provider: CLAUDE, account: 't', until: LEITURAS.t[0].resets }])
  await digita('Nome da conta', 'Empresa')
  await clica('Salvar')
  assert.deepEqual(m.pedidos.at(-1), ['/name', { provider: CLAUDE, account: 't', name: 'Empresa' }])
  await m.fecha()
  e.providers[0].accounts[1].rests_until = daqui(5)
  m = await monta(e)
  await clica('Trabalho')
  assert.ok(em('main .tdc-page').includes('Em descanso, volta em 5h00'))
  await clica('Tirar do descanso')
  assert.deepEqual(m.pedidos.at(-1), ['/rest', { provider: CLAUDE, account: 't', until: null }])
  await m.fecha()
})

test('aviso perto do limite: uma vez por nível, com botão que troca', async () => {
  const leituras = { ...LEITURAS, p: [{ label: 'Current session', used: 8, resets: daqui(3) }, { label: 'Current week', used: 91, resets: daqui(84) }] }
  const guardado = { prefs: PT }
  let m = await monta(base(), { leituras, guardado })
  assert.equal(sdk.avisos.length, 1)
  assert.equal(sdk.avisos[0].title, 'Claude: 91% usado')
  assert.equal(sdk.avisos[0].action.label, 'Usar Trabalho')
  assert.deepEqual(m.pedidos, [])
  await act(async () => sdk.avisos[0].action.onClick()); await espera()
  assert.deepEqual(m.pedidos, [['/use', { provider: CLAUDE, account: 't', auto: false }]])
  await m.fecha()
  m = await monta(base(), { leituras, guardado })  // app reaberto: o mesmo nível não avisa de novo
  assert.equal(sdk.avisos.length, 0)
  await m.fecha()
  m = await monta(base(), { leituras, guardado: { prefs: { ...PT, warn: false } } })
  assert.equal(sdk.avisos.length, 0)
  await m.fecha()
})

test('esconder e-mails vale para mouse em cima, carteira e dica do nome', async () => {
  const m = await monta(base(), { guardado: { prefs: { ...PT, hide: true } } })
  assert.ok(!document.body.innerHTML.includes('pessoal@') && em('main').includes('p•••') && em('aside').includes('p•••'))
  await m.fecha()
})

test('Usado ou Falta muda tudo, fica guardado e aproveita a escolha da 1.x', async () => {
  const guardado = { prefs: PT }
  let m = await monta(base(), { guardado })
  await clica('Falta')
  assert.equal(em('nav'), 'Claude 40%OpenAI 66%')
  assert.equal(document.querySelector('main [role=progressbar]').getAttribute('aria-valuenow'), '40')
  assert.ok(em('main').includes('40% da semana'))
  assert.equal(guardado.prefs.show, 'left')
  await m.fecha()
  m = await monta(base(), { guardado: { mostra: 'falta' } })
  assert.equal(em('nav'), 'Claude 40%OpenAI 66%')
  await m.fecha()
})

test('ajustes e idioma', async () => {
  const m = await monta(base())
  await clica('Ajustes'); await clica('English')
  assert.ok(em('main').includes('Warn near the limit') && m.guardado.prefs.language === 'en')
  await clica('Back')
  assert.ok(em('main').includes('In use') && em('aside').includes('Click to change account.'))
  await m.fecha()
  assert.deepEqual([tela.pickLanguage('auto', 'pt-BR'), tela.pickLanguage('auto', 'en-US'), tela.pickLanguage('auto'), tela.pickLanguage('en', 'pt')], ['pt', 'en', 'en', 'en'])
})

test('adicionar conta: OpenAI mostra o código, Claude pede o da página, e nada disso troca a conta em uso', async () => {
  const m = await monta(base(), { responde: (c, corpo, e) => {
    if (c === '/sign-in') e.sign_in = { provider: corpo.provider, phase: 'waiting', url: 'https://auth.example/d', code: corpo.provider === CLAUDE ? null : 'ABCD-1234', message: '' }
    if (c === '/sign-in/cancel') e.sign_in = { ...e.sign_in, phase: 'cancelled' }
    if (c === '/sign-in/code') {
      if (corpo.code === 'certo') e.providers[0].accounts.push(conta('n', 'Nova'))
      e.sign_in = { ...e.sign_in, phase: corpo.code === 'certo' ? 'done' : 'error', message: corpo.code === 'certo' ? '' : 'code_refused' }
    }
    return { ok: true, sign_in: e.sign_in }
  } })
  await clica('Adicionar conta OpenAI')
  assert.deepEqual(m.pedidos, [['/sign-in', { provider: 'openai-codex' }]])
  assert.ok(em('main').includes('ABCD-1234') && !document.querySelector('main input'))
  await clica('Abrir página')
  assert.deepEqual(sdk.abertos, ['https://auth.example/d'])
  await clica('Cancelar'); await espera()
  assert.equal(document.querySelector('main .tdc-page'), null)
  await clica('Adicionar conta Claude')
  assert.ok(em('main .tdc-page').includes('cole aqui') && vivos('Confirmar')[0].disabled)
  await digita('Código da página', ' errado '); await clica('Confirmar'); await espera()
  assert.deepEqual(m.pedidos.at(-1), ['/sign-in/code', { code: 'errado' }])
  assert.ok(em('main [role=alert]').includes('não aceitou esse código'))
  await clica('Tentar de novo'); await digita('Código da página', 'certo'); await clica('Confirmar'); await espera()
  assert.equal(rodape(), 'A conta entrou. Ela só é usada quando você escolher.')
  assert.ok(cartao('Nova').textContent.includes('Usar') && !m.pedidos.some(x => x[0] === '/use'))
  assert.ok(!JSON.stringify(m.guardado).includes('certo') && !document.body.innerHTML.includes('certo'))
  await m.fecha()
})

test('login perdido porque o Hermes reiniciou: a tela não fica presa nele', async () => {
  const e = base()
  const m = await monta(e, { responde: (c, corpo) => ({ ok: true, sign_in: e.sign_in = c === '/sign-in' ? { provider: corpo.provider, phase: 'waiting', url: 'https://auth.example/d', code: null, message: '' } : { phase: 'none' } }) })
  await clica('Adicionar conta Claude')
  assert.ok(em('main .tdc-page').includes('cole aqui'))
  await clica('Cancelar'); await espera()
  assert.ok(!document.querySelector('main .tdc-page') && cartao('Trabalho'))
  await m.fecha()
})

test('login em andamento volta à tela quando o pop-up é aberto de novo, e o erro de abrir aparece', async () => {
  const e = base()
  e.sign_in = { provider: CLAUDE, phase: 'waiting', url: 'https://auth.example/d', code: null, message: '' }
  let m = await monta(e); await espera()
  assert.ok(em('main .tdc-page').includes('Conta Claude') && vivos('Cancelar').length === 1)
  await m.fecha()
  m = await monta(base(), { responde: () => ({ ok: false, error: { key: 'no_claude' } }) })
  await clica('Adicionar conta Claude')
  assert.ok(em('main [role=alert]').includes('Claude Code não foi encontrado'))
  await clica('Voltar')
  assert.ok(!document.querySelector('main .tdc-page') && cartao('Trabalho'))
  await m.fecha()
})

test('uso por perfil vem desligado; ligado, só é lido nos detalhes; atualizar relê todas as contas', async () => {
  const m = await monta(base())
  await clica('pessoal@falso.test')
  assert.ok(!m.lidas.some(x => x.startsWith('/spend')) && !em('main').includes('Uso por perfil'))
  await clica('Voltar'); await clica('Ajustes'); await liga('Mostrar uso por perfil'); await clica('Voltar')
  assert.ok(!m.lidas.some(x => x.startsWith('/spend')))
  await clica('pessoal@falso.test')
  assert.ok(em('main').includes('loja') && em('main').includes('2.5M') && em('main').includes('900'))
  await clica('Voltar')
  m.lidas.length = 0
  await clica('Atualizar')
  assert.deepEqual(m.lidas.filter(x => x.includes('now=true')).map(x => new URL('http://x' + x).searchParams.get('account')).sort(), ['o', 'p', 't', 'x'])
  await m.fecha()
})

test('servidor fora do ar, bloco com erro e troca desfeita aparecem em palavras', async () => {
  let m = await monta({ ok: false, error: { key: 'unexpected', cause: 'X' } })
  assert.ok(rodape().includes('Falha inesperada (X)') && botoes('Tentar de novo').length && em('nav') === 'Contas: sem resposta')
  await m.fecha()
  const e = base()
  Object.assign(e, { notice: { key: 'recovered' }, pending: true })
  e.providers[1] = { ...e.providers[1], accounts: [], error: { key: 'unexpected', cause: 'Y' } }
  m = await monta(e); await espera()
  assert.ok(rodape().includes('troca interrompida foi desfeita') && em('main').includes('Falha inesperada (Y)') && em('main').includes('Trabalho'))
  await m.fecha()
})

test('ritmo, prazos, nomes e textos iguais nos dois idiomas', () => {
  const agora = 1e12, v = { w: { ...textos.pt }, lang: 'pt', show: 'used' }
  const x = (used, h) => ({ label: 'Current week', used, resets: agora / 1000 + h * 3600 })
  assert.match(tela.pace(x(80, 84), v, false, agora), /^Nesse ritmo acaba .+\. Renova /)
  assert.match(tela.pace(x(20, 84), v, false, agora), /^Dá até renovar/)
  assert.match(tela.pace(x(100, 84), v, false, agora), /^Esgotou/)
  assert.match(tela.pace(x(0, 84), v, false, agora), /^Sem uso/)
  assert.match(tela.pace(x(9, 167), v, false, agora), /^Renova/)  // cedo demais para falar em ritmo
  // A escolha do limite principal não muda quando o outro esgota.
  const j = (s, w, f) => [{ label: 'Current session', used: s }, { label: 'Current week', used: w }, { label: 'Fable week', used: f, scope: 'model' }]
  assert.deepEqual([j(80, 50, 9), j(100, 50, 9), j(10, 50, 100), []].map(l => (tela.headline(l) || {}).label), ['Current session', 'Current session', 'Current session', undefined])
  assert.equal(tela.headline(j(10, 100, 0)).used, 10)
  assert.equal(tela.headline(j(100, 27, 0), 'week').used, 27)
  assert.equal(tela.headline(j(null, 40, 5)).used, 40)
  assert.equal(tela.headline(j(12, null, 50), 'week').used, 12)
  assert.equal(tela.headline([{ label: 'Weekly', used: 85 }, { label: '5h limit', used: 4 }]).used, 4)
  assert.deepEqual(tela.shortNames(['mac-studio', 'MacBook Sala', 'Mac-Mini', 'PC-77', 'Mac', 'Escritório']), ['Studio', 'Sala', 'Mini', 'PC-77', 'Mac', 'Escritório'])
  assert.deepEqual(tela.shortNames(['MacBook Pro', 'Mac-Pro']), ['MacBook Pro', 'Mac-Pro'])
  assert.equal(tela.elapsed(x(1, 84), agora), 50)
  assert.equal(tela.elapsed({ label: 'Current session', used: 1, resets: agora / 1000 + 9000 }, agora), 50)
  assert.equal(tela.when(agora / 1000 + 5400, v, agora), 'em 1h30')
  assert.deepEqual(['Current session', '5h limit', 'Weekly', 'Opus week', 'Outra'].map(n => tela.windowName(n, v.w)), ['Sessão', 'Sessão', 'Semana', 'Opus', 'Outra'])
  assert.deepEqual([0, 0.4, 49.5, 99.6, 100].map(n => tela.shown(n, 'used') + tela.shown(n, 'left')), [100, 100, 100, 100, 100])
  assert.deepEqual([Object.keys(textos.en), Object.keys(textos.en.err)], [Object.keys(textos.pt), Object.keys(textos.pt.err)])
})

test('conta deslogada, dita pela leitura do limite, aparece como deslogada', async () => {
  const m = await monta(base(), { leituras: LEITURAS, foraDe: 'p' })
  assert.ok(em('nav').startsWith('Claude –') && em('aside').includes('Deslogada') && cartao('pessoal@falso.test').textContent.includes('Deslogada'))
  await m.fecha()
})

test('sessão por padrão; barra, cartão e hover seguem o ajuste mesmo ao reabrir', async () => {
  const p = [{ label: 'Current week', used: 2, resets: daqui(84) }, { label: 'Current session', used: 9, resets: daqui(3) }]
  const opts = { leituras: { ...LEITURAS, p }, guardado: { prefs: { ...PT, show: 'left' } } }
  const confere = (principal, outro) => {
    assert.ok(em('nav').startsWith(`Claude ${principal}`), em('nav'))
    assert.equal(document.querySelector('aside section .tdc-n').textContent, principal)
    const card = cartao('pessoal@falso.test')
    assert.equal(card.querySelector('.tdc-big').textContent, principal)
    assert.ok(em('aside').includes(outro) && card.textContent.includes(outro))
  }
  let m = await monta(base(), opts)
  confere('91%', '98%')
  await clica('Ajustes'); await clica('Semana'); await clica('Voltar')
  confere('98%', '91%')
  await m.fecha()
  m = await monta(base(), opts)
  confere('98%', '91%')
  await clica('Ajustes'); await clica('Sessão'); await clica('Voltar')
  confere('91%', '98%')
  await m.fecha()
})

test('barra: a reserva só aparece a partir de 75%, com a leitura dela, e some quando não ajuda saber', async () => {
  const semana = used => [{ label: 'Current week', used, resets: daqui(84) }]
  const chips = () => [...document.querySelectorAll('nav .tdc-chip')].map(e => [e.textContent, e.className.replace(/tdc-|chip/g, '').trim(), e.style.getPropertyValue('--n')])
  let m = await monta(base(), { leituras: { ...LEITURAS, p: semana(74) } })
  assert.equal(em('nav'), 'Claude 74%OpenAI 34%')
  await m.fecha()
  m = await monta(base(), { leituras: { ...LEITURAS, p: semana(91), t: semana(10) } })
  assert.deepEqual(chips(), [['Claude 91%', 'stop', '91%'], ['reserva 10%', 'spare', '10%'], ['OpenAI 34%', '', '34%']])
  await m.fecha()
  m = await monta(base(), { leituras: { ...LEITURAS, p: semana(80), t: semana(94) }, guardado: { prefs: { ...PT, show: 'left' } } })
  assert.deepEqual(chips().slice(0, 2), [['Claude 20%', 'warn', '20%'], ['reserva 6%', 'stop spare', '6%']])
  await m.fecha()
  const e = base()
  e.providers[0].accounts[1].only = 'gama'  // login de um perfil só não serve de reserva
  m = await monta(e, { leituras: { ...LEITURAS, p: semana(91) } })
  assert.ok(!em('nav').includes('reserva'))
  await m.fecha()
  m = await monta(base(), { leituras: { ...LEITURAS, p: semana(91) }, foraDe: 't' })
  assert.ok(!em('nav').includes('reserva'))
  await m.fecha()
})

test('alerta de perfil sem limite: barra, mouse em cima, pop-up e notificação, com a saída em um clique', async () => {
  const e = base(), guardado = { prefs: PT }
  const leituras = { ...LEITURAS, p: [{ label: 'Current week', used: 100, resets: daqui(5) }] }
  const nomes = ['default', 'loja', 'obra', 'gama', 'sitio', 'delta']
  e.parados = [{ provider: CLAUDE, account: 'p', profiles: nomes, back: daqui(5), go: 't' }]
  let m = await monta(e, { leituras, guardado, responde: () => { e.parados = []; return { ok: true, changed: 28, apart: ['gama'] } } })
  assert.equal(em('nav'), 'Claude 100%6 perfis sem limitereserva 10%OpenAI 34%')
  const parada = cartao('pessoal@falso.test'), saida = cartao('Trabalho')
  assert.ok(parada.classList.contains('tdc-dead') && parada.textContent.includes('Parados: default, loja, obra e mais 3'))
  assert.ok(saida.querySelector('.tdc-go'))  // a saída é o único botão em destaque
  assert.equal(document.querySelectorAll('main .tdc-go').length, 1)
  assert.equal(rodape(), 'default, loja, obra e mais 3 sem limite no Claude, volta em 5h00')
  assert.deepEqual(sdk.avisos.map(x => [x.kind, x.title, x.action.label]), [['error', '6 perfis estão sem limite no Claude', 'Usar Trabalho']])
  await clica('Ver')
  const frase = 'default, loja, obra e mais 3 usam a conta pessoal@falso.test, que esgotou. Ela volta em 5h00.'
  for (const onde of ['main .tdc-alarm', 'aside']) assert.ok(em(onde).includes('6 perfis estão sem limite no Claude') && em(onde).includes(frase), onde)
  assert.ok(em('main .tdc-alarm').includes(nomes.join(', ')))
  assert.deepEqual(m.pedidos, [])
  await clica('Usar Trabalho'); await espera()
  assert.deepEqual(m.pedidos, [['/use', { provider: CLAUDE, account: 't', auto: false }]])
  assert.equal(document.querySelector('main .tdc-alarm'), null)
  assert.ok(sdk.avisos.at(-1).message.includes('Trabalho está em uso.') && sdk.avisos.at(-1).message.includes('login próprio: gama'))
  await m.fecha()
  e.parados = [{ provider: CLAUDE, account: 'p', profiles: ['obra'], back: daqui(5), go: null }]
  m = await monta(e, { leituras, guardado })  // o mesmo perfil no mesmo período: o alerta fica, a notificação não repete
  assert.equal(sdk.avisos.length, 0)
  await clica('Ver')
  assert.ok(em('main .tdc-alarm').includes('obra está sem limite no Claude') && em('main .tdc-alarm').includes('Nenhuma outra conta logada ali'))
  assert.equal(document.querySelectorAll('main .tdc-alarm button').length, 0)
  await m.fecha()
  e.parados[0].profiles = ['obra', 'novo']
  m = await monta(e, { leituras, guardado })
  assert.equal(sdk.avisos.length, 1)
  await m.fecha()
})

test('alerta: a falha da saída aparece no quadro, e a resposta sem alertas não derruba a tela', async () => {
  const e = base()
  e.parados = [{ provider: CLAUDE, account: 'p', profiles: ['obra'], back: null, go: 't' }, { provider: CLAUDE, account: 'sumiu', profiles: ['x'], back: null, go: null }]
  let m = await monta(e, { responde: () => ({ ok: false, error: { key: 'busy' } }) })
  await clica('Ver')
  assert.equal(document.querySelectorAll('main .tdc-alarm').length, 1)
  await clica('Usar Trabalho')
  assert.ok(em('main .tdc-alarm').includes('Outra troca está em andamento.'))
  await m.fecha()
  m = await monta({ ...base(), parados: undefined })
  assert.ok(rodape() === 'Também conectados: Grok' && !document.querySelector('main .tdc-dead'))
  await m.fecha()
})

// Três máquinas: a da janela é "m" (Studio). A conta Ana é a mesma pessoa em todas, com ids diferentes.
const rota = id => ({ connectionId: id, profile: 'default', targetProfile: 'default', mode: 'local' })
const LONGE = [{ label: 'Current week', used: 10, resets: daqui(5) }]
function frota() {
  const f = {
    pedidos: [], lidas: [], falha: {}, parados: { m: [], l: [], x: [] },
    e: {
      m: { ...base(), machine: { name: 'Studio', profiles: 28 } },
      l: { ok: true, notice: null, sign_in: { phase: 'none' }, machine: { name: 'MacBook Sala', profiles: 1 }, providers: [
        bloco(CLAUDE, 'Claude', [conta('dir:1', 'ana@falso.test', { who: 'ana', in_use: true, profiles: 1 })], { total: 1, join: 'page', live: true })] },
      x: { ok: true, notice: null, sign_in: { phase: 'none' }, machine: { name: 'Mac-Mini', profiles: 1 }, providers: [
        bloco(CLAUDE, 'Claude', [conta('dir:1', 'bia@falso.test', { who: 'bia', in_use: true, profiles: 1 }), conta('dir:2', 'ana@falso.test', { who: 'ana' })], { total: 1, join: 'page', live: true })] }
    }
  }
  f.e.m.providers = [bloco(CLAUDE, 'Claude', [conta('dir:9', 'ana@falso.test', { who: 'ana', in_use: true, profiles: 28 }), conta('dir:8', 'bia@falso.test', { who: 'bia' })], { join: 'page', live: true })]
  f.faz = (id, path, body) => {
    const e = f.e[id]
    f.pedidos.push([id, path, body])
    if (path === '/use') {
      const b = e.providers.find(p => p.id === body.provider)
      for (const a of b.accounts) Object.assign(a, { in_use: a.id === body.account, profiles: a.id === body.account ? b.total : 0 })
      return { ok: true, changed: b.total, apart: [] }
    }
    if (path === '/sign-in') return { ok: true, sign_in: e.sign_in = { provider: body.provider, phase: 'waiting', url: 'https://auth.example/d', code: null, message: '' } }
    return { ok: true, sign_in: e.sign_in }
  }
  Object.assign(sdk.rede, {
    lista: [{ id: 'l', kind: 'local', label: 'This device' }, { id: 'm', kind: 'remote', label: 'mac-studio.rede.ts.net:9444' }, { id: 'x', kind: 'remote', label: 'mac-mini' }],
    rotas: [rota('l'), { ...rota('m'), profile: 'loja', targetProfile: 'loja' }, rota('m'), rota('x')],
    pede: async (r, metodo, { path, body }) => {
      if (f.falha[r.connectionId]) throw f.falha[r.connectionId]
      assert.deepEqual([r.targetProfile, metodo], ['default', 'plugin.hermes-switchboard.call'])
      if (body) return f.faz(r.connectionId, path, body)
      f.lidas.push([r.connectionId, path.split('?')[0]])
      const e = f.e[r.connectionId]
      if (path === '/look' || path === '/state') return structuredClone(e)
      if (path === '/stuck') return { ok: true, machine: e.machine, stuck: f.parados[r.connectionId] }
      return { ok: true, plan: '', signed_out: false, windows: LONGE }
    }
  })
  sdk.rede.aqui.set('m')
  f.abre = async () => {
    f.e.m.parados = f.parados.m
    const m = await monta(f.e.m, { responde: (c, corpo) => f.faz('m', c, corpo), leituras: { 'dir:9': LONGE, 'dir:8': LONGE } })
    await espera(); await espera()
    return m
  }
  return f
}
const solta = () => { Object.assign(sdk.rede, { lista: [], rotas: [] }); sdk.rede.aqui.set(null) }
const macs = () => [...document.querySelectorAll('main .tdc-mac')].map(b => [b.getAttribute('aria-label') || b.textContent, b.getAttribute('aria-pressed')])
const usos = f => f.pedidos.filter(x => x[1] === '/use').map(x => [x[0], x[2].account])

test('várias máquinas: a mesma conta é um cartão só, e o botão diz e troca só a máquina escolhida', async () => {
  const f = frota(), m = await f.abre()
  assert.deepEqual(macs(), [['Todos', 'false'], ['Sala', 'false'], ['Studio', 'true'], ['Mini', 'false']])
  assert.equal(document.querySelectorAll('main article').length, 2)
  assert.ok(cartao('ana@falso.test').textContent.includes('Sala e Studio') && cartao('bia@falso.test').textContent.includes('Mini'))
  assert.ok(!f.lidas.some(x => x[1] === '/state') && !f.pedidos.length)  // abrir só lê
  await clica('Mini')
  assert.ok(cartao('bia@falso.test').textContent.includes('Em uso'))
  await clica('Usar no Mini')
  assert.deepEqual(usos(f), [['x', 'dir:2']])
  assert.ok(rodape() === 'Mini agora usa ana@falso.test.' && cartao('ana@falso.test').textContent.includes('Em todos'))
  await clica('Desfazer')
  assert.deepEqual(usos(f).at(-1), ['x', 'dir:1'])
  await clica('Sala')
  assert.ok(vivos('Entrar no Sala').length === 1 && !vivos('Usar no Sala').length)  // só troca entre contas logadas ali
  await clica('Entrar no Sala')
  assert.deepEqual(f.pedidos.at(-1), ['l', '/sign-in', { provider: CLAUDE }])
  await espera()
  for (const x of ['Conta Claude no Sala', 'Entre como bia@falso.test.']) assert.ok(em('main .tdc-page').includes(x), em('main .tdc-page'))
  await m.fecha(); solta()
})

test('Todos: troca em cada máquina que tem a conta, diz onde falta entrar, e Desfazer devolve cada uma', async () => {
  const f = frota(), m = await f.abre()
  await clica('Todos')
  assert.equal(vivos('Usar em todos').length, 2)
  await clica('Usar em todos', 1)
  assert.deepEqual(usos(f), [['m', 'dir:8']])  // Mini já usa a Bia, e o Sala não tem o login dela
  assert.equal(rodape(), 'Studio agora usa bia@falso.test. Falta entrar: Sala.')
  await clica('Desfazer')
  assert.deepEqual(usos(f).at(-1), ['m', 'dir:9'])
  f.pedidos.length = 0
  f.e.l.providers[0].accounts.push(conta('dir:3', 'bia@falso.test', { who: 'bia' }))
  await clica('Atualizar'); await espera()
  await clica('Usar em todos', 1)
  assert.deepEqual(usos(f).sort(), [['l', 'dir:3'], ['m', 'dir:8']])
  assert.ok(rodape() === 'Sala e Studio agora usam bia@falso.test.' && cartao('bia@falso.test').textContent.includes('Em todos'))
  await clica('Desfazer')
  assert.deepEqual(usos(f).slice(2).sort(), [['l', 'dir:1'], ['m', 'dir:9']])
  await clica('Adicionar conta Claude')
  assert.ok(em('main .tdc-page').includes('Em qual máquina?'))
  await clica('Mini')
  assert.deepEqual(f.pedidos.at(-1), ['x', '/sign-in', { provider: CLAUDE }])
  await m.fecha(); solta()
})

test('Desfazer só vale para a troca dele: some se a conta mudou depois, e não passa por cima de outra troca', async () => {
  const f = frota()
  f.e.l.providers[0].accounts.push(conta('dir:3', 'bia@falso.test', { who: 'bia' }))
  const m = await f.abre()
  const muda = (id, uso) => { for (const a of f.e[id].providers[0].accounts) Object.assign(a, { in_use: a.id === uso, profiles: a.id === uso ? f.e[id].providers[0].total : 0 }) }
  await clica('Todos'); await clica('Usar em todos', 1)
  assert.equal(usos(f).length, 2)
  muda('l', 'dir:1')  // outra janela trocou o Sala de volta, e esta tela ainda não sabe
  await clica('Desfazer'); await espera()
  assert.deepEqual(usos(f).slice(2), [['m', 'dir:9']])  // só o Studio é desfeito
  assert.equal(rodape(), 'Sala: A conta mudou depois disso, então não foi desfeito. Desfeito: Studio.')
  await clica('Studio'); await clica('Usar no Studio')
  assert.equal(vivos('Desfazer').length, 1)
  muda('m', 'dir:9')
  await clica('Atualizar'); await espera()  // agora a tela sabe: a frase e o botão saem
  assert.ok(!vivos('Desfazer').length && !rodape().includes('agora usa'))
  await m.fecha(); solta()
})

test('Chaves trancadas não viram conta deslogada: sem Entrar, e Todos diz onde trocar', async () => {
  const f = frota()
  for (const a of f.e.x.providers[0].accounts) Object.assign(a, { signed_in: false, locked: true })
  const m = await f.abre()
  await clica('Mini')
  assert.ok(!vivos('Entrar no Mini').length && !vivos('Entrar').length)
  const tela = document.querySelector('.tdc-main').textContent
  assert.ok(tela.includes('Chaves trancadas') && !tela.includes('Deslogada'), tela)
  const antes = f.pedidos.length
  await clica('Todos'); await clica('Usar em todos')
  assert.ok(rodape().includes('Chaves trancadas: Mini. Troque pelo app do Hermes aberto nesse Mac.'), rodape())
  assert.ok(f.pedidos.slice(antes).every(p => p[0] !== 'x' || p[1] !== '/use'))
  await m.fecha(); solta()
})

test('entrar de novo diz de quem é o login, e plugin antigo é dito em Todos', async () => {
  const f = frota()
  Object.assign(f.e.x.providers[0].accounts[0], { signed_in: false })
  const m = await f.abre()
  await clica('Mini'); await clica('Entrar no Mini')
  assert.deepEqual(f.pedidos.at(-1), ['x', '/sign-in', { provider: CLAUDE, account: 'dir:1' }])
  f.e.x.providers[0].accounts[0].signed_in = true
  f.e.x.sign_in = { ...f.e.x.sign_in, phase: 'done', again: true, name: 'bia@falso.test', account: 'dir:1' }
  await clica('Atualizar'); await espera()
  assert.equal(rodape(), 'Entrou como bia@falso.test. Os perfis desta conta seguem nela.')
  await m.fecha()
  f.falha.x = Object.assign(new Error('x'), { code: -32601 })
  const n = await f.abre()
  await clica('Todos'); await clica('Usar em todos')
  assert.ok(rodape().includes('Mini: O Hermes dessa máquina não tem este plugin, ou tem uma versão antiga.') && !rodape().includes('Sem resposta'), rodape())
  await n.fecha(); solta()
})

test('Todos com uma máquina que falha: as outras trocam, e a que falhou é dita', async () => {
  const f = frota(), m = await f.abre()
  await clica('Todos')
  f.falha.x = new Error('fechado')
  await clica('Usar em todos', 0); await espera()
  assert.ok(rodape().includes('Mini: Essa máquina não respondeu.') && !vivos('Desfazer').length)
  assert.deepEqual(usos(f), [])
  await m.fecha()
  const n = await f.abre()  // fora do ar desde o começo
  await clica('Todos')
  assert.deepEqual(macs().at(-1), ['Mini, Sem resposta', 'false'])
  await clica('Usar em todos')
  assert.ok(rodape().includes('Studio agora usa bia@falso.test.') && rodape().includes('Sem resposta: Mini.'))
  await clica('Mini')
  assert.ok(rodape().includes('Essa máquina não respondeu.') && !vivos('Usar no Mini').length && cartao('ana@falso.test'))
  f.falha.x = null
  await clica('Tentar de novo'); await espera()
  assert.ok(vivos('Usar no Mini').length)
  f.falha.x = Object.assign(new Error('x'), { code: -32601 })
  await clica('Atualizar'); await espera()
  assert.ok(rodape().includes('não tem este plugin'))
  await n.fecha(); solta()
})

test('várias máquinas: o alerta diz qual, a barra segue a da janela, e a saída troca só a que parou', async () => {
  const f = frota()
  f.parados.x = [{ provider: CLAUDE, account: 'dir:1', profiles: ['default'], back: daqui(5), go: 'dir:2' }]
  const m = await f.abre()
  assert.deepEqual(macs().at(-1), ['Mini, Parado', 'false'])
  assert.equal(rodape(), 'Mini sem limite no Claude, volta em 5h00')
  assert.ok(!em('nav').includes('sem limite') && !sdk.avisos.length && !document.querySelector('main .tdc-dead'))
  await clica('Mini')
  assert.ok(cartao('bia@falso.test').classList.contains('tdc-dead') && cartao('ana@falso.test').querySelector('.tdc-go'))
  await clica('Ver')
  assert.ok(em('main .tdc-alarm').includes('Mini: default está sem limite no Claude'))
  await clica('Usar ana@falso.test')
  assert.deepEqual(usos(f), [['x', 'dir:2']])
  await m.fecha(); solta()
})

test('troca interrompida: só é desfeita na máquina da janela ou na escolhida', async () => {
  const f = frota()
  f.e.x.pending = true
  const m = await f.abre()
  assert.ok(!f.lidas.some(x => x[1] === '/state'))
  f.e.x.notice = { key: 'recovered' }
  await clica('Mini'); await espera()
  assert.deepEqual(f.lidas.filter(x => x[1] === '/state'), [['x', '/state']])
  assert.ok(rodape().includes('troca interrompida foi desfeita'))
  await m.fecha(); solta()
})

test('nomes das máquinas', () => {
  assert.deepEqual(['mac-studio.rede.ts.net:9444', '192.168.0.9:9119', 'Minha casa', 'escritorio'].map(tela.machineName), ['mac-studio', '192.168.0.9:9119', 'Minha casa', 'escritorio'])
  const w = textos.pt, de = (kind, label, own) => tela.machineTitle({ kind, label, name: tela.machineName(label) }, own, w)
  assert.deepEqual([de('local', 'This device', 'MacBook Sala'), de('local', 'This device'), de('remote', 'mac-studio.rede.ts.net:9444', 'Studio'), de('remote', 'mac-mini', 'Mac-Mini'), de('remote', 'Escritório', 'PC-77'), de('remote', 'mac-studio.rede.ts.net:9444')],
    ['MacBook Sala', 'Este computador', 'Studio', 'Mac-Mini', 'Escritório', 'mac-studio'])
})

test('o alerta não some: nem nos Ajustes, nem quando a leitura dele falha', async () => {
  const e = base()
  e.parados = [{ provider: CLAUDE, account: 'p', profiles: ['obra'], back: daqui(5), go: 't' }]
  let m = await monta(e)
  await clica('Ajustes')
  assert.ok(rodape().startsWith('obra sem limite no Claude') && em('main').includes('Avisar perto do limite'))
  await m.fecha()
  e.cego = true
  m = await monta(e)
  const frase = 'Não deu para conferir se algum perfil está sem limite.'
  assert.ok(rodape() === frase && em('aside').includes(frase) && em('main').includes('Trabalho'))
  e.cego = false
  await clica('Tentar de novo')
  assert.ok(rodape().startsWith('obra sem limite no Claude'))
  await m.fecha()
})

test('sem a lista de contas, o alerta ainda diz quem parou: barra, mouse em cima e pop-up', async () => {
  const e = { ...base(), mudo: true }
  e.parados = [{ provider: CLAUDE, account: 'p', profiles: ['obra', 'loja'], back: daqui(5), go: 't' }, { provider: 'openai-codex', account: 'o', profiles: ['obra'], back: null, go: null }]
  const m = await monta(e)
  assert.equal(em('nav'), 'Contas: sem resposta2 perfis sem limite')
  assert.ok(em('aside').includes('Falha inesperada (M)') && em('aside').includes('2 perfis sem limite: obra e loja.'))
  assert.ok(rodape().includes('Falha inesperada (M)') && rodape().includes('2 perfis sem limite: obra e loja.'))
  assert.equal(m.lidas.filter(x => x === '/stuck').length, 1)  // barra, mouse em cima e pop-up dividem a mesma leitura
  e.mudo = false
  await clica('Tentar de novo')
  assert.ok(cartao('pessoal@falso.test').classList.contains('tdc-dead') && cartao('Trabalho').querySelector('.tdc-go'))
  e.mudo = true  // a lista falha depois de uma leitura boa: o alerta e a saída ficam
  await clica('Atualizar')
  assert.ok(rodape().includes('2 perfis sem limite: obra e loja.') && cartao('Trabalho').querySelector('.tdc-go'))
  await m.fecha()
})

test('renomear com um Mac que falha diz qual foi', async () => {
  const f = frota(), m = await f.abre()
  f.falha.x = new Error('fechado')
  await clica('Renomear ana@falso.test')
  await digita('Nome da conta', 'Casa'); await clica('Salvar')
  assert.ok(f.pedidos.some(p => p[0] === 'm' && p[1] === '/name' && p[2].name === 'Casa'))
  assert.equal(rodape(), 'Mini: Essa máquina não respondeu. Confira se o Hermes está aberto nela.')
  await m.fecha(); solta()
})

const MUDA = { on: false, limit: 95, back: false, order: [], skip: [], last: null }
const marca = async t => { const i = document.querySelector(`main input[type=checkbox][aria-label="${t}"]`); assert.ok(i, t); await act(async () => i.click()); await espera() }

test('troca automática com três contas: percentual, ordem, volta e quem fica de fora', async () => {
  const e = base()
  e.providers[0].accounts.push(conta('c', 'Casa'))
  e.providers[0].change = { ...MUDA }
  const m = await monta(e, { responde: (c, corpo) => { const { provider, ...x } = corpo; e.providers[0].change = { ...MUDA, ...x }; return { ok: true } } })
  assert.equal(vivos('Troca automática, OpenAI: Desligada').length, 0)  // uma conta só não tem para onde ir
  await clica('Troca automática, Claude: Desligada')
  const campo = () => document.querySelector('main .tdc-pct input')
  const N = 'Trocar com (% de uso)'
  assert.ok(em('main .tdc-pct') === '% de uso' && campo().value === '95' && !vivos('Subir Trabalho').length)
  await liga('Troca automática')
  await clica('Menos'); await clica('Menos'); await clica('Mais')
  assert.equal(campo().value, '94')
  for (const [digitado, fica] of [['30', '50'], ['100', '100'], ['', '100'], ['abc', '100'], ['99', '99']]) {
    await act(async () => campo().focus()); await digita(N, digitado); await act(async () => campo().blur())
    assert.equal(campo().value, fica, digitado)
  }
  await clica('Minha ordem'); await clica('Subir Trabalho'); await marca('Casa'); await clica('Voltar', 1)
  assert.deepEqual(m.pedidos, [])  // nada vale antes de Salvar
  await clica('Salvar')
  assert.deepEqual(m.pedidos, [['/auto', { provider: CLAUDE, on: true, limit: 99, back: true, order: ['t', 'p', 'c'], skip: ['c'] }]])
  assert.equal(rodape(), 'Troca automática salva.')
  await clica('Troca automática, Claude: Automática em 99% de uso')
  assert.ok(vivos('Subir pessoal@falso.test').length && !vivos('Subir Trabalho').length)
  await m.fecha()
})

test('troca automática não é oferecida onde o provedor não informa limite', async () => {
  const e = base()
  e.providers[2].accounts.push(conta('y', 'Outra'))
  e.providers[2].change = { ...MUDA }
  const m = await monta(e)
  await clica('Ver todos')
  assert.ok(cartao('Outra') && !vivos('Troca automática, Grok: Desligada').length)
  await m.fecha()
})

test('troca automática: a recusa fica na página, e o interruptor antigo não aparece junto', async () => {
  const e = base()
  e.providers[0].change = { ...MUDA }
  const m = await monta(e, { responde: () => ({ ok: false, error: { key: 'busy' } }) })
  await clica('pessoal@falso.test')
  assert.equal(document.querySelector('main [role=switch]'), null)
  await clica('Voltar')
  await clica('Troca automática, Claude: Desligada'); await clica('Salvar')
  assert.ok(document.querySelector('main .tdc-page [role=alert]').textContent.includes('Outra troca está em andamento'))
  await m.fecha()
})

test('troca automática em Todos: cada Mac recebe os números das próprias contas', async () => {
  const f = frota()
  f.e.m.providers[0].change = { ...MUDA }
  f.e.x.providers[0].change = { ...MUDA, on: true, limit: 80 }
  const m = await f.abre()
  assert.ok(vivos('Troca automática, Claude: Desligada').length)  // só o Studio escolhido, e nele está desligada
  await clica('Todos'); await clica('Troca automática, Claude: Automática em 1 de 2 máquinas')
  assert.ok(em('main .tdc-page').includes('As máquinas estão diferentes'))
  await liga('Troca automática'); await marca('bia@falso.test'); await clica('Salvar'); await espera()
  const foi = Object.fromEntries(f.pedidos.filter(p => p[1] === '/auto').map(p => [p[0], p[2]]))
  assert.deepEqual(foi, {
    m: { provider: CLAUDE, on: true, limit: 95, back: false, order: [], skip: ['dir:8'] },
    x: { provider: CLAUDE, on: true, limit: 95, back: false, order: [], skip: ['dir:1'] }
  })
  await m.fecha(); solta()
})

test('o que foi trocado sozinho é avisado uma vez, e notícia velha não', async () => {
  const e = base(), agora = Date.now() / 1000
  const de = { id: 'p', name: 'x' }, para = { id: 't', name: 'x' }
  e.mudou = [{ provider: CLAUDE, at: agora - 60, from: de, to: para, renewed: false, back: null }]
  let m = await monta(e)
  const ditos = () => sdk.avisos.filter(a => String(a.id).endsWith('-auto')).map(a => a.message)
  assert.deepEqual(ditos(), ['Claude: troquei sozinho de pessoal@falso.test para Trabalho.'])
  const { guardado } = m
  await m.fecha()
  m = await monta(e, { guardado })
  assert.deepEqual(ditos(), [])
  await m.fecha()
  e.mudou = [{ provider: CLAUDE, at: agora - 30, from: para, to: null, renewed: false, back: daqui(5) }]
  m = await monta(e, { guardado })
  assert.ok(ditos()[0].startsWith('Claude: Trabalho chegou ao percentual e nenhuma outra conta tem folga. A primeira volta '), ditos()[0])
  await m.fecha()
  e.mudou = [{ provider: CLAUDE, at: agora - 90000, from: de, to: para, renewed: false, back: null }]
  m = await monta(e)
  assert.deepEqual(ditos(), [])
  await m.fecha()
})

test('o aviso de 75/90% respeita a troca do próprio Hermes', async () => {
  const e = base()
  e.providers[0].auto = true
  const m = await monta(e, { leituras: { ...LEITURAS, p: [{ label: 'Current week', used: 91, resets: daqui(84) }] } })
  await act(async () => sdk.avisos[0].action.onClick()); await espera()
  assert.deepEqual(m.pedidos, [['/use', { provider: CLAUDE, account: 't', auto: true }]])
  await m.fecha()
})

test('troca automática parada e arquivo estragado são ditos na tela', async () => {
  const e = base()
  e.mudou = [{ provider: CLAUDE, at: Date.now() / 1000 - 60, failed: 'AttributeError' }]
  e.damaged = true
  const m = await monta(e)
  const dito = sdk.avisos.find(a => String(a.id).endsWith('-auto'))
  assert.ok(dito.kind === 'warning' && dito.message.startsWith('Claude: a troca automática não está funcionando'))
  assert.ok(rodape().includes('Um arquivo com suas escolhas se estragou'))
  await m.fecha()
})
