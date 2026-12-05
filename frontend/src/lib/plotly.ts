import Plotly from 'plotly.js/lib/core';
import bar from 'plotly.js/lib/bar';
import box from 'plotly.js/lib/box';
import candlestick from 'plotly.js/lib/candlestick';
import heatmap from 'plotly.js/lib/heatmap';

// WORKAROUND: see ADR-0023
Plotly.register([bar, box, candlestick, heatmap]);

export default Plotly;
