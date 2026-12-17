import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Card, Company, Files, Tab, Team, View } from '../types'

// The crew pane: a small widget with everyone's face, and a full view with the org, work logs, reports and the channel.
// It only reads the company's files; the Python hooks and the crewcall command write them.

const PANE = 'crewcall'
const TICK_MS = 20000
const WEEK_MS = 7 * 24 * 60 * 60 * 1000
const CAP = 16384
const CHANNEL_LINES = 30
const LOG_LINES = 40

const NO_COMPANY: Company = { state: 'loading', name: '', owner: '', home: '', folders: [], teams: [] }
const NO_FILES: Files = { channel: [], waiting: [], reports: {}, reportAt: {}, log: [], isLive: false }

const company = atom({ plugin: 'crewcall', key: 'company' } as const, NO_COMPANY, { shape: 'company-1' })
const cards = atom({ plugin: 'crewcall', key: 'cards' } as const, [], { shape: 'cards-1' })
const view = atom({ plugin: 'crewcall', key: 'view' } as const, { tab: 'crew', person: '' }, { shape: 'view-1' })
const files = atom({ plugin: 'crewcall', key: 'files' } as const, NO_FILES, { shape: 'files-1' })

const textCache = new Map<string, { mtimeMs: number; size: number; text: string }>()
const signatures = new Map<string, string>()
let isBusy = false

const text = (v: unknown) => (typeof v === 'string' ? v : '')
const isName = (name: string) => /^[^\W\d_][\w'-]{0,23}$/u.test(name) || /^\p{L}[\p{L}\p{N}'-]{0,23}$/u.test(name)
const isTeam = (team: string) => /^[a-z][a-z0-9-]{0,31}$/.test(team)
const safeSvg = (svg: string) =>
  svg.startsWith('<svg') && svg.length < CAP && !/script|href=|on[a-z]+=/i.test(svg) ? svg : ''

async function readText($: EngineInterface, path: string, from: 'head' | 'tail' = 'head') {
  const st = await $.fs.stat(path).catch(() => null)
  if (st == null || st.kind !== 'file') return ''
  const hit = textCache.get(path)
  if (hit && hit.mtimeMs === st.mtimeMs && hit.size === st.size) return hit.text

  const offset = from === 'tail' ? Math.max(0, st.size - CAP) : 0
  let body = st.size > 0 ? await $.fs.read(path, { offset, length: Math.min(CAP, st.size - offset) }).catch(() => '') : ''
  if (offset > 0) body = body.slice(body.indexOf('\n') + 1)
  textCache.set(path, { mtimeMs: st.mtimeMs, size: st.size, text: body })

  return body
}

async function store<T>(key: string, value: T, write: () => Promise<unknown>) {
  const sig = JSON.stringify(value)
  if (signatures.get(key) === sig) return
  signatures.set(key, sig)
  await write()
}

async function loadCompany($: EngineInterface): Promise<Company> {
  const own = await $.env.get('CREWCALL_HOME')
  const user = (await $.env.get('HOME')) ?? ''
  const home = (own ?? `${user}/.crewcall`).replace(/^~(?=\/|$)/, user)
  let next: Company = { ...NO_COMPANY, state: 'none', home }
  try {
    const raw = JSON.parse(await $.fs.read(`${home}/config.json`)) as {
      company?: unknown
      owner?: { name?: unknown }
      folders?: unknown[]
      teams?: { id?: unknown; name?: unknown }[]
    }
    const teams: Team[] = (raw.teams ?? [])
      .map(t => ({ id: text(t.id), name: text(t.name) || text(t.id) }))
      .filter(t => isTeam(t.id))
    const folders = (raw.folders ?? []).map(f => text(f).replace(/^~(?=\/|$)/, user).replace(/\/+$/, '')).filter(f => f !== '')
    next = { state: 'ready', name: text(raw.company) || 'My company', owner: text(raw.owner?.name) || 'you', home, folders, teams }
  } catch {}
  await store('company', next, () => update($, company, () => next))

  return next
}

async function loadCards($: EngineInterface, home: string) {
  const found = await $.fs.list(`${home}/crew`).catch(() => [])
  const list: Card[] = []
  for (const f of found) {
    if (f.kind !== 'file' || !f.name.endsWith('.json')) continue
    try {
      const raw = JSON.parse(await readText($, `${home}/crew/${f.name}`)) as Record<string, unknown>
      const role = text(raw.role)
      if (!isName(text(raw.name))) continue
      list.push({
        sessionId: text(raw.sessionId),
        name: text(raw.name),
        role: role === 'hub' || role === 'lead' ? role : 'engineer',
        team: text(raw.team),
        lead: text(raw.lead),
        task: text(raw.task),
        emoji: text(raw.emoji).slice(0, 8),
        svg: safeSvg(text(raw.svg)),
        // to the hour: a busy session touches its card on every prompt
        seenMs: Math.floor(f.mtimeMs / 3600000) * 3600000,
      })
    } catch {}
  }
  list.sort((a, b) => a.name.localeCompare(b.name))
  await store('cards', list, () => update($, cards, () => list))

  return list
}

