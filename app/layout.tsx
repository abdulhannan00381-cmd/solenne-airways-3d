import '@fontsource/cormorant-garamond/500.css';
import '@fontsource-variable/hanken-grotesk';
import './globals.css';
import type { Metadata, Viewport } from 'next';
export const metadata: Metadata = { title: 'Solenne Airways: choose your seat inside the plane', description: 'Open the aircraft, sit in any seat, look out of the window and book it, in real 3D. A demo booking site: nothing is charged.', icons: { icon: '/favicon.svg' } };
export const viewport: Viewport = { width: 'device-width', initialScale: 1, viewportFit: 'cover', themeColor: '#0a1524' };
export default function Root({ children }: { children: React.ReactNode }) { return <html lang="en"><body>{children}</body></html>; }
