/**
 * Accounts: the limit in use on the status bar, a summary on hover, and a panel to change account on any machine.
 * It only shows what the plugin's own routes answer; no credential passes through here.
 */
import {
  Input,
  Popover,
  PopoverContent,
  PopoverTrigger,
  STATUSBAR_AREAS,
  SegmentedControl,
  Skeleton,
  Switch,
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
  atom,
  host,
  openExternalLink,
  useQuery,
  useQueryClient,
  useValue
} from '@hermes/plugin-sdk'
import { jsx, jsxs } from 'react/jsx-runtime'
import { useEffect, useState } from 'react'

const ID = 'hermes-switchboard'
// Every reading is kept by machine: '' is the one this window talks to.
const stateOf = at => [ID, 'state', at ? at.id : '']
const limitsAt = at => [ID, 'limits', at ? at.id : '']
const HOUR = 3600
const WARN = 75
const STOP = 90

/* ---------- words ---------- */

export const WORDS = {
  en: {
    accounts: 'Accounts', used: 'Used', left: 'Left', refresh: 'Refresh', settings: 'Settings', back: 'Back',
    inUse: 'In use', signedOut: 'Signed out', locked: 'Keychain locked', lockedOn: l => `Keychain locked: ${l}. Change it in the Hermes app open on that Mac.`, add: 'Add account', addTo: p => `Add ${p} account`, details: 'Details',
    spare: 'spare', account: n => `Account ${n}`, session: 'Session', week: 'Week', primary: 'Primary limit', noAnswer: 'Accounts: no answer',
    noReading: 'No limit reading now.', reading: 'Reading the limits', hover: 'Click to change account.',
    some: (n, t) => `In ${n} of ${t} profiles`, only: p => `Signed in only in the ${p} profile`,
    cancel: 'Cancel', wait: 'One moment', retry: 'Try again', undo: 'Undo',
    auto: 'Change by itself at the limit', autoOn: 'At the limit, Hermes moves to the next account.',
    autoOff: 'At the limit, Hermes stops and waits for you.',
    chg: 'Automatic change', chgOf: p => `Automatic change, ${p}`, chgOn: n => `Automatic at ${n}% used`, chgSome: (n, t) => `Automatic on ${n} of ${t}`, chgOff: 'Off',
    chgAt: 'Change at', chgUse: '% used', chgLess: 'Less', chgMore: 'More', chgNext: 'Next account', chgSoon: 'Renews first', chgMine: 'My order',
    chgBack: 'When an earlier one renews', chgStay: 'Stay', chgReturn: 'Go back', chgWho: 'Accounts it can use',
    chgUp: n => `Move ${n} up`, chgNow: 'in use', chgSaved: 'Automatic change saved.', chgMixed: 'The machines are set differently. Saving makes them equal.',
    chgOld: l => `Update the plugin to use this on: ${l}.`,
    chgDid: (p, a, b) => `${p}: changed by itself from ${a} to ${b}.`, chgDidBack: (p, a, b) => `${p}: ${b} renewed and is in use again, in place of ${a}.`,
    chgNone: (p, a, b) => `${p}: ${a} reached the percentage and no other account has room${b ? `. The first is back ${b}` : ''}.`,
    save: 'Save', rename: n => `Rename ${n}`, name: 'Account name', rest: 'Rest until it renews', wake: 'Bring back',
    resting: w => `Resting, back ${w}`, ready: 'Ready to use',
    spend: 'Use by profile, 7 days', noSpend: 'No use in the last 7 days.', tokens: n => `${n} tokens`,
    machine: 'Machine', thisOne: 'This device', all: 'All', every: 'On all', where: 'On which machine?',
    useOn: n => `Use on ${n}`, useHere: 'Use here', useAll: 'Use on all', use: 'Use',
    enterOn: n => `Sign in on ${n}`, enterHere: 'Sign in',
    nowUse: (l, n, a) => `${l} now ${n > 1 ? 'use' : 'uses'} ${a}.`, nowOn: a => `${a} is in use.`, undone: 'Undone.',
    missing: l => `Still to sign in: ${l}.`, noReply: l => `No answer from ${l}.`,
    also: l => `Also connected: ${l}`, fewer: 'Show less',
    stopped: 'Stopped', stoppedWho: l => `Stopped: ${l}`,
    stoppedAt: (m, who, p, b) => `${[m, who].filter(Boolean).join(': ')} stopped on ${p}${b ? `, back ${b}` : ''}`, alerts: 'Stopped now',
    byProfile: 'Show use by profile', byProfileWhy: 'Reads how many tokens each profile of this Hermes spent in 7 days.',
    chgFailed: p => `${p}: the automatic change is not working now. Change by hand, or see the Hermes log.`,
    damaged: 'A file with your choices is damaged, so names or the automatic change may be missing. The next save sets it aside and starts a new one.',
    hide: 'Hide e-mails', hideWhy: 'For screenshots and screen sharing.',
    warn: 'Warn near the limit', warnWhy: 'At 75%, at 90% and when a profile runs out, with a button to change.', language: 'Language', auto_: 'Auto',
    inUseAll: t => (t > 1 ? `In use in ${t} profiles` : 'In use'),
    leftOf: { session: 'left this session', week: 'left this week', other: n => `left, ${n}` },
    usedOf: { session: 'used this session', week: 'used', other: n => `used, ${n}` },
    show: 'Show', profiles: n => (n === 1 ? '1 profile' : `${n} profiles`), silent: 'No answer',
    backOn: w => `back ${w}`, blind: 'Could not check whether a profile is without quota.',
    signTitle: (p, m) => (m ? `${p} account on ${m}` : `${p} account`), signAs: a => `Sign in as ${a}.`,
    page: 'Open the page, sign in and type this code there:', pageBack: 'Open the page and sign in. It gives you a code: paste it here.',
    code: 'Code from the page', confirm: 'Confirm', checking: 'Checking the code.', open: 'Open page', opening: 'Opening the sign-in.',
    joined: 'The account joined. It is used when you choose it.', backIn: a => `Signed in as ${a}. Profiles on this account go on with it.`, undoneOn: l => `Undone: ${l}.`,
    now: 'now', inMin: n => `in ${n} min`, inHour: (h, m) => `in ${h}h${m}`, renews: w => `renews ${w}`,
    gone: w => `Used up. Back ${w}.`, unused: w => `Not used yet. Renews ${w}.`, lasts: w => `Lasts until it renews, ${w}.`,
    ends: w => `At this pace it ends ${w}.`, renewsS: w => `Renews ${w}.`,
    stuckBar: n => (n === 1 ? '1 profile without quota' : `${n} profiles without quota`),
    stuckTitle: (n, p, s) => (n === 1 ? `${p} is without quota on ${s}` : `${n} profiles are without quota on ${s}`),
    stuckWhy: (n, who, a) => (n === 1 ? `The ${who} profile uses ${a}, which reached its limit.` : `${who} use ${a}, which reached its limit.`),
    stuckBack: w => `Back ${w}.`, stuckNone: 'No other account signed in there has quota now.',
    plus: (l, n) => `${l} and ${n} more`, both: (l, z) => `${l} and ${z}`, seeAll: 'See all', see: 'See',
    warnTitle: (p, n) => `${p}: ${n}% used`, warnText: (a, w) => `${a}, ${w}.`, useName: a => `Use ${a}`,
    changed: a => `${a} is in use.`, reopen: 'Open chats may stay on the old account.', apart: l => `Not changed, they have a login of their own: ${l}.`,
    err: {
      busy: () => 'Another change is running. Try again in a moment.',
      account_gone: () => 'That account is no longer in Hermes.',
      own_login: () => 'Only one profile is signed in to that account, so the others cannot use it.',
      keychain_locked: () => 'The Hermes that answers for that Mac cannot reach its Keychain, where Claude keeps the login. Do it in the Hermes app open on that Mac.',
      bad_percent: () => 'Choose from 50% to 100%.',
      signed_out: () => 'That account is signed out. Sign in again before using it.',
      not_confirmed: e => `Nothing changed. These profiles would use another account: ${e.profiles}.`,
      switch_failed: e => `The change failed (${e.cause}) and every profile is back on the account it had.`,
      recover_failed: e => `An interrupted change could not be undone yet in: ${e.profiles}. Open this again.`,
      recovered: () => 'An interrupted change was undone. Every profile is on the account it had before.',
      config_unreadable: e => `Nothing changed. The config.yaml of ${e.profiles} cannot be read.`,
      rest_in_use: () => 'The account in use cannot rest. Change to another one first.',
      rest_past: () => 'Choose a time ahead.',
      recover_lost: () => 'An interrupted change could not be undone: its record is damaged. Check which account each profile uses and choose one.',
      sign_in_open: () => 'A sign-in is already open. Finish or cancel it first.',
      no_sign_in_here: () => 'This subscription is not added from here.',
      sign_in_failed: () => 'The sign-in did not finish. Try again.',
      not_sure: () => 'The sign-in ended, but Claude Code did not say which account it is. It was kept: open this again to check.',
      other_hermes: () => 'This plugin does not work with the version of Hermes on that machine. Update both.',
      no_plugin: () => 'The Hermes on that machine does not have this plugin, or has an older version. Install or update it there.',
      offline: () => 'No answer from that machine. Check that Hermes is open there.',
      sign_in_closed: () => 'That sign-in is over. Start it again.',
      bad_code: () => 'That is not a code. Copy it whole from the page.',
      code_refused: () => 'Claude did not accept that code. Start again and copy the new one.',
      already_here: () => 'That account is already on this machine. Sign in to the other one on the page.',
      other_account: () => 'You signed in to another account, so it was signed out again. Sign in to the account of this card.',
      other_stays: () => 'You signed in to another account and it could not be signed out. Profiles on this card now use it: choose another account.',
      still_in: () => 'That account is already signed in on this machine.',
      moved: () => 'The account changed after that, so it was not undone.',
      no_plan: () => 'The sign-in ended without a Claude subscription. Try again.',
      no_claude: () => 'Claude Code was not found on that machine. Install it there first.',
      unexpected: e => `Unexpected failure (${e.cause}). Check which account is in use.`
    }
  },
  pt: {
    accounts: 'Contas', used: 'Usado', left: 'Falta', refresh: 'Atualizar', settings: 'Ajustes', back: 'Voltar',
    inUse: 'Em uso', signedOut: 'Deslogada', locked: 'Chaves trancadas', lockedOn: l => `Chaves trancadas: ${l}. Troque pelo app do Hermes aberto nesse Mac.`, add: 'Adicionar conta', addTo: p => `Adicionar conta ${p}`, details: 'Detalhes',
    spare: 'reserva', account: n => `Conta ${n}`, session: 'Sessão', week: 'Semana', primary: 'Limite principal', noAnswer: 'Contas: sem resposta',
    noReading: 'Sem leitura de limite agora.', reading: 'Lendo os limites', hover: 'Clique para trocar de conta.',
    some: (n, t) => `Em ${n} de ${t} perfis`, only: p => `Logada só no perfil ${p}`,
    cancel: 'Cancelar', wait: 'Aguarde', retry: 'Tentar de novo', undo: 'Desfazer',
    auto: 'Trocar sozinho no limite', autoOn: 'No limite, o Hermes passa para a próxima conta.',
    autoOff: 'No limite, o Hermes para e espera você.',
    chg: 'Troca automática', chgOf: p => `Troca automática, ${p}`, chgOn: n => `Automática em ${n}% de uso`, chgSome: (n, t) => `Automática em ${n} de ${t} máquinas`, chgOff: 'Desligada',
    chgAt: 'Trocar com', chgUse: '% de uso', chgLess: 'Menos', chgMore: 'Mais', chgNext: 'Próxima conta', chgSoon: 'Renova antes', chgMine: 'Minha ordem',
    chgBack: 'Quando uma conta da frente renovar', chgStay: 'Ficar', chgReturn: 'Voltar', chgWho: 'Contas que ela pode usar',
    chgUp: n => `Subir ${n}`, chgNow: 'em uso', chgSaved: 'Troca automática salva.', chgMixed: 'As máquinas estão diferentes. Salvar iguala todas.',
    chgOld: l => `Atualize o plugin para usar isto em: ${l}.`,
    chgDid: (p, a, b) => `${p}: troquei sozinho de ${a} para ${b}.`, chgDidBack: (p, a, b) => `${p}: ${b} renovou e voltou a ser usada, no lugar de ${a}.`,
    chgNone: (p, a, b) => `${p}: ${a} chegou ao percentual e nenhuma outra conta tem folga${b ? `. A primeira volta ${b}` : ''}.`,
    save: 'Salvar', rename: n => `Renomear ${n}`, name: 'Nome da conta', rest: 'Descansar até renovar', wake: 'Tirar do descanso',
    resting: w => `Em descanso, volta ${w}`, ready: 'Pronta para usar',
    spend: 'Uso por perfil, 7 dias', noSpend: 'Sem uso nos últimos 7 dias.', tokens: n => `${n} tokens`,
    machine: 'Máquina', thisOne: 'Este computador', all: 'Todos', every: 'Em todos', where: 'Em qual máquina?',
    useOn: n => `Usar no ${n}`, useHere: 'Usar aqui', useAll: 'Usar em todos', use: 'Usar',
    enterOn: n => `Entrar no ${n}`, enterHere: 'Entrar',
    nowUse: (l, n, a) => `${l} agora ${n > 1 ? 'usam' : 'usa'} ${a}.`, nowOn: a => `${a} está em uso.`, undone: 'Desfeito.',
    missing: l => `Falta entrar: ${l}.`, noReply: l => `Sem resposta: ${l}.`,
    also: l => `Também conectados: ${l}`, fewer: 'Mostrar menos',
    stopped: 'Parado', stoppedWho: l => `Parados: ${l}`,
    stoppedAt: (m, who, p, b) => `${[m, who].filter(Boolean).join(': ')} sem limite no ${p}${b ? `, volta ${b}` : ''}`, alerts: 'Parados agora',
    byProfile: 'Mostrar uso por perfil', byProfileWhy: 'Lê quantos tokens cada perfil deste Hermes gastou em 7 dias.',
    chgFailed: p => `${p}: a troca automática não está funcionando agora. Troque à mão ou veja o registro do Hermes.`,
    damaged: 'Um arquivo com suas escolhas se estragou, então nomes ou a troca automática podem ter sumido. O próximo salvamento guarda o estragado e começa outro.',
    hide: 'Esconder e-mails', hideWhy: 'Para prints e tela compartilhada.',
    warn: 'Avisar perto do limite', warnWhy: 'Em 75%, em 90% e quando um perfil fica sem limite, com botão para trocar.', language: 'Idioma', auto_: 'Auto',
    inUseAll: t => (t > 1 ? `Em uso em ${t} perfis` : 'Em uso'),
    leftOf: { session: 'da sessão', week: 'da semana', other: n => `restam, ${n}` },
    usedOf: { session: 'usados na sessão', week: 'usados', other: n => `usados, ${n}` },
    show: 'Mostrar', profiles: n => (n === 1 ? '1 perfil' : `${n} perfis`), silent: 'Sem resposta',
    backOn: w => `volta ${w}`, blind: 'Não deu para conferir se algum perfil está sem limite.',
    signTitle: (p, m) => (m ? `Conta ${p} no ${m}` : `Conta ${p}`), signAs: a => `Entre como ${a}.`,
    page: 'Abra a página, entre na conta e digite lá este código:', pageBack: 'Abra a página e entre na conta. Ela mostra um código: cole aqui.',
    code: 'Código da página', confirm: 'Confirmar', checking: 'Conferindo o código.', open: 'Abrir página', opening: 'Abrindo o login.',
    joined: 'A conta entrou. Ela só é usada quando você escolher.', backIn: a => `Entrou como ${a}. Os perfis desta conta seguem nela.`, undoneOn: l => `Desfeito: ${l}.`,
    now: 'agora', inMin: n => `em ${n} min`, inHour: (h, m) => `em ${h}h${m}`, renews: w => `renova ${w}`,
    gone: w => `Esgotou. Volta ${w}.`, unused: w => `Sem uso ainda. Renova ${w}.`, lasts: w => `Dá até renovar, ${w}.`,
    ends: w => `Nesse ritmo acaba ${w}.`, renewsS: w => `Renova ${w}.`,
    stuckBar: n => (n === 1 ? '1 perfil sem limite' : `${n} perfis sem limite`),
    stuckTitle: (n, p, s) => (n === 1 ? `${p} está sem limite no ${s}` : `${n} perfis estão sem limite no ${s}`),
    stuckWhy: (n, who, a) => (n === 1 ? `O perfil ${who} usa a conta ${a}, que esgotou.` : `${who} usam a conta ${a}, que esgotou.`),
    stuckBack: w => `Ela volta ${w}.`, stuckNone: 'Nenhuma outra conta logada ali tem limite agora.',
    plus: (l, n) => `${l} e mais ${n}`, both: (l, z) => `${l} e ${z}`, seeAll: 'Ver todos', see: 'Ver',
    warnTitle: (p, n) => `${p}: ${n}% usado`, warnText: (a, w) => `${a}, ${w}.`, useName: a => `Usar ${a}`,
    changed: a => `${a} está em uso.`, reopen: 'Conversas abertas podem seguir na conta antiga.', apart: l => `Não mudaram, têm login próprio: ${l}.`,
    err: {
      busy: () => 'Outra troca está em andamento. Tente daqui a pouco.',
      account_gone: () => 'Essa conta não está mais no Hermes.',
      own_login: () => 'Só um perfil está logado nessa conta, então os outros não podem usá-la.',
      keychain_locked: () => 'O Hermes que responde por esse Mac não alcança as Chaves, onde o Claude guarda o login. Faça isso no app do Hermes aberto nesse Mac.',
      bad_percent: () => 'Escolha de 50% a 100%.',
      signed_out: () => 'Essa conta está deslogada. Entre nela de novo antes de usar.',
      not_confirmed: e => `Nada mudou. Estes perfis usariam outra conta: ${e.profiles}.`,
      switch_failed: e => `A troca falhou (${e.cause}) e todos os perfis voltaram à conta anterior.`,
      recover_failed: e => `Uma troca interrompida ainda não foi desfeita em: ${e.profiles}. Abra aqui de novo.`,
      recovered: () => 'Uma troca interrompida foi desfeita. Todos os perfis estão na conta de antes.',
      config_unreadable: e => `Nada mudou. O config.yaml de ${e.profiles} está ilegível.`,
      rest_in_use: () => 'A conta em uso não pode descansar. Troque para outra antes.',
      rest_past: () => 'Escolha um horário à frente.',
      recover_lost: () => 'Uma troca interrompida não pôde ser desfeita: o registro dela se estragou. Confira as contas e escolha uma.',
      sign_in_open: () => 'Já há um login aberto. Termine ou cancele esse primeiro.',
      no_sign_in_here: () => 'Essa assinatura não entra por aqui.',
      sign_in_failed: () => 'O login não terminou. Tente de novo.',
      not_sure: () => 'O login terminou, mas o Claude Code não disse de qual conta é. Ele foi mantido: abra aqui de novo para conferir.',
      other_hermes: () => 'Este plugin não funciona com a versão do Hermes dessa máquina. Atualize os dois.',
      no_plugin: () => 'O Hermes dessa máquina não tem este plugin, ou tem uma versão antiga. Instale ou atualize por lá.',
      offline: () => 'Essa máquina não respondeu. Confira se o Hermes está aberto nela.',
      sign_in_closed: () => 'Esse login já terminou. Comece de novo.',
      bad_code: () => 'Isso não é um código. Copie inteiro da página.',
      code_refused: () => 'O Claude não aceitou esse código. Comece de novo e copie o novo.',
      already_here: () => 'Essa conta já está nesta máquina. Entre na outra conta lá na página.',
      other_account: () => 'Você entrou em outra conta, então ela foi desconectada. Entre na conta deste cartão.',
      other_stays: () => 'Você entrou em outra conta e não deu para desconectar. Os perfis deste cartão agora usam essa outra: escolha outra conta.',
      still_in: () => 'Essa conta já está logada nesta máquina.',
      moved: () => 'A conta mudou depois disso, então não foi desfeito.',
      no_plan: () => 'O login terminou sem uma assinatura do Claude. Tente de novo.',
      no_claude: () => 'O Claude Code não foi encontrado nessa máquina. Instale por lá antes.',
      unexpected: e => `Falha inesperada (${e.cause}). Confira qual conta está em uso.`
    }
  }
}

