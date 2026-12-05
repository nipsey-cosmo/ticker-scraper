export const C = {
  ink: '#33302E',
  inkStrong: '#1A1817',
  inkMuted: '#66605C',
  rule: '#CCC1B7',
  ruleLight: '#E6D9CE',
  paper: '#FFF1E5',
  paperTint: '#F2E5DA',
  blue: '#0F5499',
  claret: '#990F3D',
  teal: '#0D7680',
  up: '#006B45',
  down: '#CC0000',
} as const;

export const FILL = {
  blue: 'rgba(15, 84, 153, 0.30)',
  claret: 'rgba(153, 15, 61, 0.30)',
  blueSolid: 'rgba(15, 84, 153, 0.12)',
} as const;

export const SENTIMENT_SCALE: [number, string][] = [
  [0, C.claret],
  [0.5, '#F6EDE4'],
  [1, C.blue],
];

const FONT = {
  family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
  color: C.ink,
  size: 11,
};

export const CONFIG = {
  responsive: true,
  displayModeBar: false,
  scrollZoom: false,
  doubleClick: false as const,
};

const AXIS = {
  gridcolor: C.ruleLight,
  linecolor: C.rule,
  zeroline: false,
  tickfont: { size: 10, color: C.inkMuted },
  automargin: true,
};

export const layout = (extra: Record<string, unknown> = {}) => ({
  paper_bgcolor: 'rgba(0,0,0,0)',
  plot_bgcolor: 'rgba(0,0,0,0)',
  font: FONT,
  margin: { l: 56, r: 20, t: 16, b: 44 },
  hoverlabel: {
    bgcolor: C.inkStrong,
    bordercolor: C.inkStrong,
    font: { color: C.paper, family: FONT.family, size: 11 },
  },
  legend: { orientation: 'h' as const, x: 0, y: 1.1, font: { size: 10 }, bgcolor: 'rgba(0,0,0,0)' },
  ...extra,
  xaxis: { ...AXIS, ...(extra.xaxis as object) },
  yaxis: { ...AXIS, ...(extra.yaxis as object) },
});

export const scoreColor = (value: number | null | undefined) =>
  value === null || value === undefined ? C.inkMuted : value >= 0 ? C.blue : C.claret;

export const SENTIMENT_AXIS = {
  range: [-1, 1],
  tickvals: [-1, -0.5, 0, 0.5, 1],
  zeroline: true,
  zerolinecolor: C.ink,
  zerolinewidth: 1,
};
