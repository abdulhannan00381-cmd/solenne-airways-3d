/** Routes, dates, prices and bookings of the demo. Everything stays in this browser tab (sessionStorage): no server, no payment, no card details. */
import { CabinId, FLIGHT, Seat, SEATS, seatById } from './cabins';
export const CITIES = {
  LHR: { name: 'London', tz: 'Europe/London', at: [51.47, -0.45] }, SIN: { name: 'Singapore', tz: 'Asia/Singapore', at: [1.36, 103.99] }, DXB: { name: 'Dubai', tz: 'Asia/Dubai', at: [25.25, 55.36] },
  JFK: { name: 'New York', tz: 'America/New_York', at: [40.64, -73.78] }, HND: { name: 'Tokyo', tz: 'Asia/Tokyo', at: [35.55, 139.78] }, SYD: { name: 'Sydney', tz: 'Australia/Sydney', at: [-33.95, 151.18] },
} as const;
export type Code = keyof typeof CITIES;
export const CODES = Object.keys(CITIES) as Code[];
/** Solenne flies from its two home airports, London and Singapore */
export const reach = (from: Code): Code[] => from === 'LHR' ? ['SIN', 'DXB', 'JFK', 'HND'] : from === 'SIN' ? ['LHR', 'DXB', 'JFK', 'HND', 'SYD'] : from === 'SYD' ? ['SIN'] : ['LHR', 'SIN'];
export interface Trip { from: Code; to: Code; date: string; people: number }
export interface Flight { key: string; no: string; from: Code; to: Code; date: string; dep: string; arr: string; board: string; dur: string; mult: number }
export interface Booking { code: string; flight: Flight; names: string[]; seats: string[]; bags: number; total: number; status: 'Confirmed' | 'Checked in' | 'Cancelled' }
export const BAG = 60, MAX_PEOPLE = 6;
const pad = (n: number) => String(n).padStart(2, '0');
export const iso = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const dayFromNow = (n: number) => { const d = new Date(); d.setDate(d.getDate() + n); return iso(d); };
export const niceDate = (s: string) => new Date(s + 'T12:00:00Z').toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
const hash = (s: string) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return ((h >>> 0) % 100000) / 100000; };
const chance = (n: number) => { const s = Math.sin(n * 127.1 + 3.7) * 43758.5453; return s - Math.floor(s); };
/** minutes a time zone is ahead of UTC at a moment */
const ahead = (tz: string, t: number) => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric' }).formatToParts(t).map(x => [x.type, Number(x.value)])); return Math.round((Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute) - t) / 60000); };
export function flightOf(from: Code, to: Code, date: string): Flight {
  const A = CITIES[from], B = CITIES[to], r = Math.PI / 180, km = 6371 * Math.acos(Math.min(1, Math.sin(A.at[0] * r) * Math.sin(B.at[0] * r) + Math.cos(A.at[0] * r) * Math.cos(B.at[0] * r) * Math.cos((A.at[1] - B.at[1]) * r)));
  const base = from === 'LHR' && to === 'SIN', mins = base ? 760 : Math.round((km / 890 * 60 + 30) / 5) * 5, start = base ? 21 * 60 + 20 : 8 * 60 + Math.floor(hash(from + to) * 28) * 30;
  const noon = Date.parse(date + 'T12:00:00Z'), depUtc = Date.parse(date + 'T00:00:00Z') + (start - ahead(A.tz, noon)) * 60000, arrUtc = depUtc + mins * 60000, local = new Date(arrUtc + ahead(B.tz, arrUtc) * 60000), days = Math.round((Date.parse(iso2(local)) - Date.parse(date)) / 864e5), hm = (m: number) => `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;
  return { key: `${from}-${to}-${date}`, no: 'SLN ' + (base ? 214 : 100 + CODES.indexOf(from) * 40 + CODES.indexOf(to) * 6 + 2), from, to, date, dep: hm(start), arr: `${pad(local.getUTCHours())}:${pad(local.getUTCMinutes())}${days > 0 ? ' +' + days : days < 0 ? ' ' + days : ''}`, board: hm(start - 45), dur: `${Math.floor(mins / 60)} h ${pad(mins % 60)} m`, mult: base ? 1 : Math.pow(mins / 760, 0.8) };
}
const iso2 = (d: Date) => d.toISOString().slice(0, 10);
export interface Store { bookings: Booking[]; blocked: Record<string, true>; fares: Record<CabinId, number>; status: Record<string, string> }
const KEY = 'solenne-demo-1';
export function openStore(): Store {
  try { const s = sessionStorage.getItem(KEY); if (s) return JSON.parse(s); } catch {}
  const d = dayFromNow(14), f = (a: Code, b: Code) => flightOf(a, b, d);
  return { blocked: {}, status: {}, fares: { eco: 640, prem: 1190, biz: 2480 }, bookings: [
    { code: 'SLK7Q2', flight: f('LHR', 'SIN'), names: ['Sample Traveller'], seats: ['31A'], bags: 0, total: 672, status: 'Checked in' },
    { code: 'SLM8T3', flight: f('LHR', 'SIN'), names: ['Demo Guest', 'Second Guest'], seats: ['2A', '2D'], bags: 1, total: 5100, status: 'Confirmed' },
    { code: 'SLX4R9', flight: f('SIN', 'SYD'), names: ['Test Passenger'], seats: ['12A'], bags: 0, total: 852, status: 'Confirmed' } ] };
}
export const keepStore = (s: Store) => { try { sessionStorage.setItem(KEY, JSON.stringify(s)); } catch {} };
const OPEN = new Set(['4K', '52K', '4A', '1K', '51K', '30A', '12K']); // seats of the tour, always on sale until somebody books them
/** why a seat cannot be sold on this flight */
export function gone(s: Store, key: string): Map<string, 'taken' | 'blocked'> {
  const m = new Map<string, 'taken' | 'blocked'>(), k0 = key.startsWith('LHR-SIN') ? 0 : Math.floor(hash(key) * 5000);
  for (const q of SEATS) if (!OPEN.has(q.id) && chance(q.row * 11 + 'ABCDEFGHJK'.indexOf(q.letter) + k0) < 0.44) m.set(q.id, 'taken');
  for (const b of s.bookings) if (b.flight.key === key && b.status !== 'Cancelled') b.seats.forEach(id => m.set(id, 'taken'));
  for (const id of SEATS.map(q => q.id)) if (s.blocked[key + '|' + id] && !m.has(id)) m.set(id, 'blocked');
  return m;
}
export const priceOf = (s: Store, f: Flight, q: Seat) => Math.round((s.fares[q.cabin] + (q.cabin === 'biz' ? (q.window ? 80 : 0) : q.cabin === 'prem' ? (q.window ? 40 : 0) : q.window ? 32 : q.kind === 'Aisle' ? 15 : 0)) * f.mult);
/** puts one flight into the aircraft: seats, prices and the seat screens all read these objects */
export function loadFlight(s: Store, f: Flight) {
  const g = gone(s, f.key); for (const q of SEATS) { q.taken = g.has(q.id); q.price = priceOf(s, f, q); }
  Object.assign(FLIGHT, { no: f.no, from: CITIES[f.from].name, to: CITIES[f.to].name, codes: [f.from, f.to], left: f.dur });
}
export const sum = (seats: string[], bags: number) => seats.reduce((n, id) => n + seatById(id).price, 0) + bags * BAG;
export function newCode(s: Store) { const a = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; for (;;) { const r = crypto.getRandomValues(new Uint8Array(4)), c = 'SL' + [...r].map(n => a[n % a.length]).join(''); if (!s.bookings.some(b => b.code === c)) return c; } }