/* ---------- choices, kept on this computer ---------- */

const DEFAULTS = { show: 'used', primary: 'session', hide: false, warn: true, byProfile: false, language: 'auto' }
const $prefs = atom(DEFAULTS)
let rest = null
let storage = null

function choose(change) {
  $prefs.set({ ...$prefs.get(), ...change })
  if (storage) storage.set('prefs', $prefs.get())
}

export function pickLanguage(choice, system) {
  if (choice === 'en' || choice === 'pt') return choice
  return /^pt\b/i.test(system || '') ? 'pt' : 'en'
}
const language = prefs => pickLanguage(prefs.language, globalThis.navigator && navigator.language)

/** Preferences plus the words of the chosen language. */
function useView() {
  const prefs = useValue($prefs)
  const lang = language(prefs)
  return { ...prefs, lang, w: WORDS[lang] }
}

class Failure extends Error {
  constructor(error) {
    super((error && error.key) || 'unexpected')
    this.error = error || { key: 'unexpected', cause: '?' }
  }
}
const say = (e, w) => {
  const error = e instanceof Failure ? e.error : e && e.key ? e : { key: 'unexpected', cause: (e && e.name) || '?' }
  return (w.err[error.key] || w.err.unexpected)({ cause: error.key, ...error })
}

async function call(at, path, body) {
  const wait = body === undefined ? 120000 : 180000
  const r = at ? await far(at, path, body, wait) : await rest(path, body === undefined ? { timeoutMs: wait } : { method: 'POST', body, timeoutMs: wait })
  if (!r || !r.ok) throw new Failure(r && r.error)
  return r
}

/** Another machine of the app's own list, through the connection Hermes already keeps to it. */
async function far(at, path, body, wait) {
  try {
    return await host.requestProfile(at.route, `plugin.${ID}.call`, { path, ...(body === undefined ? {} : { body }) }, wait, { spawnPriority: 'foreground' })
  } catch (e) {
    const missing = (e && e.code === -32601) || /method not found|unknown method/i.test(String(e && e.message))
    throw new Failure({ key: missing ? 'no_plugin' : 'offline', machine: at.id })
  }
}

/* ---------- numbers and words ---------- */

export function when(seconds, view, now = Date.now()) {
  if (!seconds) return ''
  const { w, lang } = view
  const min = Math.round((seconds * 1000 - now) / 60000)
  if (min <= 0) return w.now
  if (min < 60) return w.inMin(min)
  if (min < 720) return w.inHour(Math.floor(min / 60), String(min % 60).padStart(2, '0'))
  const far = min > 6 * 1440
  return new Date(seconds * 1000)
    .toLocaleString(lang === 'pt' ? 'pt-BR' : 'en-GB', { ...(far ? { day: 'numeric', month: 'short' } : { weekday: 'short' }), hour: '2-digit', minute: '2-digit' })
    .replace(/\.,|,|\./g, '')
}

/** "Current week" is the week; "Fable week" is Fable. An unknown name stays as it came. */
const isSession = label => /session|5.?h/i.test(label)
const isWeek = label => /^(current week|weekly|week|7.?d.*)$/i.test(label)
export function windowName(label, w) {
  if (isSession(label)) return w.session
  if (isWeek(label)) return w.week
  const model = /^(.+?)\s+(week|weekly)$/i.exec(label)
  return model ? model[1] : label
}

const measure = x => (typeof x.used === 'number' ? Math.max(0, Math.min(100, x.used)) : null)
/** Used and left always add up to 100. The colour always follows what was used. */
export const shown = (used, show) => (show === 'left' ? 100 - Math.round(used) : Math.round(used))
const tone = used => (used === null ? '' : used >= STOP ? ' tdc-stop' : used >= WARN ? ' tdc-warn' : '')

/** The window closest to its end: it is the one that stops the work, so the warnings follow it. */
export function tightest(windows) {
  return (windows || []).filter(x => measure(x) !== null).sort((a, b) => measure(b) - measure(a))[0] || null
}

const period = x => (/session|5.?h/i.test(x.label) ? 5 * HOUR : /week|7.?d/i.test(x.label) ? 168 * HOUR : 0)

/** How much of the window's time has passed, 0 to 100, or null when its length is unknown. */
export function elapsed(x, now = Date.now()) {
  const long = period(x)
  if (!long || !x.resets) return null
  return Math.max(0, Math.min(100, 100 - ((x.resets - now / 1000) / long) * 100))
}

/** When it ends at this pace, 0 when it lasts until it renews, null too early in the window to speak of a pace. */
function runsOut(x, now) {
  const gone = elapsed(x, now)
  if (gone === null || gone < 5) return null
  const end = now / 1000 + ((100 - measure(x)) / measure(x)) * (gone / 100) * period(x)
  return end < x.resets ? end : 0
}

/** One sentence: does it last until it renews? */
export function pace(x, view, short, now = Date.now()) {
  const { w } = view
  const used = measure(x)
  const back = when(x.resets, view, now)
  if (used === null || !x.resets) return x.detail || ''
  if (used >= 100) return w.gone(back)
  if (used < 1) return w.unused(back)
  const end = runsOut(x, now)
  if (end === null) return w.renewsS(back)
  return end ? `${w.ends(when(end, view, now))}${short ? '' : ` ${w.renewsS(back)}`}` : w.lasts(back)
}

/** Display preference only. Warnings still follow the tightest limit. */
export function headline(windows, primary = 'session') {
  const all = (windows || []).filter(x => measure(x) !== null)
  const session = all.find(x => x.scope !== 'model' && isSession(x.label))
  const week = all.find(x => x.scope !== 'model' && isWeek(x.label))
  return (primary === 'week' ? week || session : session || week) || tightest(all)
}

export function mask(text) {
  return String(text).replace(/([^\s@])[^\s@]*@[^\s@]+/g, '$1•••')
}

/** What to call an account on screen; without a name, its place in the list. */
function called(block, a, view) {
  const name = a.name || view.w.account(block.accounts.indexOf(a) + 1)
  return view.hide ? mask(name) : name
}

const short = n => (n >= 1e9 ? `${(n / 1e9).toFixed(1)}B` : n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1e3 ? `${Math.round(n / 1e3)}k` : String(n))
export const inUse = block => ((block && block.accounts) || []).find(a => a.in_use) || null

/* ---------- data ---------- */

const $here = (host.state && host.state.connectionId) || atom(null)

/** The machines this app is connected to, or none when there is only one. Each keeps its own logins and profiles. */
function useMachines() {
  const here = useValue($here) || 'local'
  const r = useQuery({
    queryKey: [ID, 'machines'], retry: false, staleTime: 30000,
    enabled: [host.connections, host.profileRoutes, host.requestProfile].every(f => typeof f === 'function'),
    queryFn: async () => {
      const [list, routes] = await Promise.all([host.connections(), host.profileRoutes()])
      return list.map(c => {
        const mine = routes.filter(x => x.connectionId === c.id)
        return { id: c.id, kind: c.kind, label: c.label, route: mine.find(x => x.targetProfile === 'default') || mine[0] }
      })
    }
  })
  const list = (r.data || []).filter(m => m.id === here || m.route)
  if (list.length < 2 || !list.some(m => m.id === here)) return []
  return list.map(m => ({ ...m, here: m.id === here, name: machineName(m.label || m.id) }))
}

/** What each machine said its name was, so the tab does not change its text every time the wallet opens. */
const ownNames = {}
const plain = t => t.toLowerCase().replace(/[^a-z0-9]/g, '')

/** This device goes by its own name. Another one keeps the name the user gave it in the app. */
export function machineTitle(m, own, w) {
  if (m.kind === 'local') return own || w.thisOne
  return own && (m.name !== m.label || plain(own) === plain(m.name)) ? own : m.name
}

/** "mac-studio.example.ts.net:9444" is mac-studio. A name the user gave, or a bare address, stays whole. */
export const machineName = label => (/^[a-z][\w-]*(\.[\w-]+)+(:\d+)?$/i.test(label) ? label.split('.')[0] : label)

