import * as THREE from 'three';
import { FLIGHT } from '../cabins';
/** the seat screen, drawn live: home page with the route, progress and time left */
export class SeatScreen {
  texture: THREE.CanvasTexture; private c = document.createElement('canvas'); private x: CanvasRenderingContext2D; private last = -9;
  constructor(size = 1024) { this.c.width = size; this.c.height = Math.round(size * 0.574); this.x = this.c.getContext('2d')!; this.texture = new THREE.CanvasTexture(this.c); this.texture.anisotropy = 8; this.texture.colorSpace = THREE.NoColorSpace; this.texture.generateMipmaps = true; this.texture.minFilter = THREE.LinearMipmapLinearFilter; this.draw(0); }
  tick(t: number) { if (t - this.last > 0.2) { this.last = t; this.draw(t); } }
  draw(t: number) {
    const { x } = this, W = 1024, H = 588, s = this.c.width / W, sans = '"Hanken Grotesk Variable", "Segoe UI", sans-serif'; x.setTransform(s, 0, 0, s, 0, 0);
    let g = x.createLinearGradient(0, 0, W, H); g.addColorStop(0, '#0b3f86'); g.addColorStop(0.55, '#0a59a8'); g.addColorStop(1, '#072f66'); x.fillStyle = g; x.fillRect(0, 0, W, H);
    g = x.createRadialGradient(760, 180, 20, 760, 180, 520); g.addColorStop(0, 'rgba(120,190,255,.28)'); g.addColorStop(1, 'rgba(120,190,255,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H);
    const text = (v: string, px: number, py: number, size: number, w = 500, a: CanvasTextAlign = 'left', col = '#fff') => { x.font = `${w} ${size}px ${sans}`; x.textAlign = a; x.fillStyle = col; x.fillText(v, px, py); };
    try { (x as any).letterSpacing = '6px'; } catch {} text('SOLENNE', 48, 66, 28, 600); try { (x as any).letterSpacing = '0px'; } catch {} text(FLIGHT.no, W - 48, 66, 24, 500, 'right', '#cfe4ff');
    x.fillStyle = 'rgba(255,255,255,.35)'; x.fillRect(48, 90, W - 96, 1.5); text('Welcome aboard', 48, 178, 58, 600); text(`${FLIGHT.from} to ${FLIGHT.to}`, 48, 226, 30, 400, 'left', '#cfe4ff');
    const a = [640, 268], b = [940, 268], m = [790, 80], p = 0.18 + (t * 0.004) % 0.7, bez = (k: number) => [0, 1].map(i => (1 - k) ** 2 * a[i] + 2 * k * (1 - k) * m[i] + k * k * b[i]);
    x.lineWidth = 3; x.strokeStyle = 'rgba(255,255,255,.4)'; x.beginPath(); x.moveTo(a[0], a[1]); x.quadraticCurveTo(m[0], m[1], b[0], b[1]); x.stroke(); x.strokeStyle = '#fff'; x.lineWidth = 4; x.beginPath(); for (let k = 0; k <= 40; k++) { const q = bez((p * k) / 40); k ? x.lineTo(q[0], q[1]) : x.moveTo(q[0], q[1]); } x.stroke();
    for (const [q, r] of [[a, 7], [b, 7], [bez(p), 9]] as [number[], number][]) { x.fillStyle = '#fff'; x.beginPath(); x.arc(q[0], q[1], r, 0, 7); x.fill(); } x.fillStyle = `rgba(255,255,255,${0.25 + 0.2 * Math.sin(t * 3)})`; { const q = bez(p); x.beginPath(); x.arc(q[0], q[1], 18, 0, 7); x.fill(); }
    text(FLIGHT.codes[0], a[0], 312, 24, 500, 'center'); text(FLIGHT.codes[1], b[0], 312, 24, 500, 'center');
    x.fillStyle = 'rgba(255,255,255,.28)'; x.fillRect(48, 346, W - 96, 4); x.fillStyle = '#fff'; x.fillRect(48, 346, (W - 96) * p, 4); x.beginPath(); x.arc(48 + (W - 96) * p, 348, 8, 0, 7); x.fill(); text(FLIGHT.left + ' remaining', 48, 392, 24, 400, 'left', '#dcebff');
    const on = 2; ['Films', 'Music', 'Flight map', 'Dining'].forEach((n, i) => { const px = 48 + i * 236, w = 220; x.fillStyle = i === on ? 'rgba(130,200,255,.62)' : 'rgba(120,180,240,.26)'; x.beginPath(); x.roundRect(px, 424, w, 122, 8); x.fill(); x.strokeStyle = x.fillStyle = '#fff'; x.lineWidth = 3; const ix = px + 24, iy = 448; if (i === 0) { x.strokeRect(ix, iy, 30, 22); x.beginPath(); x.moveTo(ix + 11, iy + 6); x.lineTo(ix + 21, iy + 11); x.lineTo(ix + 11, iy + 16); x.fill(); } else if (i === 1) { x.beginPath(); x.arc(ix + 7, iy + 20, 6, 0, 7); x.fill(); x.fillRect(ix + 11, iy - 2, 3, 22); x.fillRect(ix + 11, iy - 2, 13, 5); } else if (i === 2) { x.beginPath(); x.arc(ix + 13, iy + 11, 12, 0, 7); x.moveTo(ix + 1, iy + 11); x.lineTo(ix + 25, iy + 11); x.ellipse(ix + 13, iy + 11, 5, 12, 0, 0, 7); x.stroke(); } else { x.fillRect(ix + 3, iy, 3, 24); x.fillRect(ix + 18, iy, 3, 24); x.fillRect(ix, iy, 9, 9); } text(n, px + 24, 524, 27, 500); });
    this.texture.needsUpdate = true;
  }
}
