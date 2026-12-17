import type { On } from 'claude-code'
import { expect, mock, test } from 'claude-code/testing'

const HOME = '/home/sam'
const ROOT = `${HOME}/.crewcall`
const NOW = 2_000_000_000

const card = (sessionId: string, name: string, team: string, role: string, lead: string, task: string) =>
  JSON.stringify({ sessionId, name, team, role, lead, task, emoji: '', svg: '' })

const COMPANY: Record<string, string> = {
  [`${ROOT}/config.json`]: JSON.stringify({
    company: 'Paper Planes',
    owner: { name: 'Sam' },
    folders: ['~/code'],
    teams: [{ id: 'web', name: 'Web' }, { id: 'api', name: 'Api' }],
  }),
  [`${ROOT}/crew/a.json`]: card('a', 'Ada', 'hub', 'hub', '', 'launch'),
  [`${ROOT}/crew/g.json`]: card('g', 'Grace', 'web', 'lead', 'Ada', 'checkout'),
  [`${ROOT}/crew/o.json`]: card('o', 'Otto', 'web', 'engineer', 'Grace', 'mobile menu'),
  [`${ROOT}/crew/broken.json`]: '{ not json',
  [`${ROOT}/channel.md`]: '# The company channel\n\n- 01-02 10:00 · Ada (Hub): first\n- 01-02 10:05 · Otto (Web): the menu test was flaky\n',
  [`${ROOT}/teams/web/report.md`]: '# Report\n\n## Now\n- checkout\n\n## Waiting on Sam\n- Pick the launch date.\n\n## Risks\n- none\n',
  [`${ROOT}/teams/api/report.md`]: '# Report\n\n## Waiting on Sam\n- None.\n',
  [`${ROOT}/logs/Otto.md`]: '# Otto · work log\n\n- 01-02 09:00 · started the menu\n- 01-02 11:00 · menu opens on phones\n',
}

const world = (on: On, files: Record<string, string>) => {
  const clock = mock.clock(on, { now: NOW })
  mock.env(on, { HOME })
  const opened: string[] = []
  on('command.register', () => ({ value: { command: 'crew' } }))
  on('ui.open', (_, e) => {
    opened.push(e.placement ?? 'pane')
    return { value: { isPlaced: true } }
  })
  on('ui.panes', () => ({ value: [{ id: 'crewcall', title: 'Crew', isShown: true, isFocused: false, isPlaced: true }] }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('fs.stat', (_, e) => {
    const body = files[e.path]
    if (body == null) throw new Error('ENOENT')
    return { value: { kind: 'file', size: body.length, mtimeMs: NOW - 60_000, isLink: false } }
  })
  on('fs.read', (_, e) => {
    const body = files[e.path]
    if (body == null) throw new Error('ENOENT')
    const from = e.offset ?? 0
    return { value: body.slice(from, from + (e.length ?? body.length)) }
  })
  on('fs.list', (_, e) => ({
    value: Object.keys(files)
      .filter(p => p.startsWith(`${e.path}/`) && !p.slice(e.path.length + 1).includes('/'))
      .map(p => ({ name: p.slice(e.path.length + 1), kind: 'file' as const, size: 1, mtimeMs: NOW - 60_000, isLink: false })),
  }))
  return { clock, opened }
}

const pane = (surface: 'desktop' | 'terminal', placement: 'widget' | 'dock') =>
  ({
    plugin: 'crewcall',
    component: 'Pane',
    requestId: 'crewcall',
    surface,
    props: { title: 'Crew', isFocused: false, bodyColumns: 60, placement, scroll: { offset: 0, bodyRows: 40 }, view: {} },
  }) as const

const start = (cwd: string) => ({ cwd, surface: 'desktop', isInteractive: true }) as const

test('a session in a company folder opens the widget by itself', async ($, on) => {
  const { clock, opened } = world(on, COMPANY)
  await $.session.start(start(`${HOME}/code/shop`))
  await clock.settle()
  expect(opened).toEqual(['widget'])
})

test('sessions elsewhere, and people without a company, see nothing', async ($, on) => {
  const { clock, opened } = world(on, COMPANY)
  await $.session.start(start(`${HOME}/codebase`))
  await clock.settle()
  expect(opened).toEqual([])
})

for (const surface of ['desktop', 'terminal'] as const) {
  test(`the ${surface} pane shows the crew, a work log and what waits on the owner`, async ($, on) => {
    const { clock } = world(on, COMPANY)
    await $.session.start(start(`${HOME}/code/shop`))
    await clock.settle()
    const ui = await $.ui.mount(pane(surface, 'dock'))

    expect(await ui.find({ type: 'Text', text: 'ADA' })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: 'mobile menu' })).toBeDefined()
    const show = await ui.find({ type: 'Select', key: 'show' })
    expect((show?.props.options as { label: string }[]).map(o => o.label)).toContain('Waiting on Sam (1)')

    await ui.press({ key: 'open-Otto' })
    const log = await ui.find({ type: 'Markdown', text: /menu opens on phones/ })
    expect(log?.text.indexOf('opens')).toBeLessThan(log?.text.indexOf('started') ?? -1)

    await ui.select({ key: 'show', value: 'waiting' })
    const waiting = await ui.find({ type: 'Markdown', text: /Pick the launch date/ })
    expect(waiting?.text).not.toContain('None')

    await ui.select({ key: 'show', value: 'channel' })
    expect(await ui.find({ type: 'Markdown', text: /menu test was flaky/ })).toBeDefined()
    await ui.unmount()
  })
}

test('the widget stays a glance', async ($, on) => {
  const { clock } = world(on, COMPANY)
  await $.session.start(start(`${HOME}/code/shop`))
  await clock.settle()
  const ui = await $.ui.mount(pane('desktop', 'widget'))
  expect(await ui.find({ type: 'Text', text: 'Grace' })).toBeDefined()
  expect(await ui.findAll({ type: 'Button' })).toHaveLength(0)
  await ui.unmount()
})

test('without a company it says how to start one', async ($, on) => {
  const { clock } = world(on, {})
  await $.session.start(start(HOME))
  await clock.settle()
  const ui = await $.ui.mount(pane('terminal', 'dock'))
  expect(await ui.find({ type: 'Text', text: /crewcall:setup/ })).toBeDefined()
  await ui.unmount()
})