/** "MacBook Sala" is Sala and "mac-studio" is Studio, so a button can say where it acts. Two that would look alike stay whole. */
export function shortNames(names) {
  const cut = names.map(n => n.replace(/^mac(book)?[\s-]+(?=\S)/i, '').replace(/^[a-z]/, c => c.toUpperCase()))
  return names.map((n, i) => (cut.filter(c => c.toLowerCase() === cut[i].toLowerCase()).length > 1 ? n : cut[i]))
}

const GOING = ['opening', 'waiting', 'checking']
const going = data => !!data && !!data.sign_in && GOING.includes(data.sign_in.phase)

function useAccounts(at = null) {
  return useQuery({
    queryKey: stateOf(at),
    queryFn: async () => {
      const r = await call(at, '/state')
      return { ...r, providers: r.providers.map(b => ({ ...b, at })) }
    },
    retry: false,
    refetchInterval: q => {
      return going(q.state.data) ? 1500 : 60000
    }
  })
}

/** Profiles whose default account has nothing left. Under the state's key, so a change of account asks again. */
const stuckOf = at => [...stateOf(at), 'stuck']
const useWatch = at => useQuery({ queryKey: stuckOf(at), queryFn: () => call(at, '/stuck'), retry: false, staleTime: 30000, refetchInterval: 60000 })
const matched = (raw, blocks) => raw.map(s => {
  const block = blocks.find(b => b.id === s.provider)
  const of = id => (block && block.accounts.find(a => a.id === id)) || null
  return { ...s, block, a: of(s.account), go: of(s.go) }
}).filter(s => s.a)

function useStuck(q) {
  const r = useWatch(null)
  const raw = (r.data && r.data.stuck) || []
  const list = matched(raw, (q.data && q.data.providers) || [])
  // Without the accounts there is no name and no way out to offer, but who stopped is still known.
  const names = [...new Set((q.data ? list : raw).flatMap(s => s.profiles))]
  return { waiting: r.isPending, blind: r.isError && !r.data, list, names }
}

function people(names, w) {
  if (names.length > 4) return w.plus(names.slice(0, 3).join(', '), names.length - 3)
  return names.length > 1 ? w.both(names.slice(0, -1).join(', '), names.at(-1)) : names[0]
}
const stuckText = (s, view) => [
  view.w.stuckWhy(s.profiles.length, people(s.profiles, view.w), called(s.block, s.a, view)),
  s.back && view.w.stuckBack(when(s.back, view)),
  !s.go && view.w.stuckNone
].filter(Boolean).join(' ')

/** The way out: every profile on the account with most room. Says who could not follow. */
async function leave(qc, s, view) {
  const r = await change(qc, s.block, s.go, s.block.auto)
  const left = r.apart && r.apart.length ? ` ${view.w.apart(r.apart.join(', '))}` : ''
  host.notify({ id: `${ID}-${s.block.id}`, kind: left ? 'warning' : 'success', message: view.w.changed(called(s.block, s.go, view)) + (s.block.live ? '' : ` ${view.w.reopen}`) + left })
}

const limitsOf = ({ id: provider, at = null }, account) => ({
  queryKey: [...limitsAt(at), provider, account],
  queryFn: () => call(at, `/limits?provider=${encodeURIComponent(provider)}&account=${encodeURIComponent(account)}`),
  staleTime: 60000,
  refetchInterval: 120000,
  retry: false
})
const useLimits = (block, account, on = true) => useQuery({ ...limitsOf(block, account), enabled: on })

/** Is every profile that can follow a change on this account? */
const whole = (block, a) => !!a && a.profiles + block.accounts.filter(x => x.only && x !== a).reduce((n, x) => n + x.profiles, 0) >= block.total

async function change(qc, block, a, auto = false) {
  try {
    return await call(block.at, '/use', { provider: block.id, account: a.id, auto })
  } finally {
    await qc.invalidateQueries({ queryKey: stateOf(block.at) })
  }
}

/* ---------- drawing ---------- */

const CSS = `
.tdc{--tdc-ink:var(--ui-text-primary);--tdc-soft:var(--ui-text-secondary);--tdc-fill:var(--tdc-ink);--tdc-num:var(--tdc-ink);--tdc-rail:color-mix(in srgb,var(--foreground) 16%,transparent);
 color:var(--tdc-ink);font-size:13px;line-height:1.4;text-align:start}
.tdc .tdc-warn{--tdc-fill:var(--ui-orange);--tdc-num:color-mix(in srgb,var(--ui-orange) 82%,var(--foreground))}
.tdc .tdc-stop{--tdc-fill:var(--ui-red);--tdc-num:color-mix(in srgb,var(--ui-red) 84%,var(--foreground))}
.tdc-lit{--tdc-ink:var(--background);--tdc-soft:color-mix(in srgb,var(--background) 74%,var(--foreground));--tdc-rail:color-mix(in srgb,var(--background) 18%,transparent)}
.tdc.tdc-lit .tdc-warn{--tdc-fill:color-mix(in srgb,var(--ui-orange) 72%,var(--background));--tdc-num:var(--tdc-fill)}
.tdc.tdc-lit .tdc-stop{--tdc-fill:color-mix(in srgb,var(--ui-red) 72%,var(--background));--tdc-num:var(--tdc-fill)}
.tdc-n{font-variant-numeric:tabular-nums;white-space:nowrap}
.tdc-cut{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tdc-soft{color:var(--tdc-soft);font-size:12px}
.tdc-err{color:color-mix(in srgb,var(--ui-red) 84%,var(--foreground));font-size:12px}
.tdc-rail{position:relative;height:10px;border-radius:5px;background:var(--tdc-rail);overflow:hidden}
.tdc-rail i{position:absolute;inset:0 auto 0 0;border-radius:5px;background:var(--tdc-fill);transition:width .45s cubic-bezier(.2,.8,.2,1)}
.tdc-thin{height:3px;border-radius:2px}.tdc-thin i{border-radius:2px}
.tdc-cells{display:grid;grid-template-columns:repeat(auto-fill,minmax(84px,1fr));gap:10px 16px}
.tdc-cell{--tdc-fill:var(--tdc-ink);--tdc-num:var(--tdc-ink);display:grid;grid-template-columns:minmax(0,1fr);gap:6px;font-size:12px}
.tdc-cell>span{display:flex;justify-content:space-between;gap:6px;color:var(--tdc-soft)}
.tdc-cell b{font-weight:600;color:var(--tdc-num)}
.tdc-line{display:flex;align-items:baseline;justify-content:space-between;gap:10px}
.tdc-line b{font-size:15px;font-weight:600;color:var(--tdc-num)}

.tdc-pop{--tdc-soft:color-mix(in srgb,var(--foreground) 66%,var(--ui-bg-elevated));--tdc-f1:color-mix(in srgb,var(--foreground) 5%,transparent);--tdc-f2:color-mix(in srgb,var(--foreground) 9%,transparent);--tdc-f3:color-mix(in srgb,var(--foreground) 15%,transparent);--tdc-rail:var(--tdc-f3);
 width:604px;max-width:calc(100vw - 24px);max-height:min(720px,84vh);display:flex;flex-direction:column;background:var(--ui-bg-elevated);line-height:16px}
.tdc-pop button{font:inherit;color:inherit;border:0;background:none;padding:0;cursor:pointer}
.tdc-pop button:disabled{opacity:.6;cursor:default}
.tdc-pop button:focus-visible{outline:2px solid var(--tdc-ink);outline-offset:2px}
.tdc-pop svg{display:block;flex:none}
.tdc-pop small{font-size:12px;line-height:16px;color:var(--tdc-soft)}
.tdc-pop h2,.tdc-pop h3{margin:0;font-size:15px;line-height:20px;font-weight:600}
.tdc-stage{position:relative;flex:1 1 auto;min-height:216px;display:flex;flex-direction:column}
.tdc-main{flex:1 1 auto;min-height:0;overflow:hidden auto;scrollbar-width:thin;scrollbar-color:var(--tdc-f3) transparent}
.tdc-page{position:absolute;inset:0;overflow:hidden auto;padding:12px 20px 16px;scrollbar-width:thin;scrollbar-color:var(--tdc-f3) transparent}
.tdc-page>.tdc-tit{height:36px;margin-bottom:8px}
.tdc-l{display:flex;align-items:center;justify-content:space-between;gap:8px;min-width:0}
.tdc-base{align-items:baseline}
.tdc-tit{display:flex;align-items:center;justify-content:space-between;gap:12px;height:32px}
.tdc-pop .tdc-ico{width:28px;height:28px;border-radius:8px;display:grid;place-items:center;color:var(--tdc-soft);flex:none}
.tdc-pop .tdc-ico:hover{background:var(--tdc-f2);color:var(--tdc-ink)}
.tdc-ico svg{width:16px;height:16px}
.tdc-pop .tdc-link{color:var(--tdc-soft);font-size:12px;height:28px;white-space:nowrap}
.tdc-pop .tdc-link:hover{color:var(--tdc-ink)}
.tdc-pop .tdc-use,.tdc-pop .tdc-go{height:28px;padding:0 12px;border-radius:14px;font-size:12px;font-weight:600;white-space:nowrap;flex:none;background:var(--tdc-f2);transition:background .15s}
.tdc-pop .tdc-use:hover{background:var(--tdc-f3)}
.tdc-pop .tdc-go{background:var(--foreground);color:var(--background)}
.tdc-pop .tdc-go:hover{background:color-mix(in srgb,var(--foreground) 88%,var(--background))}
.tdc-macs{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(112px,1fr);gap:8px;padding:12px 12px 8px;overflow:auto hidden;scrollbar-width:none}
.tdc-pop .tdc-mac{min-width:0;height:66px;border-radius:12px;background:var(--tdc-f1);display:grid;grid-template-columns:minmax(0,1fr);align-content:space-between;padding:10px 12px;text-align:start;transition:background .15s}
.tdc-pop .tdc-mac:hover{background:var(--tdc-f2)}
.tdc-mac svg{width:22px;height:22px;color:var(--tdc-soft);stroke-width:1.6}
.tdc-mac b{font-weight:600}
.tdc-pop .tdc-mac[aria-pressed=true]{background:var(--foreground);color:var(--background)}
.tdc-mac[aria-pressed=true] svg{color:inherit}
.tdc-pop .tdc-mac:focus-visible{outline-offset:-4px}
.tdc-mac em{font-style:normal;font-size:11px;line-height:18px;font-weight:600;padding:0 7px;border-radius:9px;background:var(--ui-red);color:#fff;white-space:nowrap}
.tdc-mac em.tdc-mute{background:none;color:inherit;opacity:.72;padding:0;font-weight:500}
.tdc-two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 12px;padding:4px 12px}
.tdc-two:first-child{padding-top:10px}
.tdc-two .tdc-tit{padding:0 2px 0 8px;gap:4px}
.tdc-two .tdc-tit h3{flex:1}
.tdc-pop .tdc-chg{display:flex;align-items:center;gap:5px;height:24px;padding:0 9px;border-radius:12px;font-size:12px;color:var(--tdc-soft);white-space:nowrap}
.tdc-chg svg{width:13px;height:13px}.tdc-pop .tdc-chg:hover{background:var(--tdc-f2);color:var(--tdc-ink)}
.tdc-pop .tdc-chg[aria-pressed=true]{background:var(--tdc-f2);color:var(--tdc-ink);font-weight:600}
.tdc-auto{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 28px}
.tdc-auto .tdc-set{padding:0;min-height:40px}.tdc-auto h4{margin:0;font-size:12px;font-weight:500;color:var(--tdc-soft);height:40px;display:flex;align-items:center}
.tdc-step{display:flex;align-items:center;gap:2px}.tdc-pct{display:flex;align-items:center;white-space:pre;height:26px;padding:0 7px;border-radius:6px;background:var(--tdc-f3);color:var(--tdc-ink);font-size:15px;font-weight:600;font-variant-numeric:tabular-nums}
.tdc-pct:focus-within{box-shadow:inset 0 0 0 1px var(--tdc-ink)}.tdc-pop .tdc-pct input{width:3ch;padding:0;border:0;background:none;color:inherit;font:inherit;text-align:right;outline:none}
.tdc-pick{display:grid;gap:6px;padding:4px 0 8px}.tdc-pick .tdc-modes{margin:0;width:fit-content}
.tdc-who1{display:flex;align-items:center;gap:8px;height:34px}
.tdc-who1 label{display:flex;align-items:center;gap:9px;flex:1;min-width:0}
.tdc-who1 input{accent-color:var(--foreground);width:15px;height:15px;margin:0;flex:none}
.tdc-who1 em{font-style:normal;width:14px;text-align:center;color:var(--tdc-soft);flex:none}
.tdc-off{opacity:.5}
.tdc-ct{box-sizing:border-box;border-radius:12px;padding:12px 12px 10px;display:grid;grid-template-columns:minmax(0,1fr);align-content:space-between;margin-bottom:8px;height:122px;background:var(--tdc-f1)}
.tdc-held{background:var(--tdc-f2);box-shadow:inset 0 0 0 1.5px color-mix(in srgb,var(--foreground) 55%,transparent)}
.tdc-dead{background:color-mix(in srgb,var(--ui-red) 12%,transparent);box-shadow:inset 0 0 0 1.5px var(--ui-red)}
.tdc-none{align-content:center;justify-items:center}
.tdc-pop .tdc-nm{display:flex;align-items:center;gap:2px;min-width:0;flex:0 1 auto;font-weight:600;border-radius:4px}
.tdc-nm svg{width:13px;height:13px;color:var(--tdc-soft);opacity:.7}
.tdc-nm:hover svg{color:var(--tdc-ink);opacity:1}
.tdc-who{display:flex;align-items:center;gap:2px;min-width:0;flex:0 1 auto}
.tdc-pop .tdc-who .tdc-ico,.tdc-pop .tdc-ren .tdc-ico{width:22px;height:22px;border-radius:6px}
.tdc-who .tdc-ico svg{width:13px;height:13px}
.tdc-ren{display:flex;align-items:center;gap:4px;height:22px;min-width:0}
.tdc-pop .tdc-ren input{flex:1;min-width:0;height:22px;box-sizing:border-box;padding:0 6px;border:0;border-radius:6px;background:var(--tdc-f3);color:var(--tdc-ink);font:inherit;outline:none;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--foreground) 40%,transparent)}
.tdc-l>small{flex:0 1 auto}.tdc-who+small{flex:none;max-width:45%}
.tdc-big{font-size:22px;line-height:26px;font-weight:600;letter-spacing:-.02em;color:var(--tdc-num)}
.tdc-pop .tdc-rail{height:6px;border-radius:3px}.tdc-pop .tdc-rail i{border-radius:3px}
.tdc-pop .tdc-low{height:28px;gap:5px}
.tdc-low .tdc-use,.tdc-low .tdc-go{padding:0 9px;max-width:62%;overflow:hidden;text-overflow:ellipsis}
.tdc-few{flex:1 1 0}
.tdc-few small{--tdc-num:var(--tdc-soft);letter-spacing:-.02em}.tdc-few small+small{margin-left:6px}
.tdc-few b{font-weight:inherit;color:var(--tdc-num)}
.tdc-few .tdc-warn b,.tdc-few .tdc-stop b{font-weight:600}
.tdc-pop small.tdc-err{color:color-mix(in srgb,var(--ui-red) 84%,var(--foreground))}
.tdc-on{display:flex;align-items:center;gap:5px;font-size:12px;font-weight:600;white-space:nowrap;flex:none}
.tdc-on svg{width:14px;height:14px;stroke-width:2.4}
.tdc-foot{min-height:46px;box-sizing:border-box;padding:6px 12px 6px 20px;display:flex;align-items:center;gap:4px;flex:none}
.tdc-msg{flex:1;min-width:0;color:var(--tdc-soft);font-size:12px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}
.tdc-bad{color:color-mix(in srgb,var(--ui-red) 84%,var(--foreground));font-weight:600}
.tdc-modes{display:flex;padding:2px;border-radius:14px;background:var(--tdc-f1);margin:0 4px;flex:none}
.tdc-pop .tdc-modes button{height:24px;padding:0 10px;border-radius:12px;font-size:12px;color:var(--tdc-soft)}
.tdc-pop .tdc-modes button[aria-pressed=true]{background:var(--tdc-f3);color:var(--tdc-ink);font-weight:600}
.tdc-ask{display:grid;grid-template-columns:minmax(0,1fr);gap:14px}
.tdc-ask>div:not([class]){display:flex;flex-wrap:nowrap;gap:8px;align-items:center}
.tdc-page .tdc-line small{flex:1;text-align:end}
.tdc-lim{display:grid;grid-template-columns:minmax(0,1fr);gap:8px}
.tdc-row{display:grid;grid-template-columns:104px 1fr 52px;gap:10px;align-items:center;font-size:12px;color:var(--tdc-soft)}
.tdc-row b{font-weight:600;text-align:right;color:var(--tdc-num)}
.tdc-set{display:flex;align-items:center;gap:12px;padding:9px 0}
.tdc-set>span{flex:1;display:grid;gap:2px}
.tdc-code{font-size:20px;line-height:28px;letter-spacing:2px;user-select:all;font-variant-numeric:tabular-nums}
.tdc-alarm{padding:12px 14px;border-radius:12px;display:grid;grid-template-columns:minmax(0,1fr);justify-items:start;overflow-wrap:anywhere;gap:9px;margin-bottom:8px;background:color-mix(in srgb,var(--ui-red) 12%,transparent);box-shadow:inset 0 0 0 1.5px var(--ui-red)}
.tdc-alarm strong{display:flex;gap:7px;align-items:center;font-weight:600;color:color-mix(in srgb,var(--ui-red) 84%,var(--foreground))}
.tdc-alarm svg{width:16px;height:16px}
@media (max-width:600px){.tdc-two{grid-template-columns:minmax(0,1fr)}}
.tdc-tip{display:grid;gap:14px;width:268px;max-width:100%;padding:6px 4px;font-weight:400}
.tdc-tip section{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;overflow-wrap:anywhere}
.tdc-tip .tdc-line strong{font-weight:600}
.tdc-tip .tdc-line span{flex:1}
.tdc-tip .tdc-rail:not(.tdc-thin){height:6px}
@media (prefers-reduced-motion:reduce){.tdc *{transition:none!important}}
`