/** the bullets under "Waiting on <owner>" in a team's report */
function waitingIn(report: string, owner: string) {
  const items: string[] = []
  let isIn = false
  for (const line of report.split('\n')) {
    const heading = /^#{1,3}\s+(.*)$/.exec(line)
    if (heading) isIn = (heading[1] ?? '').trim().toLowerCase() === `waiting on ${owner.toLowerCase()}`
    else if (isIn && /^\s*[-*]\s+/.test(line)) {
      const item = line.replace(/^\s*[-*]\s+/, '').trim()
      if (!/^(none|nothing)\b.{0,8}$/i.test(item)) items.push(item)
    }
  }

  return items
}

async function loadFiles($: EngineInterface, co: Company, people: Card[]) {
  const bullets = (body: string, count: number) => body.split('\n').filter(l => l.startsWith('- ')).slice(-count).reverse()
  const reports: Record<string, string> = {}
  const reportAt: Record<string, number> = {}
  for (const team of ['hub', ...co.teams.map(t => t.id)]) {
    const path = `${co.home}/teams/${team}/report.md`
    reports[team] = await readText($, path)
    reportAt[team] = textCache.get(path)?.mtimeMs ?? 0
  }
  const { person } = await read($, view)
  const who = people.find(c => c.sessionId === person)
  let isLive = false
  try {
    const st = await $.fs.stat(`${co.home}/meetings/live.json`)
    isLive = (await $.clock.now()) - st.mtimeMs < 30000 && !/"ended": true/.test(await $.fs.read(`${co.home}/meetings/live.json`))
  } catch {}
  const next: Files = {
    channel: bullets(await readText($, `${co.home}/channel.md`, 'tail'), CHANNEL_LINES),
    waiting: Object.entries(reports).map(([team, r]) => ({ team, items: waitingIn(r, co.owner) })).filter(w => w.items.length > 0),
    reports,
    reportAt,
    log: who ? bullets(await readText($, `${co.home}/logs/${who.name}.md`, 'tail'), LOG_LINES) : [],
    isLive,
  }
  await store('files', next, () => update($, files, () => next))
}

async function refresh($: EngineInterface, isForced = false) {
  if (isBusy) return
  isBusy = true
  try {
    if (!isForced && !(await $.ui.panes()).some(p => p.id === PANE && p.isPlaced)) return
    const co = await loadCompany($)
    if (co.state === 'ready') await loadFiles($, co, await loadCards($, co.home))
  } catch (err) {
    $.ui.log(`crewcall: ${String(err)}`)
  } finally {
    isBusy = false
  }
}

const ago = (now: number, at: number) => {
  const min = Math.max(0, Math.round((now - at) / 60000))
  if (at <= 0) return 'not written yet'
  if (min < 2) return 'just now'
  if (min < 60) return `${min} min ago`
  const h = Math.round(min / 60)
  return h < 48 ? `${h} h ago` : `${Math.round(h / 24)} d ago`
}

