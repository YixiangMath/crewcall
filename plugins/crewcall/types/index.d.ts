export type Card = {
  sessionId: string
  name: string
  role: 'hub' | 'lead' | 'engineer'
  team: string
  lead: string
  task: string
  emoji: string
  svg: string
  seenMs: number
}

export type Team = { id: string; name: string }

export type Company = { state: 'loading' | 'none' | 'ready'; name: string; owner: string; home: string; folders: string[]; teams: Team[] }

export type Tab = 'crew' | 'person' | 'channel' | 'waiting'

export type View = { tab: Tab; person: string }

export type Waiting = { team: string; items: string[] }

export type Files = {
  channel: string[]
  waiting: Waiting[]
  reports: Record<string, string>
  reportAt: Record<string, number>
  log: string[]
  isLive: boolean
}

declare module 'claude-code' {
  interface PluginState {
    crewcall: {
      company: Shaped<Company>
      cards: Shaped<Card[]>
      view: Shaped<View>
      files: Shaped<Files>
    }
  }
}