// The bar is 20px high: the card is nearly as high, and the name and number are inside it.
const BAR_CSS = `
.tdc-bar{display:inline-flex;align-items:center;gap:8px;vertical-align:middle;font-variant-numeric:tabular-nums;white-space:nowrap}
.tdc-set1{display:inline-flex;gap:3px}
.tdc-chip{--c:var(--ui-text-secondary);display:inline-block;height:16px;line-height:16px;padding:0 6px;border-radius:4px;color:var(--ui-text-primary);
 background:linear-gradient(90deg,color-mix(in srgb,var(--c) 42%,transparent) var(--n),color-mix(in srgb,var(--c) 14%,transparent) var(--n))}
.tdc-chip b{font-weight:600}
.tdc-chip.tdc-warn{--c:var(--ui-orange)}
.tdc-chip.tdc-stop{--c:var(--ui-red)}
.tdc-chip.tdc-out{background:var(--ui-red);color:var(--background);font-weight:600}
.tdc-chip.tdc-spare{background:none;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--c) 60%,transparent)}
`

const icon = paths => jsx('svg', {
  viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round', strokeLinejoin: 'round',
  'aria-hidden': true, children: paths.map(d => jsx('path', { d }, d))
})
const REFRESH = icon(['M21 12a9 9 0 1 1-2.6-6.4L21 8', 'M21 3v5h-5'])
const GEAR = icon(['M4 7h10', 'M18 7h2', 'M4 17h2', 'M10 17h10', 'M16 5v4', 'M8 15v4'])
const ALERT = icon(['M12 3 2 20h20Z', 'M12 10v4', 'M12 17h.01'])
const PLUS = icon(['M12 6v12', 'M6 12h12'])
const CHECK = icon(['M5 12.5l4.500 4.500L19 7.500'])
const LOOP = icon(['M4.500 11a7.500 7.500 0 0 1 13-4.500L20 9', 'M20 4.500V9h-4.500', 'M19.500 13a7.500 7.500 0 0 1-13 4.500L4 15', 'M4 19.500V15h4.500'])
const UP = icon(['M6 14.500l6-6 6 6'])
const MINUS = icon(['M6 12h12'])
const PENCIL = icon(['M4 20h4L19 9l-4-4L4 16Z', 'M13 7l4 4'])
const NEXT = icon(['M9.500 6l6 6-6 6'])
const LAPTOP = icon(['M6.300 5h11.400a1.800 1.800 0 0 1 1.800 1.800v6.900a1.800 1.800 0 0 1-1.800 1.800H6.300a1.800 1.800 0 0 1-1.800-1.800V6.800A1.800 1.800 0 0 1 6.300 5Z', 'M2.500 19h19'])
const LAPTOPS = icon(['M4.600 8.500h8.800a1.600 1.600 0 0 1 1.600 1.600v5.300a1.600 1.600 0 0 1-1.600 1.600H4.600A1.600 1.600 0 0 1 3 15.400v-5.300a1.600 1.600 0 0 1 1.600-1.600Z', 'M8 5h11.400A1.600 1.600 0 0 1 21 6.600V14', 'M1.800 20h14.400'])

const Icon = ({ label, onClick, children, ...more }) => jsx('button', {
  type: 'button', className: 'tdc-ico', title: label, 'aria-label': label, onClick, children, ...more
})
const Link = ({ onClick, children, ...more }) => jsx('button', { type: 'button', className: 'tdc-link', onClick, children, ...more })
const Act = ({ quiet, onClick, children, ...more }) => jsx('button', { type: 'button', className: quiet ? 'tdc-use' : 'tdc-go', onClick, children, ...more })

function Rail({ x, thin, view }) {
  const used = measure(x)
  const n = used === null ? 0 : shown(used, view.show)
  return jsx('div', {
    className: `tdc-rail${thin ? ' tdc-thin' : ''}`,
    role: 'progressbar',
    'aria-label': `${windowName(x.label, view.w)}, ${view.show === 'left' ? view.w.left : view.w.used}`,
    'aria-valuenow': used === null ? undefined : n,
    'aria-valuemin': 0,
    'aria-valuemax': 100,
    children: jsx('i', { style: { width: `${n}%` } })
  })
}

const percent = (x, view) => (measure(x) === null ? '–' : `${shown(measure(x), view.show)}%`)

function Small({ x, view }) {
  return jsxs('div', {
    className: `tdc-cell${tone(measure(x))}`,
    title: pace(x, view),
    children: [
      jsxs('span', { children: [jsx('span', { className: 'tdc-cut', children: windowName(x.label, view.w) }), jsx('b', { className: 'tdc-n', children: percent(x, view) })] }),
      jsx(Rail, { x, thin: true, view })
    ]
  })
}
const Cells = ({ list, view }) => jsx('div', { className: 'tdc-cells', children: list.map(x => jsx(Small, { x, view }, x.label)) })

/** "restam na semana", next to the big number. */
function measured(x, { w, show }) {
  const of = show === 'left' ? w.leftOf : w.usedOf
  const name = windowName(x.label, w)
  return name === w.session ? of.session : name === w.week ? of.week : of.other(name)
}

/* ---------- bar and hover ---------- */

/** The accounts the user could change to. */
const others = (block, a) => block.accounts.filter(o => o !== a && o.signed_in && !o.only)
const near = limits => { const x = tightest(limits && limits.windows); return !!x && measure(x) >= WARN }

const ALWAYS = ['claude-subscription-directsdk-experimental', 'openai-codex', 'google-ai-ultra']

/** One item for each subscription in use that has a limit to show. */
function useSummary() {
  const q = useAccounts()
  const qc = useQueryClient()
  const items = ((q.data && q.data.providers) || []).map(block => ({ block, a: inUse(block) })).filter(x => x.a)
  // One query for them all, because the number of subscriptions changes and hooks cannot.
  const key = items.map(x => `${x.block.id} ${x.a.id}`).join('|')
  const r = useQuery({
    queryKey: [ID, 'summary', key],
    enabled: items.length > 0,
    refetchInterval: 60000,
    retry: false,
    queryFn: () => Promise.all(items.map(async ({ block, a }) => {
      const read = o => qc.fetchQuery(limitsOf(block, o.id)).catch(() => null)
      const limits = a.signed_in ? await read(a) : null
      // The others are read only when a change starts to matter.
      return { limits, spares: near(limits) ? await Promise.all(others(block, a).map(async o => ({ id: o.id, limits: await read(o) }))) : [] }
    }))
  })
  // A reading that arrived later (Refresh, the wallet) wins over the summary's.
  const seen = items.map((x, i) => {
    const got = (r.data && r.data[i]) || { limits: null, spares: [] }
    const latest = (id, old) => qc.getQueryData(limitsOf(x.block, id).queryKey) || old || null
    const limits = latest(x.a.id, got.limits)
    const spare = near(limits)
      ? others(x.block, x.a).map(o => latest(o.id, (got.spares.find(s => s.id === o.id) || {}).limits))
        .filter(l => l && !l.signed_out && tightest(l.windows)).sort((m, n) => measure(tightest(m.windows)) - measure(tightest(n.windows)))[0]
      : null
    return { block: x.block, a: limits && limits.signed_out ? { ...x.a, signed_in: false, locked: limits.locked } : x.a, waiting: r.isPending, limits, spare: spare && spare.windows }
  })
  return { q, items: seen.filter(x => tightest(x.limits && x.limits.windows) || (ALWAYS.includes(x.block.id) && (x.waiting || !x.a.signed_in))) }
}

/** Once per profile and period. It takes the place of the 75% and 90% notice of the same subscription. */
function useAlarm(stuck, view, qc) {
  const now = stuck.list.map(s => `${s.block.id}${s.account}${s.profiles.join()}${s.back}${s.go && s.go.id}`).join('|')
  useEffect(() => {
    if (!view.warn || !storage) return
    const told = { ...storage.get('stuck', {}) }
    let news = false
    for (const s of stuck.list) {
      const slot = `${s.block.id}|${s.account}`
      const last = told[slot]
      const same = last && Math.abs((last.back || 0) - (s.back || 0)) < HOUR
      if (same && s.profiles.every(p => last.profiles.includes(p))) continue
      told[slot] = { back: s.back, profiles: same ? [...new Set([...last.profiles, ...s.profiles])] : s.profiles }
      news = true
      const first = stuck.list.find(x => x.block.id === s.block.id) === s
      host.notify({
        id: `${ID}-${s.block.id}${first ? '' : `-${s.account}`}`,
        kind: 'error',
        title: view.w.stuckTitle(s.profiles.length, s.profiles[0], s.block.name),
        message: stuckText(s, view),
        action: s.go ? {
          label: view.w.useName(called(s.block, s.go, view)),
          onClick: () => void leave(qc, s, view).catch(e => host.notify({ kind: 'error', message: say(e, view.w) }))
        } : undefined
      })
    }
    if (news) storage.set('stuck', told)
  }, [now, view.warn, view.lang])
}

/** Once per level and period: 75%, then 90%. The button is the user's own click. */
function useWarnings(items, view, qc, stuck) {
  const reading = items.map(x => { const t = tightest(x.limits && x.limits.windows); return t ? `${x.block.id}${x.a.id}${t.label}${t.used}` : '' }).join()
  useEffect(() => {
    if (!view.warn || !storage || stuck.waiting) return
    const told = { ...storage.get('told', {}) }
    let news = false
    for (const { block, a, limits } of items) {
      if (stuck.list.some(s => s.a.id === a.id && s.block.id === block.id)) continue
      const x = tightest(limits && limits.windows)
      const level = x ? (measure(x) >= STOP ? STOP : measure(x) >= WARN ? WARN : 0) : 0
      const slot = `${block.id}|${a.id}|${x ? x.label : ''}`
      const last = told[slot]
      const same = last && Math.abs(last.resets - (x.resets || 0)) < HOUR
      if (!level || (same && last.level >= level)) continue
      told[slot] = { level, resets: x.resets || 0 }
      news = true
      const other = block.accounts.map(o => ({ o, t: tightest((qc.getQueryData(limitsOf(block, o.id).queryKey) || {}).windows) }))
        .filter(y => y.o !== a && y.o.signed_in && !y.o.only && (!y.t || measure(y.t) < WARN))
        .sort((m, n) => (m.t ? measure(m.t) : WARN) - (n.t ? measure(n.t) : WARN))[0]
      const name = other && called(block, other.o, view)
      host.notify({
        id: `${ID}-${block.id}`,
        kind: 'warning',
        title: view.w.warnTitle(block.name, Math.round(measure(x))),
        message: view.w.warnText(called(block, a, view), view.w.renews(when(x.resets, view))),
        action: other ? {
          label: view.w.useName(name),
          onClick: () => void change(qc, block, other.o, block.auto).then(
            () => host.notify({ kind: 'success', message: view.w.changed(name) + (block.live ? '' : ` ${view.w.reopen}`) }),
            e => host.notify({ kind: 'error', message: say(e, view.w) }))
        } : undefined
      })
    }
    if (news) storage.set('told', told)
  }, [reading, view.warn, view.lang, stuck.waiting])
}

