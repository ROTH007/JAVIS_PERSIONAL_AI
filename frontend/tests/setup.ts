// jsdom has no WebGL: report no context quietly so the HUD falls back to its SVG ring.
HTMLCanvasElement.prototype.getContext = (() => null) as typeof HTMLCanvasElement.prototype.getContext
