// WORKAROUND: see ADR-0023
declare module 'plotly.js/lib/core' {
  interface PlotlyStatic {
    react(el: HTMLElement, data: unknown[], layout?: object, config?: object): Promise<void>;
    purge(el: HTMLElement): void;
    register(modules: unknown[]): void;
    Plots: { resize(el: HTMLElement): void };
  }
  const Plotly: PlotlyStatic;
  export default Plotly;
}

declare module 'plotly.js/lib/bar' {
  const trace: unknown;
  export default trace;
}
declare module 'plotly.js/lib/box' {
  const trace: unknown;
  export default trace;
}
declare module 'plotly.js/lib/candlestick' {
  const trace: unknown;
  export default trace;
}
declare module 'plotly.js/lib/heatmap' {
  const trace: unknown;
  export default trace;
}