/** What the machine did by itself, told once. Not when it is old news. */
function useChanges(q, view) {
  const r = useWatch(null)
  const list = (r.data && r.data.changes) || []
  useEffect(() => {
    if (!storage || !q.data) return
    const told = { ...storage.get('changes', {}) }
    let news = false
    for (const c of list) {
      const block = q.data.providers.find(b => b.id === c.provider)
      if (!block || (told[c.provider] || 0) >= c.at) continue
      told[c.provider] = c.at
      news = true
      if (Date.now() / 1000 - c.at > 24 * HOUR) continue
      const name = x => { const a = block.accounts.find(y => y.id === x.id); return a ? called(block, a, view) : view.hide ? mask(x.name) : x.name }
      const text = c.failed ? view.w.chgFailed(block.name) : !c.to ? view.w.chgNone(block.name, name(c.from), c.back && when(c.back, view)) : (c.renewed ? view.w.chgDidBack : view.w.chgDid)(block.name, name(c.from), name(c.to))
      host.notify({ id: `${ID}-${c.provider}-auto`, kind: c.to ? 'success' : 'warning', message: text + (c.to && !block.live ? ` ${view.w.reopen}` : '') })
    }
    if (news) storage.set('changes', told)
  }, [list.map(c => `${c.provider}${c.at}`).join(), !!q.data])
}

function Bar() {
  const { q, items } = useSummary()
  const view = useView()
  const qc = useQueryClient()
  const stuck = useStuck(q)
  useWarnings(items, view, qc, stuck)
  useAlarm(stuck, view, qc)
  useChanges(q, view)
  useMachines() // read ahead, so the panel opens with every machine in its place
  const calm = q.isError ? view.w.noAnswer : !items.length && !stuck.list.length ? view.w.accounts : ''
  if (calm && !stuck.names.length) return calm
  if (calm) {
    return jsxs('span', {
      className: 'tdc-bar',
      children: [jsx('style', { children: BAR_CSS }), calm, jsx('span', { className: 'tdc-chip tdc-out', children: view.w.stuckBar(stuck.names.length) })]
    })
  }
  // A subscription with no reading of its own on the bar still shows its alarm.
  const alone = stuck.list.filter(s => !items.some(x => x.block.id === s.block.id))
  return jsxs('span', {
    className: 'tdc-bar',
    children: [
      jsx('style', { children: BAR_CSS }, 'css'),
      ...items.map(({ block, a, limits, spare }) => jsxs('span', {
        className: 'tdc-set1',
        children: [
          jsx(Chip, { name: block.name, x: a.signed_in ? headline(limits && limits.windows, view.primary) : null, out: !a.signed_in, locked: a.locked, view }),
          ...stuck.list.filter(s => s.block.id === block.id).map(s => jsx(Out, { s, view }, s.account)),
          spare && jsx(Chip, { name: view.w.spare, x: headline(spare, view.primary), spare: true, view })
        ]
      }, block.id)),
      ...alone.map(s => jsx(Out, { s, view, named: true }, `${s.block.id} ${s.account}`))
    ]
  })
}

const Out = ({ s, view, named }) => jsx('span', {
  className: 'tdc-chip tdc-out', children: `${named ? `${s.block.name}: ` : ''}${view.w.stuckBar(s.profiles.length)}`
})

/** A card that fills up. The spare account shows beside it from 75% on, when it matters whether it has room. */
function Chip({ name, x, out, locked, spare, view }) {
  const used = x ? measure(x) : null
  const n = used === null ? 0 : shown(used, view.show)
  return jsxs('span', {
    className: `tdc-chip${out && !locked ? ' tdc-stop' : tone(used)}${spare ? ' tdc-spare' : ''}`,
    style: { '--n': `${n}%` },
    children: [`${name} `, jsx('b', { children: used === null ? (out ? '–' : '…') : `${n}%` })]
  })
}

function Summary() {
  const { q, items } = useSummary()
  const view = useView()
  const stuck = useStuck(q)
  if (q.isError) {
    const { names } = stuck
    return say(q.error, view.w) + (names.length ? ` ${view.w.stuckBar(names.length)}: ${people(names, view.w)}.` : '')
  }
  return jsxs('div', {
    className: 'tdc tdc-lit tdc-tip',
    children: [
      jsx('style', { children: CSS }),
      ...stuck.list.map(s => jsxs('section', {
        className: 'tdc-stop',
        children: [
          jsx('strong', { style: { color: 'var(--tdc-num)', fontWeight: 600 }, children: view.w.stuckTitle(s.profiles.length, s.profiles[0], s.block.name) }),
          jsx('span', { className: 'tdc-soft', children: stuckText(s, view) })
        ]
      }, `out ${s.block.id} ${s.account}`)),
      ...items.map(({ block, a, limits }) => {
        const all = (limits && limits.windows) || []
        const x = headline(all, view.primary)
        return jsxs('section', {
          className: x ? tone(measure(x)) : '',
          children: [
            jsxs('div', {
              className: 'tdc-line',
              children: [
                jsx('strong', { children: block.name }),
                jsx('span', { className: 'tdc-cut tdc-soft', children: called(block, a, view) }),
                x && jsx('b', { className: 'tdc-n', children: percent(x, view) })
              ]
            }),
            x && jsx(Rail, { x, view }),
            jsx('span', { className: 'tdc-soft', children: x ? pace(x, view, true) : a.signed_in ? view.w.reading : gone(a, view.w) }),
            all.length > 1 && jsx(Cells, { list: all.filter(y => y !== x), view })
          ]
        }, block.id)
      }),
      stuck.blind && jsx('span', { children: view.w.blind }, 'blind'),
      jsx('span', { className: 'tdc-soft', children: view.w.hover }, 'foot')
    ]
  })
}

/* ---------- panel ---------- */

/** The app's popover is a menu: without this it takes typed letters and Tab as its own shortcuts. */
const typing = e => { if (e.key !== 'Escape') e.stopPropagation() }

/** What the user typed for this account before, never its e-mail. */
const given = card => card.places.map(p => p.a.name).find(n => n && !n.includes('@')) || ''

/** The same request on every machine of the list. What went wrong and on which, in words, if anything did. */
async function tell(qc, group, places, path, body, w) {
  const all = await Promise.allSettled(places.map(x => call(x.g.at, path, { provider: group.id, account: x.a.id, ...body })))
  await Promise.all([...new Set(places.map(x => x.g))].map(g => qc.invalidateQueries({ queryKey: stateOf(g.at) })))
  return all.flatMap((r, i) => (r.status === 'rejected' ? [`${places.length > 1 ? `${places[i].g.name}: ` : ''}${say(r.reason, w)}`] : [])).join(' ')
}

const lookOf = at => [...stateOf(at), 'look']
const fixed = block => block.id === 'google-ai-ultra' // one login, kept by its own plugin

/** Reads every machine, each at its own pace, and hands them all to the panel: one that is asleep holds nobody back. */
const Gather = ({ list, on, got = [], children }) => (list.length ? jsx(Ask, { m: list[0], list, on, got, children }, list[0].id) : children(got))

function Ask({ m, list, on, got, children }) {
  const qc = useQueryClient()
  const at = m.here ? null : m
  const look = useQuery({
    queryKey: lookOf(at), retry: false, refetchInterval: q => (going(q.state.data) ? 1500 : 60000),
    queryFn: async () => {
      const r = await call(at, '/look')
      return { ...r, providers: r.providers.map(b => ({ ...b, at })) }
    }
  })
  const watch = useWatch(at)
  // Looking changes nothing. An interrupted change is undone only on the machine of this window or on a chosen one.
  const mend = useQuery({
    queryKey: [...lookOf(at), 'mend'], retry: false, staleTime: 60000,
    enabled: !!(look.data && look.data.pending) && (m.here || on === 'all' || on === m.id),
    queryFn: async () => {
      const r = await call(at, '/state')
      await qc.invalidateQueries({ queryKey: lookOf(at), exact: true })
      return { notice: r.notice }
    }
  })
  const machine = (look.data && look.data.machine) || (watch.data && watch.data.machine)
  if (machine && machine.name) ownNames[m.id] = machine.name
  const raw = (watch.data && watch.data.stuck) || []
  const g = { ...m, at, look, watch, raw, notice: mend.data && mend.data.notice, blocks: (look.data && look.data.providers) || [] }
  return jsx(Gather, { list: list.slice(1), on, got: [...got, g], children })
}

/** One group for each subscription and one card for each person's account, wherever it is signed in. */
export function merge(got) {
  const out = []
  for (const g of got) {
    for (const block of g.blocks) {
      let group = out.find(x => x.id === block.id)
      if (!group) out.push(group = { id: block.id, name: block.name, cards: [], blocks: [] })
      group.blocks.push({ g, block })
      for (const a of block.accounts) {
        const key = a.who || `${g.id}|${a.id}`
        let card = group.cards.find(c => c.key === key)
        if (!card) group.cards.push(card = { key, places: [] })
        card.places.push({ g, block, a })
      }
    }
  }
  return out
}

/** Not signed in, or a login that cannot be seen from here: they ask for different things. */
const gone = (a, w) => (a.locked ? w.locked : w.signedOut)

/** What an account is to a machine: in use, ready to be used (go), or missing there. */
export function spot(card, g) {
  const mine = card.places.filter(p => p.g.id === g.id)
  const used = mine.find(p => p.a.in_use)
  const block = mine.length ? mine[0].block : null
  const n = mine.reduce((sum, p) => sum + p.a.profiles, 0)
  // A profile with a login of its own cannot follow a change, so it does not keep the button there for ever.
  const apart = block ? block.accounts.filter(a => a.only && !mine.some(p => p.a === a)).reduce((sum, a) => sum + a.profiles, 0) : 0
  const full = !!used && used.a.signed_in && n + apart >= block.total
  return { g, block, used, n, full, go: mine.find(p => p.a.signed_in && !p.a.only && !fixed(p.block)), any: used || mine[0] }
}

const joinOn = (group, g) => { const x = group.blocks.find(b => b.g.id === g.id); return x ? x.block.join : '' }
const canJoin = (group, g) => ['code', 'page'].includes(joinOn(group, g)) || (joinOn(group, g) === 'accounts' && g.here)

/** A name someone chose wins over the e-mail; without either, its place in the list. */
function nameOf(group, card, view) {
  const names = [...card.places].sort((x, y) => !!x.a.only - !!y.a.only).map(p => p.a.name).filter(Boolean)
  const name = names.find(n => !n.includes('@')) || names[0] || view.w.account(group.cards.indexOf(card) + 1)
  return view.hide ? mask(name) : name
}
const listed = (names, w) => (names.length ? people(names, w) : '')

/** The limits are the account's, not the machine's: any place where it is signed in can tell them. */
function useReading(card) {
  const from = card.places.filter(p => p.a.signed_in)
  const [first, second] = [from[0], from.find(p => p.g !== from[0].g)]
  const none = { id: '', at: null }
  const a = useLimits(first ? first.block : none, first ? first.a.id : '', !!first)
  const failed = !!second && (a.isError || !!(a.data && a.data.signed_out))
  const b = useLimits(second ? second.block : none, second ? second.a.id : '', failed)
  const q = failed ? b : a
  const locked = first ? !!(q.data && q.data.locked) : card.places.some(p => p.a.locked)
  return { q, out: !first || !!(q.data && q.data.signed_out), locked, windows: (q.data && q.data.windows) || [] }
}

/** The name, changed where it is read. Enter keeps it, Escape gives up. */
function Rename({ group, card, view, onFail, onClose }) {
  const { w } = view
  const qc = useQueryClient()
  const [name, setName] = useState(given(card))
  const [busy, setBusy] = useState(false)
  async function save() {
    if (busy) return
    setBusy(true)
    const bad = await tell(qc, group, card.places, '/name', { name }, w)
    if (bad) onFail(bad)
    onClose()
  }
  return jsxs('div', {
    className: 'tdc-ren',
    children: [
      jsx('input', {
        'aria-label': w.name, placeholder: nameOf(group, card, view), value: name, maxLength: 60, autoFocus: true, spellCheck: false, disabled: busy,
        onChange: e => setName(e.target.value), onKeyDown: e => { if (e.key === 'Enter') void save(); if (e.key === 'Escape') onClose() }
      }),
      jsx(Icon, { label: w.save, disabled: busy, onClick: () => void save(), children: CHECK })
    ]
  })
}