const called = (c: Card) => `${c.emoji ? `${c.emoji} ` : ''}${c.role === 'engineer' ? c.name : c.name.toUpperCase()}`

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'crew', description: 'Show your crew: who is here, what they did and what waits on you' })
    // it opens by itself only for the company's own sessions
    const co = await loadCompany($).catch(() => NO_COMPANY)
    if (co.folders.some(f => e.cwd === f || e.cwd.startsWith(`${f}/`))) {
      void $.ui.open({ id: PANE, title: 'Crew', placement: 'widget' })
      void refresh($, true)
    }
    $.clock.every(TICK_MS, () => void refresh($))

    return next(e)
  })

  on('command.run', { command: 'crew' }, async $ => {
    await $.ui.open({ id: PANE, title: 'Crew' })
    await refresh($, true)

    return { text: 'Your crew is in the side pane.' }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const els = $.ui.resolve(e)
    const { Box, Text, Button, Select, Markdown } = els
    const Svg = 'Svg' in els ? els.Svg : undefined
    const co = await read($, company)
    const now = await $.clock.now()
    const people = (await read($, cards)).filter(c => now - c.seenMs < WEEK_MS)

    if (co.state !== 'ready' || people.length === 0) {
      const hint =
        co.state === 'loading' ? 'Loading your crew.'
        : co.state === 'none' ? 'No company yet. Run /crewcall:setup to start one.'
        : 'Nobody is here yet. Sessions in your project folders join on their next prompt.'
      return (
        <Box padding={1}>
          <Text dimColor>{hint}</Text>
        </Box>
      )
    }

    const face = (c: Card, size: number) =>
      Svg && c.svg ? <Svg source={c.svg} alt="" width={size} height={size} /> : <Text>{c.emoji || c.name.slice(0, 1)}</Text>
    const hub = people.filter(c => c.role === 'hub')
    const teams = [...co.teams, ...[...new Set(people.map(c => c.team))].filter(t => t !== 'hub' && !co.teams.some(x => x.id === t)).map(id => ({ id, name: id }))]
      .map(t => ({
        ...t,
        leads: people.filter(c => c.team === t.id && c.role === 'lead'),
        engineers: people.filter(c => c.team === t.id && c.role === 'engineer'),
      }))
      .filter(t => t.leads.length + t.engineers.length > 0)

    if (e.props.placement === 'widget') {
      return (
        <Box flexDirection="column" gap={1} alignItems="flex-start">
          {hub.map(c => (
            <Box key={c.sessionId} flexDirection="row" gap={1} alignItems="center">
              {face(c, 22)}
              <Text size="footnote" weight="bold">{c.name}</Text>
            </Box>
          ))}
          {teams.map(t => (
            <Box key={t.id} flexDirection="row" gap={1} alignItems="center">
              {t.leads.map(c => face(c, 22))}
              <Text size="footnote" weight="bold">{t.leads[0]?.name ?? t.name}</Text>
              {t.engineers.map(c => face(c, 16))}
            </Box>
          ))}
        </Box>
      )
    }

    const selected = await read($, view)
    const data = await read($, files)
    const person = people.find(c => c.sessionId === selected.person)
    const tab: Tab = selected.tab === 'person' && !person ? 'crew' : selected.tab
    const waitingCount = data.waiting.reduce((n, w) => n + w.items.length, 0)
    const teamName = (id: string) => (id === 'hub' ? 'Hub' : (co.teams.find(t => t.id === id)?.name ?? id))
    const go = async (next: View) => {
      await update($, view, () => next)
      await loadFiles($, co, people)
    }

    const row = (c: Card, size: number, indent: number) => (
      <Box key={c.sessionId} paddingLeft={indent}>
        <Button key={`open-${c.name}`} plain label={c.name} onPress={() => go({ tab: 'person', person: c.sessionId })}>
          <Box flexDirection="row" gap={1} alignItems="center">
            {face(c, size)}
            <Box flexDirection="column">
              <Text weight="bold">{called(c)}</Text>
              <Text size="caption" dimColor>{c.task || teamName(c.team)}</Text>
            </Box>
          </Box>
        </Button>
      </Box>
    )

    const crewView = () => (
      <Box flexDirection="column" gap={1} alignItems="flex-start">
        {hub.map(c => row(c, 40, 0))}
        {teams.map(t => (
          <Box key={t.id} flexDirection="column" gap={1} alignItems="flex-start">
            <Text size="caption" dimColor>{`${t.name}, report ${ago(now, data.reportAt[t.id] ?? 0)}`}</Text>
            {t.leads.map(c => row(c, 32, 0))}
            {t.engineers.map(c => row(c, 22, t.leads.length > 0 ? 4 : 0))}
          </Box>
        ))}
      </Box>
    )

    const personView = (c: Card) => (
      <Box flexDirection="column" gap={1} alignItems="flex-start">
        <Box flexDirection="row" gap={1} alignItems="center">
          {face(c, 40)}
          <Box flexDirection="column">
            <Text size="heading" weight="bold">{called(c)}</Text>
            <Text size="caption" dimColor>{[teamName(c.team), c.task].filter(Boolean).join(', ')}</Text>
          </Box>
        </Box>
        <Text weight="bold">Work log</Text>
        {data.log.length > 0 ? <Markdown text={data.log.join('\n')} /> : <Text dimColor>Nothing logged yet.</Text>}
        {c.role !== 'engineer' && (data.reports[c.team] ?? '').trim() !== '' && <Markdown text={data.reports[c.team] ?? ''} />}
      </Box>
    )

    return (
      <Box flexDirection="column" gap={2} padding={1} alignItems="flex-start">
        {data.isLive && <Text weight="bold">📞 A standup is live</Text>}
        <Box flexDirection="row" gap={1} alignItems="center">
          <Select
            key="show"
            label="Show"
            options={[
              { value: 'crew', label: co.name },
              ...(person ? [{ value: 'person', label: person.name }] : []),
              { value: 'channel', label: 'Channel' },
              { value: 'waiting', label: `Waiting on ${co.owner} (${waitingCount})` },
            ]}
            value={tab}
            onSelect={value => go({ tab: value as Tab, person: selected.person })}
          />
          {tab === 'person' && (
            <Button key="back" dimColor onPress={() => go({ tab: 'crew', person: '' })}>
              ← Crew
            </Button>
          )}
        </Box>
        {tab === 'crew' && crewView()}
        {tab === 'person' && person && personView(person)}
        {tab === 'channel' &&
          (data.channel.length > 0 ? <Markdown text={data.channel.join('\n')} /> : <Text dimColor>Nothing in the channel yet.</Text>)}
        {tab === 'waiting' &&
          (waitingCount > 0 ? (
            <Markdown text={data.waiting.map(w => `**${teamName(w.team)}**\n${w.items.map(i => `- ${i}`).join('\n')}`).join('\n\n')} />
          ) : (
            <Text dimColor>{`Nothing is waiting on ${co.owner}.`}</Text>
          ))}
      </Box>
    )
  })
}
