// The demo standup with no server: room.html's requests to /api/... are answered here, in the page.
// It is room.py and demo_room.py in JavaScript, cut down to what the demo uses. build.py puts it in front of room.html.
// Nothing leaves the page: no requests, no model, no microphone. Voices are the browser's own, or none with ?voice=off.
'use strict';
(function () {
  const L = "\\p{L}\\p{N}_";  // Python's \w
  const now = () => Date.now() / 1000;
  const sleep = s => new Promise(r => setTimeout(r, s * 1000));
  const escape = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const words = list => new RegExp(`(?<![${L}])(${list.map(w => escape(w.trim())).join('|')})(?![${L}])`, 'iu');
  const clock = t => { const d = new Date(t * 1000), p = n => String(n).padStart(2, '0'); return `${p(d.getHours())}:${p(d.getMinutes())}`; };
  const day = t => { const d = new Date(t * 1000), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${clock(t)}`; };

  // voices.spoken: what is read aloud
  function spoken(text) {
    let t = text.replace(/https?:\/\/\S+/g, '');
    t = t.trim().replace(/\s*\n+\s*[-•*]?\s*/g, '. ');
    t = t.replace(/([.!?:])\.\s/g, '$1 ');
    t = t.replace(/`([^`]*)`/g, '$1');
    t = t.replace(new RegExp(`\\b[${L}-]+#\\d+\\b|#\\d+`, 'gu'), '');
    t = t.replace(/[*_#>]+(?=\S)|(?<=\S)[*_]+/g, '');
    return t.replace(/\s+/g, ' ').trim();
  }

  // voices.Browser and voices.Text
  const BROWSER = {name: "your system's voices", hears: false, inPage: true, voices: Array.from({length: 12}, (_, i) => String(i)), secs: t => 1.5 + spoken(t).length / 13};
  const TEXT = {name: 'text only', hears: false, inPage: false, voices: [], secs: t => Math.min(2.5, 0.4 + t.length / 120)};

  class Room {
    constructor(D, voice) {
      this.D = D; this.config = D.config; this.voice = voice;
      this.owner = this.config.owner.name;
      this.people = Object.fromEntries(D.people.map(c => [c.name, c]));
      this.invited = D.invited;
      const hub = D.people.find(c => c.role === 'hub' && this.invited.includes(c.name));
      const lead = D.people.find(c => c.role === 'lead' && this.invited.includes(c.name));
      this.host = hub ? hub.name : lead ? lead.name : this.invited[0] || '';
      this.topics = {};
      for (const t of this.config.teams) {
        const ld = D.people.find(c => c.role === 'lead' && c.team === t.id), w = (t.topics || []).filter(x => x.trim());
        if (ld && w.length) this.topics[ld.name] = words(w);
      }
      this.lookup = {};
      for (const c of D.people) for (const w of [c.name, ...(c.aliases || [])]) if (!(w.toLowerCase() in this.lookup)) this.lookup[w.toLowerCase()] = c.name;
      this.everyoneWords = words([...D.everyone, ...this.config.meeting.everyoneWords]);
      this.skipRx = new RegExp(`^(?:${D.skip})$`, 'i');
      this.endRx = new RegExp(D.end, 'i');
      const names = [this.host, ...Object.keys(this.people).filter(n => n !== this.host)];
      this.voiceOf = Object.fromEntries(names.map((n, i) => [n, voice.voices.length ? voice.voices[i % voice.voices.length] : null]));
      this.lines = []; this.audio = {}; this.pending = []; this.current = null;
      this.asks = {}; this.inside = {}; this.unasked = {}; this.removed = new Set(); this.notes = [];
      this.floor = ''; this.phase = 'Getting ready';
      this.ownerLast = 0; this.ownerTalkingUntil = 0;
      this.voiceReady = this.ended = this.ending = this.finishing = false;
      this.closingAt = null; this.minutes = null; this.minutesText = '';
      this.pageAt = 0; this.began = now();
    }

    who(name) { return this.lookup[(name || '').trim().toLowerCase()]; }

    called(text, anywhere = false) {
      const m = text.match(new RegExp(`^\\s*(?:(?:ok(?:ay)?|so|and|hey)[,:]?\\s+)?@?([${L}'-]+)\\s*[,:،]`, 'iu'));
      if (m && this.who(m[1])) return [this.who(m[1])];
      const found = [];
      if (anywhere) {
        for (const w of text.match(new RegExp(`[${L}'-]+`, 'gu')) || []) {
          const c = w[0], n = (c !== c.toLowerCase() || c.toLowerCase() === c.toUpperCase()) ? this.who(w) : null;
          if (n && !found.includes(n)) found.push(n);
        }
      }
      return found;
    }

    add(who, text, kind, to = null, answers = null) {
      const ts = now(), line = {id: this.lines.length + 1, ts, who, text, kind, to: to && to.length ? to : null, answers, heard: kind === 'say' ? null : ts};
      this.lines.push(line);
      if (kind === 'say') this.pending.push(line.id);
      return line;
    }

    play() {
      const t = now();
      for (const id of this.pending) if (this.voiceReady && !(id in this.audio)) this.audio[id] = this.voice.secs(this.lines[id - 1].text);
      if (this.current && t >= this.current.end) this.current = null;
      if (!this.current && this.pending.length && t >= this.ownerTalkingUntil && this.pending[0] in this.audio) {
        const lid = this.pending.shift(), secs = this.audio[lid], line = this.lines[lid - 1];
        line.heard = t;
        const aloud = this.voice.inPage && t - this.pageAt < 3;
        this.current = {id: lid, who: line.who, end: t + (aloud ? secs * 2 + 5 : secs), audio: false,
          speak: aloud ? {text: spoken(line.text), voice: this.voiceOf[line.who]} : null};
      }
    }

    spoken(lid) { if (this.current && this.current.id === lid && this.current.speak) this.current.end = now() + 0.3; }
    skip() { if (this.current && this.current.who !== this.host) this.current.end = now(); }
    busy() { return Boolean(this.current || this.pending.length || now() < this.ownerTalkingUntil); }
    hush(on = true) { this.ownerTalkingUntil = on ? now() + 15 : 0; if (on && this.current) this.current.end = now(); }

    ownerSays(text, kind = 'chat') {
      text = text.trim();
      const low = text.toLowerCase().replace(/^[ .!?]+|[ .!?]+$/g, '');
      this.hush(false);
      if (!text || (kind === 'voice' && (this.D.noise.includes(low) || /^[\d\s,.\-]+$/.test(text)))) return null;
      this.ownerLast = now();
      if (this.skipRx.test(low)) { this.add(this.owner, text, kind); this.skip(); return 'next'; }
      if (this.endRx.test(low) && low.split(/\s+/).length <= 8) { this.add(this.owner, text, kind); this.finish(); return 'end'; }
      const to = this.called(text, true), line = this.add(this.owner, text, kind, to), here = Object.keys(this.inside);
      if (!to.length && this.everyoneWords.test(text)) {
        for (const n of here) this.ask(n, 'owner', 'the whole room', line.id);
        return 'said';
      }
      let owners = to.filter(n => here.includes(n));
      if (!owners.length && !to.length) {
        const before = this.lines.slice(0, line.id - 1).filter(l => ['say', 'chat', 'voice', 'written'].includes(l.kind));
        const b = before[before.length - 1], last = b && here.includes(b.who) && now() - b.ts < 120 ? b : null;
        const area = Object.keys(this.topics).filter(n => here.includes(n) && this.topics[n].test(text));
        if (last && last.text.includes('?') && !last.to && !text.includes('?')) owners = [last.who];
        else if (area.length === 1) owners = area;
        else if (last && last.who !== this.host) owners = [last.who];
      }
      if (!owners.length) owners = here.includes(this.host) ? [this.host] : here.slice(0, 1);
      for (const n of owners) this.ask(n, 'owner', 'answer the owner', line.id);
      return 'said';
    }

    finish() { this.finishing = true; }

    ask(who, kind, text, since = null) {
      (this.asks[who] = this.asks[who] || []).push({kind, text, since: since === null ? this.lines.length : since, given: false, done: false});
    }

    join(who) {
      if (this.removed.has(who) || who in this.inside) return;
      this.inside[who] = {waiting: true};
      this.add('room', `${who} joined`, 'system');
      if (who === this.host || this.people[who].role === 'lead') this.ask(who, 'written', 'post your update');
      if (who === this.host) this.ask(who, 'host', 'run the standup');
    }

    say(who, text, anyway = false) {
      text = text.trim();
      if (!text) return {ok: false, error: 'nothing to say'};
      if (this.removed.has(who)) return {ok: false, error: 'removed'};
      this.join(who);
      const to = this.called(text).filter(n => n !== who), t = now();
      const mine = Math.max(0, ...this.lines.filter(l => l.who === who && l.kind === 'say').map(l => l.id));
      const since = this.lines.filter(l => l.id > mine && l.who !== who && ['say', 'chat', 'voice'].includes(l.kind));
      const asked = [...since].reverse().find(l => l.to && t - l.ts < 150);
      const given = (this.asks[who] || []).filter(a => a.given && !a.done && a.kind !== 'written').sort((a, b) => (a.kind !== 'owner') - (b.kind !== 'owner'));
      if (who !== this.host && !given.length) {
        if (asked && !asked.to.includes(who) && !to.length && !anyway) return {ok: false, error: "it's theirs to answer"};
        const forMe = since.some(l => (l.to && l.to.includes(who)) || (l.who === this.owner && !l.to && t - l.ts < 120));
        if (!forMe && !to.length) return {ok: false, error: 'nobody asked you'};
        const recent = (this.unasked[who] || []).filter(x => t - x < 180);
        if (recent.length >= 5) return {ok: false, error: "you've said a lot"};
        this.unasked[who] = [...recent, t];
      }
      let answers = null;
      if (given.length) { given[0].done = true; answers = given[0].kind; }
      const line = this.add(who, text, 'say', to, answers);
      if (who === this.host) this.handOver(text);
      if (answers === 'owner' || who === this.host) {
        // the host speaks next, then answers to the owner, then everyone else in order
        const first = i => this.lines[i - 1].who === this.host || (who !== this.host && this.lines[i - 1].answers === 'owner');
        const k = this.pending.indexOf(line.id);
        if (k >= 0) {
          this.pending.splice(k, 1);
          const at = this.pending.findIndex(i => !first(i));
          this.pending.splice(at < 0 ? this.pending.length : at, 0, line.id);
        }
      }
      return {ok: true, line: line.id};
    }

    handOver(text) {
      const named = this.called(text, true).filter(n => n !== this.host && n in this.inside);
      if (named.length === 1 && !(this.asks[named[0]] || []).some(a => !a.done && a.kind !== 'written')) this.call(named[0], 'floor');
    }

    call(name, kind = 'floor') {
      const who = this.who(name);
      if (!who || !(who in this.inside)) return `${name} isn't in the room right now`;
      this.floor = who;
      this.phase = {update: `${who}'s update`, kudos: 'Kudos round'}[kind] || `${who} has the floor`;
      const answering = (this.asks[who] || []).some(a => a.kind === 'owner' && !a.done) ||
        this.lines.slice(-8).some(l => l.who === who && l.answers === 'owner' && now() - l.ts < 45);
      if (kind === 'floor' && answering) return null;
      this.ask(who, kind, 'you have the floor');
      return null;
    }

    update(who, text) {
      this.join(who);
      for (const a of this.asks[who] || []) if (a.kind === 'written') a.done = true;
      this.add(who, text.trim(), 'written');
      return {ok: true};
    }

    note(who, kind, text) {
      const same = s => s.replace(/[^\p{L}\p{N}_]+/gu, ' ').trim().toLowerCase();
      if (this.notes.some(n => n.kind === kind && same(n.text) === same(text))) return;
      this.notes.push({who, kind, text: text.trim()});
      this.add('room', `${who} noted a ${kind}: ${text.trim()}`, 'system');
    }

    remove(name, by) {
      const who = this.who(name);
      if (who === this.host) return `${this.host} runs the meeting and can't be removed`;
      if (!who || (!(who in this.inside) && !this.invited.includes(who))) return `${name} isn't in this meeting`;
      this.removed.add(who);
      delete this.inside[who];
      this.pending = this.pending.filter(i => this.lines[i - 1].who !== who);
      delete this.asks[who];
      this.add('room', `${who} was removed by ${by}`, 'system');
      return null;
    }

    // what a session gets when it checks the room; the actors only need the side effects
    wait(who) {
      if (this.removed.has(who)) return;
      this.join(who);
      this.inside[who].waiting = true;
      for (const a of this.asks[who] || []) a.given = true;
    }

    async run() {
      const m = this.config.meeting, deadline = this.began + m.maxMinutes * 60;
      let started = false;
      this.phase = `Waiting for ${this.host} to join`;
      while (!this.ended) {
        const t = now();
        if (!started && this.host in this.inside) { started = true; this.phase = `${this.host} is running the standup`; this.floor = this.host; }
        const lastLine = this.lines[this.lines.length - 1];
        const last = Math.max(this.began, this.ownerLast, lastLine ? lastLine.ts : 0);
        const quiet = !this.busy() && t - last > m.quietMinutes * 60;
        if (this.closingAt === null && (this.finishing || t > deadline || quiet)) {
          if (!Object.keys(this.inside).length) break;
          this.closingAt = t + (this.finishing ? 20 : 30);
          this.ask(this.host, 'close', 'say goodbye');
        }
        if (this.closingAt !== null) {
          const saidBye = (this.asks[this.host] || []).some(a => a.kind === 'close' && a.done);
          if (t > this.closingAt || (saidBye && !this.busy())) break;
        }
        await sleep(0.2);
      }
      const until = now() + 20;
      while (this.busy() && now() < until && !this.ended) await sleep(0.1);
      this.end();
    }

    end() {
      if (this.ending) return;
      this.ending = true;
      if (this.lines.some(l => l.kind !== 'system')) {
        this.minutesText = this.writeMinutes();
        this.minutes = 'a Markdown file, shown below. This demo saves nothing.';
      }
      this.ended = true; this.phase = 'Over'; this.floor = '';
    }

    writeMinutes() {
      const came = this.invited.filter(n => this.lines.some(l => l.who === n || l.text === `${n} joined`)), missed = this.invited.filter(n => !came.includes(n));
      let out = [`# Standup · ${day(this.began)}`, '', `There: ${came.join(', ') || 'nobody'}.` + (missed.length ? ` Invited but missing: ${missed.join(', ')}.` : '')];
      for (const [kind, head] of [['decision', 'Decisions'], ['task', 'Tasks']]) {
        const mine = this.notes.filter(n => n.kind === kind).map(n => `- ${n.text} (noted by ${n.who})`);
        out = out.concat(['', `## ${head}`], mine.length ? mine : ['- none']);
      }
      const written = this.lines.filter(l => l.kind === 'written');
      if (written.length) { out.push('', '## Written updates'); for (const l of written) out.push(`### ${l.who}`, l.text, ''); }
      out.push('', '## Transcript');
      for (const l of this.lines) if (['say', 'chat', 'voice'].includes(l.kind) && l.heard) out.push(`- ${clock(l.ts)} **${l.who}**: ` + l.text.split(/\s+/).join(' '));
      return out.join('\n') + '\n';
    }

    state(since, pageSpeaks = false) {
      if (pageSpeaks) this.pageAt = now();
      const cur = this.current;
      return {phase: this.phase, floor: this.floor, ended: this.ended, voiceReady: this.voiceReady, minutes: this.minutes,
        here: Object.fromEntries(Object.entries(this.inside).map(([n, p]) => [n, p.waiting ? 'listening' : 'thinking'])), removed: [...this.removed].sort(),
        current: cur ? {id: cur.id, who: cur.who, audio: cur.audio, speak: cur.speak} : null, hears: this.voice.hears, queued: this.pending.map(i => this.lines[i - 1].who),
        closing: this.closingAt === null ? null : Math.max(0, Math.round(this.closingAt - now())), notes: this.notes,
        lines: this.lines.slice(since).filter(l => l.heard !== null).map(l => ({id: l.id, who: l.who, to: l.to, kind: l.kind, text: l.text, at: clock(l.ts)}))};
    }
  }

  // demo_room.answer: the first answer whose words are in the question; the last one is for anything else
  const answer = (D, who, question) => D.answers[who].find(([w, text]) => !w || w.split(/\s+/).some(x => question.includes(x)))[1];

  // demo_room.actors: plays everyone, with the same calls real sessions use
  async function actors(room) {
    const D = room.D, cast = D.updates.map(u => u[0]);
    async function rest(seconds) {
      let until = now() + seconds;
      while (now() < until && !room.ended) {
        for (const who of cast) {
          const asked = (room.asks[who] || []).filter(a => (a.kind === 'owner' || a.kind === 'close') && !a.done);
          room.wait(who);
          if (asked.length && !room.ended) {
            if (asked[0].kind === 'close') room.say(who, D.goodbye);
            else {
              room.inside[who].waiting = false;  // thinking
              await sleep(0.8);
              const low = room.lines[asked[0].since - 1].text.toLowerCase();
              if (who === D.yes.who && D.yes.words.some(w => low.split(/\s+/).includes(w))) {
                room.say(who, D.yes.say);
                room.note(who, 'decision', D.yes.decision);
              } else room.say(who, answer(D, who, low));
            }
            for (const a of asked) a.done = true;
            until = Math.max(until, now() + 3);
          }
        }
        await sleep(0.2);
      }
    }
    async function quiet() { while (room.busy() && !room.ended) await rest(0.3); }
    while (!room.voiceReady && !room.ended) await sleep(0.2);
    for (const [who, text] of D.updates) {
      room.join(who);
      await rest(0.7);
      room.update(who, text);
      await rest(0.5);
    }
    for (const who of cast) for (const a of room.asks[who] || []) { a.given = true; a.done = a.done || a.kind === 'host'; }
    for (const [who, text, note] of D.script) {
      if (room.ended) return;
      while (cast.some(n => (room.asks[n] || []).some(a => a.kind === 'owner' && !a.done)) && !room.ended) await rest(0.1);  // your question goes before the script
      room.say(who, text, true);
      for (const n of cast) for (const a of room.asks[n] || []) a.done = a.done || a.kind === 'floor';
      await quiet();
      if (note) room.note(who, note[0], note[1]);
      await rest(0.6);
    }
    while (!room.ended) await rest(1);
  }

  if (typeof module !== 'undefined') module.exports = {Room, answer, spoken, BROWSER, TEXT};
  if (typeof window === 'undefined' || !window.CREWCALL_DEMO) return;

  // --- in the page ---
  const D = window.CREWCALL_DEMO, off = /[?&]voice=off\b/.test(location.search) || !window.speechSynthesis;
  const room = new Room(D, off ? TEXT : BROWSER);
  window.crewcallRoom = room;
  if (location.hash) history.replaceState(null, '', location.pathname + location.search);  // room.html would send a link with a key to '/'
  // the browser's speech recognition may send sound to its maker, so the demo has no microphone
  for (const k of ['SpeechRecognition', 'webkitSpeechRecognition']) { try { Object.defineProperty(window, k, {value: undefined, configurable: true}); } catch (e) {} }

  const reply = (body, status = 200) => Promise.resolve(new Response(JSON.stringify(body), {status, headers: {'Content-Type': 'application/json'}}));
  window.fetch = function (input, init = {}) {
    const url = new URL(typeof input === 'string' ? input : input.url, location.href), q = url.searchParams;
    let d = {};
    try { d = typeof init.body === 'string' ? JSON.parse(init.body) : {}; } catch (e) {}
    const routes = {
      '/api/crew': () => Object.assign({}, D.crew, {hears: false, voice: room.voice.name}),
      '/api/state': () => room.state(/^\d+$/.test(q.get('since') || '') ? Number(q.get('since')) : 0, q.has('speaks')),
      '/api/chat': () => ({result: room.ownerSays(String(d.text || ''), d.said ? 'voice' : 'chat')}),
      '/api/spoken': () => room.spoken(d.id), '/api/hush': () => room.hush(true), '/api/unhush': () => room.hush(false),
      '/api/next': () => room.skip(), '/api/end': () => room.finish(), '/api/owner-remove': () => ({error: room.remove(String(d.who || ''), room.owner)}),
    };
    const path = url.pathname.slice(url.pathname.indexOf('/api/'));
    return url.pathname.includes('/api/') && routes[path] ? reply(routes[path]() || {ok: true}) : reply({}, 404);  // never the network
  };

  setInterval(() => room.play(), 50);
  room.run();
  actors(room);

  document.addEventListener('DOMContentLoaded', () => {
    const $ = s => document.querySelector(s);
    // the room opens when you join, so you hear it from the start
    for (const b of ['#join', '#joinMuted']) $(b).addEventListener('click', () => { room.voiceReady = true; }, true);
    const hint = document.createElement('p');
    hint.textContent = 'A made-up company. Everyone is scripted, so nothing here calls a model. Ask about the checkout, the database or the launch.';
    $('#lobbyText').after(hint);
    $('#say').placeholder = 'Ask about the checkout, the database or the launch';
    const shown = setInterval(() => {
      if (!room.ended || $('#over').hidden) return;
      clearInterval(shown);
      const pre = document.createElement('pre'), again = document.createElement('button');
      pre.textContent = room.minutesText;
      pre.style.cssText = 'text-align:left;white-space:pre-wrap;max-width:min(680px,92vw);max-height:46vh;overflow:auto;background:var(--panel);border-radius:12px;padding:14px 16px;font-size:13px;margin:0';
      again.className = 'key go'; again.textContent = 'Run it again'; again.onclick = () => location.reload();
      $('#over').append(pre, again);
    }, 300);
  });
})();