function Card({ group, card, targets, got, many, all, halted, busy, view, onUse, onEnter, onOpen, onFail }) {
  const { w } = view
  const { q, out, locked, windows } = useReading(card)
  const name = nameOf(group, card, view)
  const [naming, setNaming] = useState(false)
  const spots = targets.map(g => spot(card, g))
  const able = spots.filter(p => p.go && !p.full)
  const shut = spots.filter(p => !p.go && !p.full && p.any && p.any.a.locked)
  const lack = spots.filter(p => !p.go && !p.full && !shut.includes(p) && canJoin(group, p.g))
  const on = spots.some(p => p.used)
  const mine = halted.filter(s => card.places.some(p => p.a === s.a && p.g === s.g))
  const head = headline(windows, view.primary)
  const over = windows.some(x => x.scope !== 'model' && measure(x) >= 100)
  const saves = halted.length > 0 && !mine.length && !!head && !over && (halted.every(s => !s.go) || halted.some(s => card.places.some(p => p.a === s.go)))
  const users = got.filter(g => spot(card, g).used)
  const single = spots.length === 1 ? spots[0] : null
  const partly = single && single.used && !single.full
  const where = partly ? w.some(single.n, single.block.total)
    : !many ? (on ? w.profiles(single.block.total) : '')
      : users.length === got.length ? w.every : listed(users.map(g => g.name), w)
  const note = where || (single && single.any && single.any.a.only ? w.only(single.any.a.only) : '')
  const back = head && when(head.resets, view)
  const rest = windows.filter(x => x !== head)
  const here = g => (g.name === w.thisOne || !many ? null : g.name)

  let value
  const why = say({ key: 'keychain_locked' }, w)
  if (out) value = jsx('span', { className: locked ? 'tdc-soft' : 'tdc-err', title: locked ? why : undefined, children: gone({ locked }, w) })
  else if (q.isPending) value = jsx(Skeleton, { className: 'h-6 w-28' })
  else if (q.isError) value = jsx('span', { className: 'tdc-err tdc-cut', title: say(q.error, w), children: say(q.error, w) })
  else if (!head) value = jsx('span', { className: 'tdc-soft', title: q.data.reason, children: w.noReading })
  else {
    value = jsxs('span', { className: 'tdc-n', children: [jsx('b', { className: 'tdc-big', children: percent(head, view) }), ' ', jsx('small', { children: measured(head, view) })] })
  }
  let act = null
  if (able.length) {
    const to = here(able[0].g)
    act = jsx(Act, { quiet: !saves, disabled: busy, onClick: () => onUse(group, card, name), children: all ? w.useAll : to ? w.useOn(to) : many ? w.useHere : w.use })
  } else if (lack.length) {
    const to = here(lack[0].g)
    act = jsx(Act, { quiet: !saves, disabled: busy, onClick: () => onEnter(group, lack[0].g, lack[0].any && lack[0].any.a, name), children: to ? w.enterOn(to) : w.enterHere })
  } else if (shut.length && !out) act = jsx('small', { className: 'tdc-soft', title: why, children: w.locked })
  else if (spots.length > 0 && spots.every(p => p.full)) act = jsxs('span', { className: 'tdc-on', children: [CHECK, w.inUse] })

  return jsxs('article', {
    'data-k': card.key, 'aria-label': name,
    className: `tdc-ct${on ? ' tdc-held' : ''}${mine.length || (on && over) ? ' tdc-dead' : ''}${head ? tone(measure(head)) : ''}`,
    children: [
      naming ? jsx(Rename, { group, card, view, onFail, onClose: () => setNaming(false) }) : jsxs('div', {
        className: 'tdc-l',
        children: [
          jsxs('div', { className: 'tdc-who', children: [jsxs('button', { type: 'button', className: 'tdc-nm', title: `${name}. ${w.details}`, onClick: () => onOpen(group.id, card.key), children: [jsx('span', { className: 'tdc-cut', children: name }), NEXT] }),
            !fixed(card.places[0].block) && jsx(Icon, { label: w.rename(name), onClick: () => setNaming(true), children: PENCIL })] }),
          jsx('small', { className: 'tdc-cut', title: note, children: note })
        ]
      }),
      jsxs('div', { className: 'tdc-l tdc-base', title: head ? pace(head, view) : undefined, children: [value, !out && back && jsx('small', { className: 'tdc-n tdc-cut', children: measure(head) >= 100 ? w.backOn(back) : w.renews(back) })] }),
      head && !out ? jsx(Rail, { x: head, view }) : jsx('div', { className: 'tdc-rail' }),
      jsxs('div', {
        className: 'tdc-l tdc-low',
        children: [
          mine.length && mine[0].block.total > 1
            ? jsx('small', { className: 'tdc-err tdc-cut', children: w.stoppedWho(people([...new Set(mine.flatMap(s => s.profiles))], w)) })
            : jsx('span', {
              className: 'tdc-cut tdc-few',
              children: !out && rest.map(x => jsxs('small', { className: tone(measure(x)).trim(), title: pace(x, view), children: [`${windowName(x.label, w)} `, jsx('b', { children: percent(x, view) })] }, x.label))
            }),
          act
        ]
      })
    ]
  })
}

/** Which machines can change by themselves on this subscription, and what each one is set to. */
const changing = (group, targets) => group.blocks.filter(x => targets.includes(x.g) && x.block.change)

/** The percentage, also typed. What is being typed counts once it is from 50 to 100; leaving the field settles the rest. */
function Percent({ label, unit, value, onChange }) {
  const [text, setText] = useState(null)
  const settle = () => {
    if (text) onChange(Math.max(50, Math.min(100, +text)))
    setText(null)
  }
  return jsxs('span', {
    className: 'tdc-pct',
    children: [jsx('input', {
      'aria-label': `${label} (${unit})`, inputMode: 'numeric', autoComplete: 'off', maxLength: 3, value: text ?? value,
      onFocus: e => e.target.select(), onBlur: settle,
      onKeyDown: e => { typing(e); if (e.key === 'Enter') settle() },
      onChange: e => {
        const typed = e.target.value.replace(/\D/g, '')
        setText(typed)
        if (+typed >= 50 && +typed <= 100) onChange(+typed)
      }
    }), unit]
  })
}

/** When it changes by itself, to which account, and whether it goes back. The same for every machine chosen. */
function Change({ group, targets, view, onBack, onDone }) {
  const { w } = view
  const qc = useQueryClient()
  const at = changing(group, targets)
  const cards = group.cards.filter(c => at.some(x => c.places.some(p => p.g === x.g && !p.a.only)))
  // Each machine knows an account by its own number, so the choice is kept by card.
  const cardOf = (g, id) => (cards.find(c => c.places.some(p => p.g === g && p.a.id === id)) || {}).key
  const read = x => {
    const has = ids => ids.map(id => cardOf(x.g, id)).filter(Boolean)
    const { on, limit, back, order, skip } = x.block.change
    return { on, limit, back, mine: order.length > 0, order: has(order), skip: has(skip) }
  }
  const first = read(at[0])
  const [s, setS] = useState({ ...first, order: [...first.order, ...cards.map(c => c.key).filter(k => !first.order.includes(k))] })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const put = x => setS(old => ({ ...old, ...x }))
  const few = x => JSON.stringify({ ...read(x), order: x.block.change.order.length ? read(x).order : [] })
  const mixed = at.some(x => few(x) !== few(at[0]))
  const old = targets.filter(g => { const b = g.blocks.find(y => y.id === group.id); return b && b.accounts.length > 1 && b.change === undefined })
  const line = s.order.map(k => cards.find(c => c.key === k)).filter(Boolean)
  const up = i => put({ order: s.order.map((k, n) => (n === i - 1 ? s.order[i] : n === i ? s.order[i - 1] : k)) })
  async function save() {
    setError('')
    setBusy(true)
    const all = await Promise.allSettled(at.map(x => {
      const ids = keys => keys.flatMap(k => cards.find(c => c.key === k).places.filter(p => p.g === x.g).map(p => p.a.id))
      return call(x.g.at, '/auto', { provider: group.id, on: s.on, limit: s.limit, back: s.back, order: s.mine ? ids(s.order) : [], skip: ids(s.skip) })
    }))
    await Promise.all(at.map(x => qc.invalidateQueries({ queryKey: stateOf(x.g.at) })))
    setBusy(false)
    const bad = all.flatMap((r, i) => (r.status === 'rejected' ? [`${at.length > 1 ? `${at[i].g.name}: ` : ''}${say(r.reason, w)}`] : []))
    if (bad.length) setError(bad.join(' '))
    else onDone()
  }
  const choice = (label, value, options, onChange) => jsxs('div', {
    className: 'tdc-pick',
    children: [jsx('span', { children: label }), jsx('div', {
      className: 'tdc-modes', role: 'group', 'aria-label': label,
      children: options.map(o => jsx('button', { type: 'button', 'aria-pressed': o.id === value, onClick: () => onChange(o.id), children: o.label }, o.id))
    })]
  }, label)
  return jsxs(Page, {
    title: w.chgOf(group.name), w, onBack,
    children: [
      jsxs('div', {
        className: 'tdc-auto',
        children: [
          jsxs('div', {
            children: [
              jsxs('label', { className: 'tdc-set', children: [jsx('span', { children: w.chg }), jsx(Switch, { 'aria-label': w.chg, checked: s.on, onCheckedChange: on => put({ on }) })] }),
              jsxs('div', {
                className: 'tdc-set',
                children: [jsx('span', { children: w.chgAt }), jsxs('div', {
                  className: 'tdc-step',
                  children: [
                    jsx(Icon, { label: w.chgLess, disabled: s.limit <= 50, onClick: () => put({ limit: Math.max(50, s.limit - 1) }), children: MINUS }),
                    jsx(Percent, { label: w.chgAt, unit: w.chgUse, value: s.limit, onChange: limit => put({ limit }) }),
                    jsx(Icon, { label: w.chgMore, disabled: s.limit >= 100, onClick: () => put({ limit: Math.min(100, s.limit + 1) }), children: PLUS })
                  ]
                })]
              }),
              choice(w.chgNext, s.mine ? 'mine' : 'soon', [{ id: 'soon', label: w.chgSoon }, { id: 'mine', label: w.chgMine }], x => put({ mine: x === 'mine' })),
              choice(w.chgBack, s.back ? 'back' : 'stay', [{ id: 'stay', label: w.chgStay }, { id: 'back', label: w.chgReturn }], x => put({ back: x === 'back' }))
            ]
          }),
          jsxs('div', {
            children: [
              jsx('h4', { children: w.chgWho }),
              ...line.map((c, i) => {
                const name = nameOf(group, c, view)
                const off = s.skip.includes(c.key)
                const used = at.some(x => c.places.some(p => p.g === x.g && p.a.in_use))
                return jsxs('div', {
                  className: `tdc-who1${off ? ' tdc-off' : ''}`,
                  children: [
                    s.mine && jsx('em', { className: 'tdc-n', children: i + 1 }),
                    jsxs('label', {
                      children: [
                        jsx('input', { type: 'checkbox', 'aria-label': name, checked: !off, onChange: () => put({ skip: off ? s.skip.filter(k => k !== c.key) : [...s.skip, c.key] }) }),
                        jsx('span', { className: 'tdc-cut', title: name, children: name }), used && jsx('small', { className: 'tdc-soft', children: w.chgNow })
                      ]
                    }),
                    s.mine && i > 0 && jsx(Icon, { label: w.chgUp(name), onClick: () => up(i), children: UP })
                  ]
                }, c.key)
              }),
              jsx('div', { style: { paddingTop: 8 }, children: jsx(Act, { disabled: busy, onClick: () => void save(), children: w.save }) })
            ]
          })
        ]
      }),
      mixed && jsx('div', { className: 'tdc-soft', children: w.chgMixed }),
      old.length > 0 && jsx('div', { className: 'tdc-soft', children: w.chgOld(people(old.map(g => g.name), w)) }),
      error && jsx('div', { role: 'alert', className: 'tdc-err', children: error })
    ]
  })
}

function Section({ group, targets, view, mute, onAdd, onChange, children }) {
  const { w } = view
  const failed = group.blocks.find(x => x.block.error && targets.includes(x.g))
  const auto = changing(group, targets)
  const on = auto.filter(x => x.block.change.on)
  const same = on.every(x => x.block.change.limit === on[0].block.change.limit)
  const set = !on.length ? '' : on.length < auto.length ? w.chgSome(on.length, auto.length) : same ? w.chgOn(on[0].block.change.limit) : w.chg
  return jsxs('section', {
    'aria-label': group.name,
    children: [
      jsxs('div', {
        className: 'tdc-tit',
        children: [
          jsx('h3', { children: group.name }),
          auto.length > 0 && (!mute || on.length > 0) && jsxs('button', { // with no limits to read there is nothing to go by
            type: 'button', className: 'tdc-chg', 'aria-pressed': on.length > 0, 'aria-label': `${w.chgOf(group.name)}: ${set || w.chgOff}`,
            onClick: () => onChange(group), children: [LOOP, set || w.chg]
          }),
          targets.some(g => canJoin(group, g)) && jsx(Icon, { label: w.addTo(group.name), onClick: () => onAdd(group), children: PLUS })
        ]
      }),
      failed && jsx('div', { role: 'alert', className: 'tdc-err', style: { padding: '0 8px 8px' }, children: say(failed.block.error, w) }),
      ...children,
      !group.cards.length && !failed && targets.some(g => canJoin(group, g)) &&
        jsx('div', { className: 'tdc-ct tdc-none', children: jsx(Act, { quiet: true, onClick: () => onAdd(group), children: w.add }) }, 'none')
    ]
  })
}

/** One tile for each machine. The red mark shows without choosing it. */
function Tile({ g, on, name, onPick, view }) {
  const { w } = view
  const out = g.raw.length > 0
  const mute = g.look.isError
  const full = g.kind === 'local' ? ownNames[g.id] || name : g.label
  return jsxs('button', {
    type: 'button', className: 'tdc-mac', 'aria-pressed': on, title: full, onClick: onPick, 'aria-label': [name, out && w.stopped, mute && w.silent].filter(Boolean).join(', '),
    children: [
      jsxs('span', { className: 'tdc-l', children: [LAPTOP, out ? jsx('em', { children: w.stopped }) : mute && jsx('em', { className: 'tdc-mute', children: w.silent })] }),
      jsx('b', { className: 'tdc-cut', children: name })
    ]
  })
}

const Page = ({ title, w, onBack, children }) => jsxs('div', {
  className: 'tdc-page',
  children: [jsxs('div', { className: 'tdc-tit', children: [jsx('h2', { className: 'tdc-cut', children: title }), onBack && jsx(Link, { onClick: onBack, children: w.back })] }), children]
})

