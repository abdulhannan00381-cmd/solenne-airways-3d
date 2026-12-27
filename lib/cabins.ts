/** Seats, cabins and prices. Positions in metres: x to the nose, z to the right wing. */
export type CabinId = 'biz' | 'prem' | 'eco';
export interface Seat { id: string; row: number; letter: string; cabin: CabinId; x: number; z: number; eye: [number, number, number]; kind: string; price: number; taken: boolean; window: boolean }
export interface Cabin { id: CabinId; name: string; from: number; view: [number, number]; note: string }
export const CABINS: Cabin[] = [
  { id: 'eco', name: 'Economy', from: 640, view: [-22.2, 10.9], note: 'Rows 20 to 54, three by three by three' },
  { id: 'prem', name: 'Premium Economy', from: 1190, view: [11.0, 17.8], note: 'Rows 10 to 15, wider seats' },
  { id: 'biz', name: 'Business', from: 2480, view: [20.6, 30.6], note: 'Sixteen suites, every one on the aisle' },
];
export const FLIGHT = { no: 'SLN 214', from: 'London', to: 'Singapore', codes: ['LHR', 'SIN'] as string[], left: '12 h 40 m' };
/** row blocks, x = the row's own origin (bottom of the seat back) */
export const BLOCKS = [
  { cabin: 'biz' as const, first: 1, n: 4, x: 26.65, pitch: 1.65 },
  { cabin: 'prem' as const, first: 10, n: 6, x: 16.8, pitch: 0.98 },
  { cabin: 'eco' as const, first: 20, n: 5, x: 9.95, pitch: 0.8 },
  { cabin: 'eco' as const, first: 26, n: 13, x: 1.9, pitch: 0.8 },
  { cabin: 'eco' as const, first: 41, n: 14, x: -11.2, pitch: 0.8 },
];
const ECO: [string, number][] = [['A', -2.47], ['B', -1.965], ['C', -1.46], ['D', -0.505], ['E', 0], ['F', 0.505], ['H', 1.46], ['J', 1.965], ['K', 2.47]];
const PREM: [string, number][] = [['A', -2.4], ['C', -1.8], ['D', -0.6], ['E', 0], ['F', 0.6], ['H', 1.8], ['K', 2.4]];
const BIZ: [string, number][] = [['A', -1.88], ['D', -0.555], ['G', 0.555], ['K', 1.88]];
const FREE = new Set(['4K', '52K', '4A', '1K', '51K', '30A', '12K']);
const chance = (n: number) => { const s = Math.sin(n * 127.1 + 3.7) * 43758.5453; return s - Math.floor(s); };

export const SEATS: Seat[] = BLOCKS.flatMap(b => Array.from({ length: b.n }, (_, i) => {
  const row = b.first + i, x = b.x - i * b.pitch, list = b.cabin === 'eco' ? ECO : b.cabin === 'prem' ? PREM : BIZ;
  return list.map(([letter, z], k): Seat => {
    const id = row + letter, window = Math.abs(z) > 1.85 && (b.cabin === 'biz' || Math.abs(z) > 2.3);
    const aisle = b.cabin === 'eco' ? 'CDFH'.includes(letter) : b.cabin === 'prem' ? 'CDFH'.includes(letter) : false;
    const eye: Seat['eye'] = b.cabin === 'biz' ? [x + (window ? 0.15 : 0.26), window ? 1.31 : 1.25, z - (window ? 0.24 * Math.sign(z) : 0)] : [x + 0.02, 1.2, z - (window ? 0.13 * Math.sign(z) : 0)];
    return { id, row, letter, cabin: b.cabin, x, z, eye, window, kind: window ? 'Window' : aisle || b.cabin === 'biz' ? 'Aisle' : 'Middle', price: b.cabin === 'biz' ? (window ? 2560 : 2480) : b.cabin === 'prem' ? (window ? 1230 : 1190) : window ? 672 : aisle ? 655 : 640, taken: !FREE.has(id) && chance(row * 11 + k) < 0.46 };
  });
}).flat());
export const seatById = (id: string) => SEATS.find(s => s.id === id)!;
/** lowest price of a cabin on the flight that is loaded */
export const fromPrice = (c: CabinId) => Math.min(...SEATS.filter(s => s.cabin === c).map(s => s.price));
export const freeSeats = (c: CabinId) => SEATS.filter(s => s.cabin === c && !s.taken).length;
export const money = (n: number) => '$' + n.toLocaleString('en-US');
