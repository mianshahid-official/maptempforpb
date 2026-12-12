// shared SVG filters (volume bevel, cast shadow, cloth texture, grain)
module.exports = `<!-- volume: bevel highlight (upper-left) + core shadow (lower-right) from the shape's own alpha -->
<filter id="vol" filterUnits="userSpaceOnUse" x="-60" y="-60" width="620" height="780" color-interpolation-filters="sRGB">
 <feGaussianBlur in="SourceAlpha" stdDeviation="9" result="b"/>
 <feOffset in="b" dx="-11" dy="-13" result="o1"/><feComposite in="SourceAlpha" in2="o1" operator="out" result="sh"/>
 <feFlood flood-color="#150507" flood-opacity=".55"/><feComposite in2="sh" operator="in" result="shade"/>
 <feOffset in="b" dx="9" dy="11" result="o2"/><feComposite in="SourceAlpha" in2="o2" operator="out" result="hl"/>
 <feFlood flood-color="#fff6e0" flood-opacity=".42"/><feComposite in2="hl" operator="in" result="light"/>
 <feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="shade"/><feMergeNode in="light"/></feMerge></filter>
<filter id="volS" filterUnits="userSpaceOnUse" x="-60" y="-60" width="620" height="780" color-interpolation-filters="sRGB">
 <feGaussianBlur in="SourceAlpha" stdDeviation="4" result="b"/>
 <feOffset in="b" dx="-5" dy="-6" result="o1"/><feComposite in="SourceAlpha" in2="o1" operator="out" result="sh"/>
 <feFlood flood-color="#150507" flood-opacity=".5"/><feComposite in2="sh" operator="in" result="shade"/>
 <feOffset in="b" dx="4" dy="5" result="o2"/><feComposite in="SourceAlpha" in2="o2" operator="out" result="hl"/>
 <feFlood flood-color="#fff6e0" flood-opacity=".5"/><feComposite in2="hl" operator="in" result="light"/>
 <feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="shade"/><feMergeNode in="light"/></feMerge></filter>
<!-- cast shadow of a layer onto the layer below -->
<filter id="cast" filterUnits="userSpaceOnUse" x="-60" y="-60" width="620" height="780"><feDropShadow dx="5" dy="9" stdDeviation="6" flood-color="#12040a" flood-opacity=".5"/></filter>
<filter id="castS" filterUnits="userSpaceOnUse" x="-60" y="-60" width="620" height="780"><feDropShadow dx="3" dy="5" stdDeviation="3.5" flood-color="#12040a" flood-opacity=".55"/></filter>
<filter id="blur8" filterUnits="userSpaceOnUse" x="-60" y="-60" width="620" height="780"><feGaussianBlur stdDeviation="8"/></filter><filter id="blur4" filterUnits="userSpaceOnUse" x="-60" y="-60" width="620" height="780"><feGaussianBlur stdDeviation="4"/></filter><filter id="blur2" filterUnits="userSpaceOnUse" x="-60" y="-60" width="620" height="780"><feGaussianBlur stdDeviation="2"/></filter>
<!-- cloth / leather micro-texture (multiplied) -->
<filter id="cloth" filterUnits="userSpaceOnUse" x="-60" y="-60" width="620" height="780" color-interpolation-filters="sRGB">
 <feTurbulence type="fractalNoise" baseFrequency=".65 .9" numOctaves="2" seed="3" result="n"/>
 <feDiffuseLighting in="n" lighting-color="#fff" surfaceScale="1.6" diffuseConstant="1" result="d"><feDistantLight azimuth="225" elevation="62"/></feDiffuseLighting>
 <feComponentTransfer in="d" result="d2"><feFuncR type="linear" slope=".3" intercept=".74"/><feFuncG type="linear" slope=".3" intercept=".74"/><feFuncB type="linear" slope=".3" intercept=".74"/></feComponentTransfer>
 <feComposite in="d2" in2="SourceAlpha" operator="in" result="dd"/><feBlend in="SourceGraphic" in2="dd" mode="multiply"/></filter>
<filter id="grain" filterUnits="userSpaceOnUse" x="0" y="0" width="500" height="640"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="1" seed="9"/><feColorMatrix values="0 0 0 0 .12 0 0 0 0 .07 0 0 0 0 .05 0 0 0 .13 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
`;