/** The sign-in of one more account, on the machine that will keep it. The page opens here, where the user is. */
function Sign({ sign, told, g, many, view, onStart, onSaid, onClose }) {
  const { w } = view
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const s = told || { phase: 'opening' }
  const failed = sign.error || (s.phase === 'error' && say({ key: s.message || 'sign_in_failed' }, w))
  async function post(path, body) {
    setError('')
    setBusy(true)
    try { await onSaid(g, (await call(g.at, path, body)).sign_in) } catch (e) { setError(say(e, w)) }
    setCode('')
    setBusy(false)
  }
  const send = () => { if (code.trim() && !busy) void post('/sign-in/code', { code: code.trim() }) }
  const paste = s.phase === 'waiting' && joinOn(sign.group, g) === 'page'
  return jsx(Page, {
    title: w.signTitle(sign.group.name, many ? g.name : ''), w, onBack: failed ? onClose : null,
    children: jsxs('div', {
      className: 'tdc-ask',
      children: [
        failed ? jsx('span', { role: 'alert', className: 'tdc-err', children: failed })
          : jsx('span', { role: 'status', children: { waiting: paste ? w.pageBack : w.page, checking: w.checking }[s.phase] || w.opening }),
        !failed && sign.as && s.phase === 'waiting' && jsx('span', { className: 'tdc-soft', children: w.signAs(sign.as) }),
        !failed && s.code && jsx('code', { className: 'tdc-code', children: s.code }),
        jsxs('div', {
          children: [
            !failed && s.phase === 'waiting' && s.url && jsx(Act, { onClick: () => openExternalLink(s.url), children: w.open }),
            failed ? jsx(Act, { quiet: true, onClick: () => onStart(sign.group, g, sign.a, sign.as), children: w.retry })
              : jsx(Act, { quiet: true, disabled: busy || sign.starting, onClick: () => void post('/sign-in/cancel', {}), children: w.cancel })
          ]
        }),
        !failed && paste && jsxs('div', {
          children: [
            jsx(Input, { 'aria-label': w.code, placeholder: w.code, value: code, autoComplete: 'off', spellCheck: false, onChange: e => setCode(e.target.value), onKeyDown: e => { typing(e); if (e.key === 'Enter') send() } }),
            jsx(Act, { quiet: true, disabled: busy || !code.trim(), onClick: send, children: w.confirm })
          ]
        }),
        error && jsx('span', { role: 'alert', className: 'tdc-err', children: error })
      ]
    })
  })
}

/** Everything about one account: all its limits with their pace, where it is, its name, and the choices of a machine. */
function Details({ group, card, targets, many, view, onBack }) {
  const { w } = view
  const qc = useQueryClient()
  const { q, out, locked, windows } = useReading(card)
  const [name, setName] = useState(given(card))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const near = card.places.filter(p => targets.includes(p.g))
  const p = near.find(x => x.a.in_use) || near[0] || card.places[0]
  const next = tightest(windows)
  const own = !fixed(p.block)
  const usable = p.block.accounts.filter(a => !a.only && a.signed_in)
  async function post(path, body, places) {
    setError('')
    setBusy(true)
    setError(await tell(qc, group, places, path, body, w))
    setBusy(false)
  }
  const long = p.a.rests_until && p.a.rests_until < Date.now() / 1000 + 400 * 86400
  const is = ({ a, block }) => (!a.signed_in ? gone(a, w) : a.only ? w.only(a.only) : a.profiles && a.profiles < block.total ? w.some(a.profiles, block.total)
    : a.in_use ? w.inUseAll(block.total) : a.rests_until && a.rests_until < Date.now() / 1000 + 400 * 86400 ? w.resting(when(a.rests_until, view)) : w.ready)
  return jsx(Page, {
    title: [group.name, nameOf(group, card, view), q.data && q.data.plan].filter(Boolean).join(' · '), w, onBack,
    children: jsxs('div', {
      className: 'tdc-ask',
      children: [
        out ? jsx('span', { className: locked ? '' : 'tdc-err', children: locked ? say({ key: 'keychain_locked' }, w) : w.signedOut }) : windows.map(x => jsxs('div', {
          className: `tdc-lim${tone(measure(x))}`,
          children: [
            jsxs('span', { className: 'tdc-line', children: [windowName(x.label, w), jsx('small', { className: 'tdc-cut', children: pace(x, view) }), jsx('b', { className: 'tdc-n', children: percent(x, view) })] }),
            jsx(Rail, { x, view })
          ]
        }, x.label)),
        ...card.places.map(x => jsxs('div', { className: 'tdc-line', children: [many ? x.g.name : w.thisOne, jsx('small', { children: is(x) })] }, `${x.g.id} ${x.a.id}`)),
        own && jsxs('div', {
          children: [
            jsx(Input, { 'aria-label': w.name, placeholder: w.name, value: name, maxLength: 60, onKeyDown: typing, onChange: e => setName(e.target.value) }),
            jsx(Act, { quiet: true, disabled: busy, onClick: () => void post('/name', { name }, card.places), children: w.save })
          ]
        }),
        own && !p.a.in_use && p.a.signed_in && p.block.auto && next && next.resets && !p.a.rests_until &&
          jsx('div', { children: jsx(Act, { quiet: true, disabled: busy, onClick: () => void post('/rest', { until: next.resets }, [p]), children: w.rest }) }),
        !p.a.in_use && long && jsx('div', { children: jsx(Act, { quiet: true, disabled: busy, onClick: () => void post('/rest', { until: null }, [p]), children: w.wake }) }),
        error && jsx('span', { role: 'alert', className: 'tdc-err', children: error }),
        own && p.a.in_use && usable.length > 1 && (p.block.auto || !p.block.change) && jsx(Auto, { block: p.block, a: p.a, view }),
        view.byProfile && p.a.in_use && jsxs('div', { className: 'tdc-lim', children: [jsx('span', { children: many ? `${p.g.name}: ${w.spend.toLowerCase()}` : w.spend }), jsx(Spend, { block: p.block, view })] })
      ]
    })
  })
}

function Auto({ block, a, view }) {
  const { w } = view
  const qc = useQueryClient()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function flip(on) {
    setError('')
    setBusy(true)
    try { await change(qc, block, a, on) } catch (e) { setError(say(e, w)) }
    setBusy(false)
  }
  return jsxs('div', {
    className: 'tdc-lim',
    children: [
      jsxs('label', {
        style: { display: 'flex', gap: 12, alignItems: 'center' },
        children: [
          jsxs('span', { style: { flex: 1, display: 'grid' }, children: [w.auto, jsx('span', { className: 'tdc-soft', children: block.auto ? w.autoOn : w.autoOff })] }),
          jsx(Switch, { 'aria-label': w.auto, checked: block.auto, disabled: busy, onCheckedChange: on => void flip(on) })
        ]
      }),
      error && jsx('div', { role: 'alert', className: 'tdc-err', children: error })
    ]
  })
}

function Spend({ block, view }) {
  const { w } = view
  const q = useQuery({
    queryKey: [ID, 'spend', block.at ? block.at.id : '', block.id], staleTime: 60000, retry: false,
    queryFn: () => call(block.at, `/spend?provider=${encodeURIComponent(block.id)}`)
  })
  const rows = (q.data && q.data.profiles) || []
  const most = rows.length ? rows[0].tokens : 1
  return jsxs('div', {
    style: { display: 'grid', gap: 6 },
    children: [
      q.isPending ? jsx(Skeleton, { className: 'h-10 w-full' }) : q.isError ? jsx('span', { className: 'tdc-err', children: say(q.error, w) })
        : !rows.length && jsx('span', { className: 'tdc-soft', children: w.noSpend }),
      ...rows.slice(0, 5).map(r => jsxs('div', {
        className: 'tdc-row', title: w.tokens(r.tokens.toLocaleString(view.lang)),
        children: [
          jsx('span', { className: 'tdc-cut', children: r.profile }),
          jsx('div', { className: 'tdc-rail tdc-thin', children: jsx('i', { style: { width: `${Math.max(1, (r.tokens / most) * 100)}%` } }) }),
          jsx('b', { className: 'tdc-n', children: short(r.tokens) })
        ]
      }, r.profile))
    ]
  })
}

/** What is wrong, who is stopped, and the button that solves it. */
function Alarm({ s, many, view }) {
  const { w } = view
  const qc = useQueryClient()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function go() {
    setError('')
    setBusy(true)
    try { await leave(qc, s, view) } catch (e) { setError(say(e, w)) }
    setBusy(false)
  }
  return jsxs('section', {
    role: 'alert',
    className: 'tdc-alarm',
    children: [
      jsxs('strong', { children: [ALERT, jsx('span', { children: `${many ? `${s.g.name}: ` : ''}${w.stuckTitle(s.profiles.length, s.profiles[0], s.block.name)}` })] }),
      jsx('span', { children: stuckText(s, view) }),
      s.profiles.length > 4 && jsx('span', { className: 'tdc-soft', children: s.profiles.join(', ') }),
      s.go && jsx('div', { children: jsx(Act, { disabled: busy, onClick: () => void go(), children: busy ? w.wait : w.useName(called(s.block, s.go, view)) }) }),
      error && jsx('span', { className: 'tdc-err', children: error })
    ]
  })
}

function Settings({ view, onBack }) {
  const { w } = view
  const row = (title, why, control) => jsxs('label', {
    className: 'tdc-set', children: [jsxs('span', { children: [title, why && jsx('small', { children: why })] }), control]
  }, title)
  return jsxs(Page, {
    title: w.settings, w, onBack,
    children: [
      jsxs('div', {
        className: 'tdc-set',
        children: [jsx('span', { children: w.primary }), jsx('div', {
          className: 'tdc-modes', role: 'group', 'aria-label': w.primary,
          children: ['session', 'week'].map(primary => jsx('button', {
            type: 'button', 'aria-pressed': view.primary === primary, onClick: () => choose({ primary }), children: w[primary]
          }, primary))
        })]
      }, 'primary'),
      row(w.warn, w.warnWhy, jsx(Switch, { 'aria-label': w.warn, checked: view.warn, onCheckedChange: warn => choose({ warn }) })),
      row(w.byProfile, w.byProfileWhy, jsx(Switch, { 'aria-label': w.byProfile, checked: view.byProfile, onCheckedChange: byProfile => choose({ byProfile }) })),
      row(w.hide, w.hideWhy, jsx(Switch, { 'aria-label': w.hide, checked: view.hide, onCheckedChange: hide => choose({ hide }) })),
      jsxs('div', {
        className: 'tdc-set',
        children: [
          jsx('span', { children: w.language }),
          jsx(SegmentedControl, {
            options: [{ id: 'auto', label: w.auto_ }, { id: 'en', label: 'English' }, { id: 'pt', label: 'Português' }],
            value: view.language, onChange: language => choose({ language })
          })
        ]
      }, 'language')
    ]
  })
}

