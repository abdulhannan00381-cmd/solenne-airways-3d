/** pairs shown on the "Compare with the video" page: ref = frame of the user's video, our = picture of this live scene */
export const SHOTS: { n: string; at: string; title: string; gap: string }[] = [
  { n: '072', at: '2.4', title: 'Business seat 4K', gap: 'Similar framing, with the wood shell, screen and row of windows. Our windows look larger, and the lamp and handset on the right are simpler than in the video. The video has softer, moodier light and finer leather with visible stitching.' },
  { n: '045', at: '1.5', title: 'Window from 4K', gap: 'Same kind of window look, and you can turn and zoom it yourself. Our window frame is simpler, and the glass has no reflections.' },
  { n: '124', at: '4.1', title: 'Business cabin with the roof off', gap: 'Same turned suites, partitions and galley. The video has more small objects, and its walls look thicker where the roof is cut.' },
  { n: '180', at: '6.0', title: 'Economy seat 52K', gap: 'Same seat back, screen, knob and tray latch, and the long cabin ahead. In the video one seat back is centred; ours shows two. Our shell plastic is less smooth and our wall is plainer.' },
  { n: '262', at: '8.7', title: 'Window from 52K', gap: 'Wing over the clouds, as in the video. Our clouds are sharper and more broken up; the video has softer, wider ones.' },
  { n: '319', at: '10.6', title: 'The whole aircraft', gap: 'Same whole-aircraft view over golden clouds. The green tail and engines are our own design, as you asked.' },
];
export const SHORT: string[] = [
  'Light is baked in advance. It looks soft and natural, but it does not change when you move, and shiny surfaces only show simple reflections.',
  'Small details are lighter than in the video: stitching, seat belts, loose blankets and passengers are not there.',
  'Clouds are a still picture that drifts slowly. They do not swirl or pass the wing in 3D.',
];