function Central({ got, on, onPick, view }) {
  const { w } = view
  const qc = useQueryClient()
  const many = got.length > 1
  const [page, setPage] = useState(null)
  const [sign, setSign] = useState(null)
  const [said, setSaid] = useState(null)
  const [busy, setBusy] = useState(false)
  const [reading, setReading] = useState(false)
  const [more, setMore] = useState(false)

  const names = shortNames(got.map(g => machineTitle(g, ownNames[g.id], w)))
  got.forEach((g, i) => { g.name = names[i] })
  const all = many && on === 'all'
  const chosen = all ? got : [got.find(g => g.id === on) || got.find(g => g.here) || got[0]]
  const targets = chosen.filter(g => g.look.data)
  const groups = merge(got)
  const stops = got.flatMap(g => matched(g.raw, g.blocks).map(s => ({ ...s, g })))
  const waiting = !groups.length && got.some(g => g.look.isPending)

  // Its reading decides where a smaller subscription goes: its own cards, or the line at the end.
  const small = groups.filter(x => x.cards.length && !ALWAYS.includes(x.id))
  const known = useQuery({
    queryKey: [ID, 'readable', small.map(x => `${x.id} ${x.cards[0].key}`).join()], enabled: small.length > 0, retry: false, refetchInterval: 120000,
    queryFn: () => Promise.all(small.map(async x => {
      const p = x.cards.flatMap(c => c.places).find(y => y.a.signed_in)
      const r = p && await qc.fetchQuery(limitsOf(p.block, p.a.id)).catch(() => null)
      return r && r.windows.length ? x.id : null
    }))
  })
  const quiet = small.filter(x => !stops.some(s => s.block.id === x.id) && !(known.data || []).includes(x.id))
  const shownGroups = groups.filter(x => more || !quiet.includes(x))

  // A sign-in goes on without this panel: opened again, it comes back to where it was.
  const open = got.find(g => going(g.look.data))
  const openGroup = open && groups.find(x => x.id === open.look.data.sign_in.provider)
  useEffect(() => { if (open && openGroup && !sign) setSign({ group: openGroup, provider: openGroup.id, id: open.id }) }, [open && open.id, !!openGroup, !sign])
  useEffect(() => { $signing.set(!!sign); return () => $signing.set(false) }, [!!sign])
  const at = sign && got.find(g => g.id === sign.id)
  // What the machine said before this sign-in began is about another one.
  const told = at && at.look.data && at.look.data.sign_in
  const heardOf = told && !sign.starting && !sign.error && told !== sign.before && (told.provider === sign.provider || told.phase === 'none') ? told : null
  const phase = heardOf && heardOf.phase
  useEffect(() => {
    if (phase === 'done') {
      setSaid({ text: heardOf.again ? w.backIn(view.hide ? mask(heardOf.name) : heardOf.name) : w.joined })
      void qc.invalidateQueries({ queryKey: limitsAt(at.at) })
    }
    if (['done', 'cancelled', 'none'].includes(phase)) setSign(null) // none: that Hermes restarted and lost it
  }, [phase])

  // Good news gives the line back to what is still wrong. "Undo" and failures stay.
  useEffect(() => {
    if (!said || said.back || said.bad) return undefined
    const t = setTimeout(() => setSaid(null), 5000)
    return () => clearTimeout(t)
  }, [said])

  async function heard(g, sign_in) {
    await qc.cancelQueries({ queryKey: lookOf(g.at), exact: true })
    qc.setQueryData(lookOf(g.at), old => old && { ...old, sign_in })
    void qc.invalidateQueries({ queryKey: lookOf(g.at), exact: true })
  }
  async function enter(group, g, a, as) {
    if (joinOn(group, g) === 'accounts') return host.navigate('/settings?tab=providers&pview=accounts')
    const next = { group, provider: group.id, id: g.id, a, as, before: g.look.data && g.look.data.sign_in }
    setSaid(null)
    setPage(null)
    setSign({ ...next, starting: true })
    try {
      const again = a && !a.signed_in ? { account: a.id } : {}
      await heard(g, (await call(g.at, '/sign-in', { provider: group.id, ...again })).sign_in)
      setSign(next)
    } catch (e) {
      setSign({ ...next, error: say(e, w) })
    }
  }
  function add(group) {
    const free = targets.filter(g => canJoin(group, g))
    if (free.length === 1) void enter(group, free[0])
    else setPage({ kind: 'where', group, free })
  }

  /** On each chosen machine that has the account. It says who changed, who still needs a sign-in and who failed. */
  async function use(group, card, name) {
    setBusy(true)
    setSaid(null)
    const spots = targets.map(g => spot(card, g)).filter(p => !p.full)
    const done = await Promise.all(spots.filter(p => p.go).map(async p => {
      const { block } = p.go
      const was = inUse(block)
      // Profiles split between accounts cannot be put back by choosing one for all of them.
      const back = was && was !== p.go.a && was.signed_in && !was.only && whole(block, was) ? { g: p.g, block, a: was, to: p.go.a.id } : null
      try { return { g: p.g, block, back, r: await change(qc, block, p.go.a, block.auto) } } catch (e) { return { g: p.g, e } }
    }))
    const ok = done.filter(x => x.r)
    const apart = [...new Set(ok.flatMap(x => x.r.apart || []))]
    const shut = spots.filter(p => !p.go && p.any && p.any.a.locked).map(p => p.g.name)
    const lack = spots.filter(p => !p.go && !shut.includes(p.g.name)).map(p => p.g.name)
    const mute = chosen.filter(g => !g.look.data)
    const old = mute.filter(g => g.look.error instanceof Failure && g.look.error.error.key === 'no_plugin')
    setSaid({
      at: Date.now(),
      bad: done.some(x => x.e),
      back: ok.length > 0 && ok.every(x => x.back) ? ok.map(x => x.back) : null,
      text: [
        ...done.filter(x => x.e).map(x => `${many ? `${x.g.name}: ` : ''}${say(x.e, w)}`),
        ok.length > 0 && (many ? w.nowUse(people(ok.map(x => x.g.name), w), ok.length, name) : w.nowOn(name)),
        lack.length > 0 && w.missing(people(lack, w)),
        shut.length > 0 && w.lockedOn(people(shut, w)),
        mute.length > old.length && w.noReply(people(mute.filter(g => !old.includes(g)).map(g => g.name), w)),
        ...old.map(g => `${g.name}: ${say(g.look.error, w)}`),
        apart.length > 0 && w.apart(people(apart, w)),
        ok.some(x => !x.block.live) && w.reopen
      ].filter(Boolean).join(' ')
    })
    setBusy(false)
  }
  /** Only over the change it belongs to: each machine is asked first, and one that changed since then is left alone. */
  async function undo(back) {
    setBusy(true)
    const all = await Promise.allSettled(back.map(async x => {
      const now = (await call(x.g.at, '/look')).providers.find(b => b.id === x.block.id)
      const a = now && inUse(now)
      if (!a || a.id !== x.to || !whole(now, a)) {
        void qc.invalidateQueries({ queryKey: stateOf(x.g.at) })
        throw new Failure({ key: 'moved' })
      }
      await change(qc, x.block, x.a, now.auto)
    }))
    const bad = all.flatMap((r, i) => (r.status === 'rejected' ? [`${many ? `${back[i].g.name}: ` : ''}${say(r.reason, w)}`] : []))
    const good = back.filter((x, i) => all[i].status === 'fulfilled').map(x => x.g.name)
    setSaid(bad.length ? { bad: true, text: [...bad, good.length > 0 && w.undoneOn(people(good, w))].filter(Boolean).join(' ') } : { text: w.undone })
    setBusy(false)
  }

  const again = list => () => { for (const g of list) { void g.look.refetch(); void g.watch.refetch() } }
  async function refresh() {
    setReading(true)
    await Promise.all(qc.getQueryCache().findAll({ queryKey: [ID, 'limits'] }).map(async x => {
      const [, , id, provider, account] = x.queryKey
      const g = got.find(y => (y.at ? y.at.id : '') === id)
      if (!g || !account || x.isDisabled()) return
      try {
        qc.setQueryData(x.queryKey, await call(g.at, `/limits?provider=${encodeURIComponent(provider)}&account=${encodeURIComponent(account)}&now=true`))
      } catch { /* the reading before stays */ }
    }))
    await Promise.all([...got.map(g => qc.invalidateQueries({ queryKey: stateOf(g.at) })), qc.invalidateQueries({ queryKey: [ID, 'summary'] })])
    setReading(false)
  }

  // One line for what matters most now. The rest is one click away.
  const mute = !all && chosen[0].look.isError ? chosen[0] : null
  const stop = stops.find(s => chosen.includes(s.g)) || stops[0]
  const blind = chosen.filter(g => g.watch.isError && !g.watch.data && !g.look.isError)
  const notice = chosen.map(g => g.notice).find(Boolean)
  // The account changed again, here or elsewhere: what the line said is no longer so, and there is nothing to undo.
  const past = !!said && !!said.back && !busy && said.back.some(x => {
    const g = got.find(y => y.id === x.g.id)
    // Only a reading made after the change can tell: the one before it may still be on its way to the screen.
    const block = g && g.look.dataUpdatedAt > said.at && g.blocks.find(b => b.id === x.block.id)
    return !!block && (inUse(block) || {}).id !== x.to
  })
  useEffect(() => { if (past) setSaid(null) }, [past])
  let line
  if (said && !past) line = { text: said.text, bad: said.bad, act: said.back && [w.undo, () => void undo(said.back)] }
  else if (mute) {
    const who = [...new Set(mute.raw.flatMap(s => s.profiles))]
    line = { text: say(mute.look.error, w) + (who.length ? ` ${w.stuckBar(who.length)}: ${people(who, w)}.` : ''), bad: true, act: [w.retry, again([mute])] }
  } else if (stop) {
    const who = stop.block.total > 1 ? people(stop.profiles, w) : many ? '' : stop.profiles[0]
    line = { text: w.stoppedAt(many ? stop.g.name : '', who, stop.block.name, when(stop.back, view)), bad: true, act: [w.see, () => setPage({ kind: 'alerts' })] }
  } else if (blind.length) line = { text: w.blind, bad: true, act: [w.retry, again(blind)] }
  else if (notice) line = { text: say(notice, w), bad: notice.key !== 'recovered' }
  else if (chosen.some(g => g.look.data && g.look.data.damaged)) line = { text: w.damaged, bad: true }
  else if (quiet.length) line = more ? { text: '', act: [w.fewer, () => setMore(false)] } : { text: w.also(quiet.map(x => x.name).join(', ')), act: [w.seeAll, () => setMore(true)] }
  else line = { text: '' }

  const group = page && page.id && groups.find(x => x.id === page.id)
  const card = group && group.cards.find(c => c.key === page.card)
  const back = () => setPage(null)
  let over = null
  if (sign && at) over = jsx(Sign, { sign, told: heardOf, g: at, many, view, onStart: (...x) => void enter(...x), onSaid: heard, onClose: () => setSign(null) })
  else if (page && page.kind === 'settings') over = jsx(Settings, { view, onBack: back })
  else if (page && page.kind === 'change' && group && changing(group, targets).length) {
    over = jsx(Change, { group, targets, view, onBack: back, onDone: () => { setPage(null); setSaid({ text: w.chgSaved }) } }, group.id)
  } else if (page && page.kind === 'alerts' && stops.length) over = jsx(Page, { title: w.alerts, w, onBack: back, children: stops.map(s => jsx(Alarm, { s, many, view }, `${s.g.id} ${s.block.id} ${s.account}`)) })
  else if (page && page.kind === 'where') {
    over = jsx(Page, {
      title: w.signTitle(page.group.name, ''), w, onBack: back,
      children: jsxs('div', { className: 'tdc-ask', children: [w.where, jsx('div', { children: page.free.map(g => jsx(Act, { quiet: true, onClick: () => void enter(page.group, g), children: g.name }, g.id)) })] })
    })
  } else if (card) over = jsx(Details, { group, card, targets, many, view, onBack: back }, card.key)

  const pick = id => () => { setSaid(null); onPick(id) }
  return jsxs('div', {
    className: 'tdc tdc-pop',
    children: [
      jsx('style', { children: CSS }),
      jsxs('div', {
        className: 'tdc-stage',
        children: [
          jsxs('div', {
            className: 'tdc-main', style: over ? { visibility: 'hidden' } : undefined, 'aria-hidden': over ? true : undefined,
            children: [
              many && jsxs('div', {
                className: 'tdc-macs', role: 'group', 'aria-label': w.machine,
                children: [
                  jsxs('button', { type: 'button', className: 'tdc-mac', 'aria-pressed': all, onClick: pick('all'), children: [jsx('span', { className: 'tdc-l', children: LAPTOPS }), jsx('b', { children: w.all })] }, 'all'),
                  ...got.map(g => jsx(Tile, { g, name: g.name, on: !all && g === chosen[0], onPick: pick(g.id), view }, g.id))
                ]
              }),
              !groups.length && !waiting ? null : jsx('div', {
                className: 'tdc-two',
                children: waiting ? [0, 1].map(i => jsxs('section', { children: [jsx('div', { className: 'tdc-tit' }), jsx(Skeleton, { className: 'tdc-ct' }), jsx(Skeleton, { className: 'tdc-ct' })] }, i))
                  : shownGroups.map(x => jsx(Section, {
                    group: x, targets, view, mute: quiet.includes(x), onAdd: add, onChange: y => { setSaid(null); setPage({ kind: 'change', id: y.id }) },
                    children: x.cards.map(c => jsx(Card, {
                      group: x, card: c, targets, got, many, all, busy, view, halted: stops.filter(s => s.block.id === x.id && targets.includes(s.g)),
                      onUse: (...y) => void use(...y), onEnter: (...y) => void enter(...y), onOpen: (id, key) => setPage({ id, card: key }), onFail: text => setSaid({ bad: true, text })
                    }, c.key))
                  }, x.id))
              })
            ]
          }),
          over
        ]
      }),
      jsxs('div', {
        className: 'tdc-foot',
        children: [
          jsx('span', { className: `tdc-msg${line.bad ? ' tdc-bad' : ''}`, role: line.bad ? 'alert' : 'status', title: line.text, children: line.text }),
          line.act && !over && jsx(Act, { quiet: true, disabled: busy, onClick: line.act[1], children: line.act[0] }),
          jsx('span', {
            className: 'tdc-modes', role: 'group', 'aria-label': w.show,
            children: ['left', 'used'].map(show => jsx('button', { type: 'button', 'aria-pressed': view.show === show, onClick: () => choose({ show }), children: w[show] }, show))
          }),
          jsx(Icon, { label: w.refresh, disabled: reading, 'aria-busy': reading, onClick: () => void refresh(), children: REFRESH }),
          jsx(Icon, { label: w.settings, disabled: !!sign, onClick: () => setPage(page && page.kind === 'settings' ? null : { kind: 'settings' }), children: GEAR })
        ]
      })
    ]
  })
}

const ALONE = [{ id: '', here: true, kind: 'local', label: '' }]
export function Wallet() {
  const view = useView()
  const machines = useMachines()
  const [on, setOn] = useState('')
  return jsx(Gather, { list: machines.length ? machines : ALONE, on, children: got => jsx(Central, { got, on, onPick: setOn, view }) })
}

const MARK = jsx('svg', {
  viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round', strokeLinejoin: 'round',
  'aria-hidden': true, style: { width: 12, height: 12, display: 'block', flex: 'none' },
  children: [
    jsx('rect', { x: 3, y: 9, width: 18, height: 11, rx: 2.5 }, 'a'), jsx('path', { d: 'M6 5.5h12' }, 'b'), jsx('path', { d: 'M7 15h5' }, 'c')
  ]
})

const $signing = atom(false)

/** The bar's own menu closes as soon as the window loses the focus, and a sign-in goes through the browser. This panel
 *  closes on a click outside or Escape; in the middle of a sign-in, only on Escape or on the bar. */
export function Pill() {
  const [open, setOpen] = useState(false)
  const [tip, setTip] = useState(false)
  return jsxs(Popover, {
    open, onOpenChange: setOpen,
    children: [
      jsx(TooltipProvider, {
        delayDuration: 0,
        children: jsxs(Tooltip, {
          open: tip && !open, onOpenChange: setTip,
          children: [
            jsx(TooltipTrigger, {
              asChild: true,
              children: jsx(PopoverTrigger, {
                asChild: true,
                children: jsxs('button', {
                  type: 'button',
                  className: 'inline-flex h-full items-center gap-1 rounded-none px-1.5 text-[0.6875rem] text-(--ui-text-tertiary) transition-colors hover:bg-(--chrome-action-hover) hover:text-foreground',
                  children: [MARK, jsx('span', { className: 'truncate text-muted-foreground/80', children: jsx(Bar, {}) })]
                })
              })
            }),
            jsx(TooltipContent, { children: jsx(Summary, {}) })
          ]
        })
      }),
      jsx(PopoverContent, {
        align: 'end', side: 'top', sideOffset: 8, variant: 'menu', className: 'w-auto border-(--ui-stroke-secondary) p-0',
        onFocusOutside: e => e.preventDefault(),
        onPointerDownOutside: e => { if ($signing.get()) e.preventDefault() },
        onEscapeKeyDown: e => { if (e.target && e.target.closest && e.target.closest('.tdc-ren')) e.preventDefault() },
        children: jsx(Wallet, {})
      })
    ]
  })
}

export default {
  id: ID,
  name: 'Hermes Switchboard',
  description: 'Subscription limits on the status bar, and one click to change account in every profile.',
  register(ctx) {
    rest = ctx.rest
    storage = ctx.storage
    // 1.x kept only "usado" or "falta".
    const old = storage.get('mostra', null)
    $prefs.set({ ...DEFAULTS, ...(old === 'falta' ? { show: 'left' } : {}), ...storage.get('prefs', {}) })
    ctx.register({
      id: 'atalho',
      area: STATUSBAR_AREAS.right,
      order: 40,
      data: {
        id: ID,
        toggleLabel: WORDS[language($prefs.get())].accounts,
        render: Pill
      }
    })
  }
}
