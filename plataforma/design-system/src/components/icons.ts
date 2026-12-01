// Os ícones do sistema, na grade de 24px (DESIGN.md, Shapes). O traço é o padrão; os nomes
// terminados em Fill são formas cheias.
export const ICONS = {
  plus: [["path", { d: "M12 5v14M5 12h14" }]],
  paperclip: [
    [
      "path",
      {
        d: "M20 11.5 12.2 19.3a5 5 0 0 1-7.1-7.1l8.5-8.5a3.3 3.3 0 0 1 4.7 4.7l-8.5 8.5a1.7 1.7 0 0 1-2.4-2.4l7.8-7.8",
      },
    ],
  ],
  mic: [
    ["rect", { x: 9, y: 3, width: 6, height: 11, rx: 3 }],
    ["path", { d: "M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" }],
  ],
  send: [["path", { d: "M20.5 3.5 3.5 10.3l7 2.6 2.6 7 7.4-16.4ZM10.5 12.9l4.6-4.6" }]],
  search: [
    ["circle", { cx: 11, cy: 11, r: 6.5 }],
    ["path", { d: "m16 16 4.5 4.5" }],
  ],
  chevronRight: [["path", { d: "m9.5 6 6 6-6 6" }]],
  chevronDown: [["path", { d: "m6 9.5 6 6 6-6" }]],
  chevronLeft: [["path", { d: "m14.5 6-6 6 6 6" }]],
  chat: [
    [
      "path",
      {
        d: "M4 6.5A2.5 2.5 0 0 1 6.5 4h11A2.5 2.5 0 0 1 20 6.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 3.5V17A2.5 2.5 0 0 1 4 14.5v-8Z",
      },
    ],
  ],
  target: [
    ["circle", { cx: 12, cy: 12, r: 8 }],
    ["circle", { cx: 12, cy: 12, r: 4.5 }],
    ["circle", { cx: 12, cy: 12, r: 1 }],
  ],
  calendar: [
    ["rect", { x: 4, y: 5, width: 16, height: 15, rx: 2.5 }],
    ["path", { d: "M4 9.5h16M8.5 3v4M15.5 3v4" }],
  ],
  tasks: [
    ["rect", { x: 4, y: 4, width: 16, height: 16, rx: 3 }],
    ["path", { d: "m8.5 12.2 2.4 2.4 4.8-5" }],
  ],
  memory: [
    [
      "path",
      {
        d: "M9 4.5a3 3 0 0 0-3 3v.2A3 3 0 0 0 4.5 13 3 3 0 0 0 7 18.4 2.6 2.6 0 0 0 12 19.5V5.6A2.6 2.6 0 0 0 9 4.5ZM15 4.5a3 3 0 0 1 3 3v.2a3 3 0 0 1 1.5 5.3 3 3 0 0 1-2.5 5.4 2.6 2.6 0 0 1-5 1.1",
      },
    ],
  ],
  folder: [
    [
      "path",
      {
        d: "M3.5 7A2.5 2.5 0 0 1 6 4.5h3.3l2 2.5H18A2.5 2.5 0 0 1 20.5 9.5v8A2.5 2.5 0 0 1 18 20H6a2.5 2.5 0 0 1-2.5-2.5V7Z",
      },
    ],
  ],
  settings: [
    ["circle", { cx: 12, cy: 12, r: 3 }],
    [
      "path",
      {
        d: "M12 3.5v2M12 18.5v2M3.5 12h2M18.5 12h2M6 6l1.4 1.4M16.6 16.6 18 18M6 18l1.4-1.4M16.6 7.4 18 6",
      },
    ],
  ],
  help: [
    ["circle", { cx: 12, cy: 12, r: 8.5 }],
    ["path", { d: "M9.6 9.5a2.5 2.5 0 0 1 4.8 1c0 1.7-2.4 2-2.4 3.5M12 17h.01" }],
  ],
  sparkle: [
    ["path", { d: "M12 3.5 13.8 10.2 20.5 12l-6.7 1.8L12 20.5l-1.8-6.7L3.5 12l6.7-1.8L12 3.5Z" }],
  ],
  file: [
    [
      "path",
      {
        d: "M14 3.5H7.5A2 2 0 0 0 5.5 5.5v13a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V8l-4.5-4.5ZM14 3.5V8h4.5",
      },
    ],
  ],
  image: [
    ["rect", { x: 4, y: 4.5, width: 16, height: 15, rx: 2.5 }],
    ["circle", { cx: 9, cy: 9.5, r: 1.5 }],
    ["path", { d: "m4.5 17 4.5-4.5 3.5 3.5 2.5-2.5 4.5 4.5" }],
  ],
  download: [["path", { d: "M12 4v11M7.5 10.5 12 15l4.5-4.5M5 19.5h14" }]],
  cloud: [
    ["path", { d: "M7.5 18.5a4 4 0 0 1-.6-8 5.5 5.5 0 0 1 10.6 1.4A3.4 3.4 0 0 1 17 18.5H7.5Z" }],
  ],
  clock: [
    ["circle", { cx: 12, cy: 12, r: 8.5 }],
    ["path", { d: "M12 7.5V12l3 2" }],
  ],
  link: [
    [
      "path",
      {
        d: "M10 14a3.5 3.5 0 0 0 5 0l3-3a3.5 3.5 0 0 0-5-5l-1 1M14 10a3.5 3.5 0 0 0-5 0l-3 3a3.5 3.5 0 0 0 5 5l1-1",
      },
    ],
  ],
  notes: [
    ["rect", { x: 5, y: 3.5, width: 14, height: 17, rx: 2.5 }],
    ["path", { d: "M8.5 8h7M8.5 12h7M8.5 16h4" }],
  ],
  more: [
    ["circle", { cx: 6, cy: 12, r: 1 }],
    ["circle", { cx: 12, cy: 12, r: 1 }],
    ["circle", { cx: 18, cy: 12, r: 1 }],
  ],
  info: [
    ["circle", { cx: 12, cy: 12, r: 8.5 }],
    ["path", { d: "M12 11v5M12 8h.01" }],
  ],
  sun: [
    ["circle", { cx: 12, cy: 13, r: 3.5 }],
    [
      "path",
      { d: "M12 4.5v2M5.5 7l1.4 1.4M18.5 7l-1.4 1.4M3.5 13h2M18.5 13h2M4.5 18.5h15M7.5 21h9" },
    ],
  ],
  grid: [
    ["rect", { x: 4, y: 4, width: 6.5, height: 6.5, rx: 1.5 }],
    ["rect", { x: 13.5, y: 4, width: 6.5, height: 6.5, rx: 1.5 }],
    ["rect", { x: 4, y: 13.5, width: 6.5, height: 6.5, rx: 1.5 }],
    ["rect", { x: 13.5, y: 13.5, width: 6.5, height: 6.5, rx: 1.5 }],
  ],
  list: [["path", { d: "M9 6.5h11M9 12h11M9 17.5h11M4.5 6.5h.01M4.5 12h.01M4.5 17.5h.01" }]],
  edit: [["path", { d: "M4.5 19.5h4l10-10a2.8 2.8 0 0 0-4-4l-10 10v4ZM13.5 6.5l4 4" }]],
  heart: [
    [
      "path",
      {
        d: "M12 19.5s-7.5-4.4-7.5-10a4.2 4.2 0 0 1 7.5-2.6 4.2 4.2 0 0 1 7.5 2.6c0 5.6-7.5 10-7.5 10Z",
      },
    ],
  ],
  briefcase: [
    ["rect", { x: 3.5, y: 7.5, width: 17, height: 12, rx: 2.5 }],
    ["path", { d: "M9 7.5V6a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v1.5M3.5 12.5h17" }],
  ],
  users: [
    ["circle", { cx: 9, cy: 9, r: 3.5 }],
    ["path", { d: "M3 19.5a6 6 0 0 1 12 0M16 5.8a3.5 3.5 0 0 1 0 6.4M18 14.2a6 6 0 0 1 3 5.3" }],
  ],
  trend: [["path", { d: "M4 16.5 9.5 11l3.5 3.5L20 7.5M15 7.5h5v5" }]],
  flag: [["path", { d: "M5.5 21V4M5.5 4.5h11l-2 4 2 4h-11" }]],
  ball: [
    ["circle", { cx: 12, cy: 12, r: 8.5 }],
    [
      "path",
      {
        d: "m12 8.3 3.2 2.3-1.2 3.8h-4l-1.2-3.8L12 8.3ZM12 8.3V3.6M15.2 10.6l4.4-1.4M14 14.4l2.7 3.8M10 14.4l-2.7 3.8M8.8 10.6 4.4 9.2",
      },
    ],
  ],
  goal: [
    ["path", { d: "M3 18.5V6.5h18v12M3 18.5h18M7 6.5v12M11 6.5v12M15 6.5v12M3 10.5h18M3 14.5h18" }],
  ],
  whistle: [
    ["path", { d: "M14.5 9.5H21v3.5h-3.2a5.5 5.5 0 1 1-6.3-5.4l1.5 1.9h1.5Z" }],
    ["circle", { cx: 9.5, cy: 13, r: 1.5 }],
  ],
  pitch: [
    ["rect", { x: 3, y: 5, width: 18, height: 14, rx: 2 }],
    ["path", { d: "M12 5v14" }],
    ["circle", { cx: 12, cy: 12, r: 2.5 }],
    ["path", { d: "M3 9h3v6H3M21 9h-3v6h3" }],
  ],
  trophy: [
    [
      "path",
      {
        d: "M8 4.5h8v5a4 4 0 0 1-8 0v-5ZM8 6.5H5a3 3 0 0 0 3 3.5M16 6.5h3a3 3 0 0 1-3 3.5M12 13.5v3.5M8.5 20h7l-1-3h-5l-1 3Z",
      },
    ],
  ],
  shirt: [["path", { d: "M9 4 4 6.5l1.8 4.3L8 10v10h8V10l2.2.8L20 6.5 15 4a3 3 0 0 1-6 0Z" }]],
  stadium: [
    ["ellipse", { cx: 12, cy: 9, rx: 8.5, ry: 3.5 }],
    [
      "path",
      { d: "M3.5 9v6c0 1.9 3.8 3.5 8.5 3.5s8.5-1.6 8.5-3.5V9M8 12.2v5.9M16 12.2v5.9M12 12.5v6" },
    ],
  ],
  table: [
    ["rect", { x: 4, y: 4.5, width: 16, height: 15, rx: 2.5 }],
    ["path", { d: "M4 9.5h16M4 14.5h16M9.5 9.5v10" }],
  ],
  versus: [
    [
      "path",
      {
        d: "m4 6 3.5 12L11 6M20 7.5a3.5 3.5 0 0 0-3-1.5c-1.7 0-3 1-3 2.6 0 3.4 6.2 2 6.2 5.6 0 1.6-1.4 2.8-3.3 2.8a4 4 0 0 1-3.4-1.8",
      },
    ],
  ],
  live: [
    ["circle", { cx: 12, cy: 12, r: 3 }],
    ["path", { d: "M7.1 7.1a7 7 0 0 0 0 9.8M16.9 7.1a7 7 0 0 1 0 9.8" }],
  ],
  checklist: [
    ["rect", { x: 4, y: 4, width: 16, height: 16, rx: 3 }],
    ["path", { d: "m7.5 9 1.5 1.5L11.5 8M7.5 15l1.5 1.5 2.5-2.5M14 9.5h3M14 15.5h3" }],
  ],
  loader: [
    [
      "path",
      {
        d: "M12 4v3M12 17v3M4 12h3M17 12h3M6.3 6.3l2.1 2.1M15.6 15.6l2.1 2.1M6.3 17.7l2.1-2.1M15.6 8.4l2.1-2.1",
      },
    ],
  ],
  filter: [["path", { d: "M4 7h16M7 12h10M10 17h4" }]],
  panel: [
    ["rect", { x: 4, y: 4.5, width: 16, height: 15, rx: 2.5 }],
    ["path", { d: "M9.5 4.5v15" }],
  ],
  bars: [["path", { d: "M6 19.5v-6M12 19.5V5M18 19.5v-10" }]],
  dotsV: [
    ["circle", { cx: 12, cy: 6, r: 1 }],
    ["circle", { cx: 12, cy: 12, r: 1 }],
    ["circle", { cx: 12, cy: 18, r: 1 }],
  ],
  receipt: [
    ["path", { d: "M6.5 3.5h11v17l-2.75-1.6-2.75 1.6-2.75-1.6-2.75 1.6v-17ZM9.5 8h5M9.5 12h5" }],
  ],
  plane: [
    [
      "path",
      { d: "M10.5 13.5 4 11l1.5-1.5 6 .5 4-4.5a1.8 1.8 0 0 1 2.5 2.5l-4.5 4 .5 6L12.5 19.5 10 13" },
    ],
  ],
  scan: [
    [
      "path",
      {
        d: "M4 8.5V6a2 2 0 0 1 2-2h2.5M15.5 4H18a2 2 0 0 1 2 2v2.5M20 15.5V18a2 2 0 0 1-2 2h-2.5M8.5 20H6a2 2 0 0 1-2-2v-2.5M7 12h10",
      },
    ],
  ],
  wand: [
    [
      "path",
      {
        d: "m4 20 10-10M13 6l1-2.5L15 6l2.5 1L15 8l-1 2.5L13 8l-2.5-1L13 6ZM18.5 13l.6 1.4 1.4.6-1.4.6-.6 1.4-.6-1.4-1.4-.6 1.4-.6.6-1.4Z",
      },
    ],
  ],
  centerCircle: [
    ["rect", { x: 3, y: 4, width: 18, height: 16, rx: 2.5 }],
    ["path", { d: "M12 4v16" }],
    ["circle", { cx: 12, cy: 12, r: 3.5 }],
  ],
  user: [
    ["circle", { cx: 12, cy: 8, r: 3.5 }],
    ["path", { d: "M5 20a7 7 0 0 1 14 0" }],
  ],
  userPlus: [
    ["circle", { cx: 10, cy: 8, r: 3.5 }],
    ["path", { d: "M3.5 20a6.5 6.5 0 0 1 13 0M18.5 5v6M15.5 8h6" }],
  ],
  home: [
    [
      "path",
      {
        d: "M4 10.5 12 4l8 6.5V19a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19v-8.5ZM9.5 20.5v-6h5v6",
      },
    ],
  ],
  building: [
    ["path", { d: "M3.5 9 12 4l8.5 5M5.5 10v8M9.8 10v8M14.2 10v8M18.5 10v8M3.5 20.5h17" }],
  ],
  audit: [
    ["rect", { x: 5, y: 4.5, width: 14, height: 16, rx: 2.5 }],
    ["path", { d: "M9 3.5h6v3H9ZM8.5 11h7M8.5 15h5" }],
  ],
  logout: [["path", { d: "M14 4.5h3.5a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H14M10 16l-4-4 4-4M6 12h9" }]],
  database: [
    ["ellipse", { cx: 12, cy: 6, rx: 7, ry: 2.5 }],
    [
      "path",
      { d: "M5 6v12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5V6M5 12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5" },
    ],
  ],
  pen: [["path", { d: "M4.5 17.5 15 7a2.1 2.1 0 0 1 3 3L7.5 20.5h-3v-3ZM12.5 20.5h7" }]],
  check: [["path", { d: "m5 12.5 4.5 4.5L19 7.5" }]],
  arrowRight: [["path", { d: "M4.5 12h15M13.5 6l6 6-6 6" }]],
  arrowLeft: [["path", { d: "M19.5 12h-15M10.5 6l-6 6 6 6" }]],
  arrowDown: [["path", { d: "M12 4.5v15M6 13.5l6 6 6-6" }]],
  arrowUp: [["path", { d: "M12 19.5v-15M6 10.5l6-6 6 6" }]],
  chevronUp: [["path", { d: "m6 14.5 6-6 6 6" }]],
  close: [["path", { d: "M6 6l12 12M18 6 6 18" }]],
  minus: [["path", { d: "M5 12h14" }]],
  menu: [["path", { d: "M4 7h16M4 12h16M4 17h16" }]],
  shield: [["path", { d: "M12 3.5 19 6v5.5c0 4.4-3 7.7-7 9-4-1.3-7-4.6-7-9V6l7-2.5Z" }]],
  ring: [
    ["circle", { cx: 12, cy: 12, r: 7.5 }],
    ["circle", { cx: 12, cy: 12, r: 3 }],
  ],
  alert: [
    ["circle", { cx: 12, cy: 12, r: 8.5 }],
    ["path", { d: "M12 7.5v5.5M12 16.5h.01" }],
  ],
  alertFill: [
    [
      "path",
      {
        d: "M10.3 4.2a2 2 0 0 1 3.4 0l7.6 13.3a2 2 0 0 1-1.7 3H4.4a2 2 0 0 1-1.7-3L10.3 4.2ZM11 9h2v5h-2ZM11 15.5h2v2h-2Z",
        fill: "currentColor",
        stroke: "none",
        fillRule: "evenodd",
      },
    ],
  ],
  thumbFill: [
    [
      "path",
      {
        d: "M2.5 10H6v10H2.5ZM8 10l4-6.5c1.3 0 2.2 1.1 2 2.4L13.5 9.5h5.5a2 2 0 0 1 2 2.3l-1.2 6.5a2 2 0 0 1-2 1.7H8V10Z",
        fill: "currentColor",
        stroke: "none",
      },
    ],
  ],
  starFill: [
    [
      "polygon",
      {
        points:
          "12,2.8 14.7,8.9 21.3,9.3 16.2,13.6 17.8,20.2 12,16.6 6.2,20.2 7.8,13.6 2.7,9.3 9.3,8.9",
        fill: "currentColor",
        stroke: "none",
      },
    ],
  ],
  cartFill: [
    [
      "path",
      {
        d: "M6.6 5.5H21l-2.3 8.3a1.5 1.5 0 0 1-1.4 1.1H9.4a1.5 1.5 0 0 1-1.5-1.2L5.6 4.5H2.5V2.8h4.4Z",
        fill: "currentColor",
        stroke: "none",
      },
    ],
    ["circle", { cx: 9.5, cy: 19.3, r: 1.7, fill: "currentColor", stroke: "none" }],
    ["circle", { cx: 17, cy: 19.3, r: 1.7, fill: "currentColor", stroke: "none" }],
  ],
  gearFill: [
    [
      "circle",
      {
        cx: 12,
        cy: 12,
        r: 8.2,
        strokeWidth: 3.2,
        strokeDasharray: "3.2 3.24",
        strokeLinecap: "butt",
      },
    ],
    ["circle", { cx: 12, cy: 12, r: 5, strokeWidth: 3.6 }],
  ],
  sendFill: [
    [
      "path",
      {
        d: "M3 20.5 21.5 12 3 3.5l.2 6.6L15 12 3.2 13.9 3 20.5Z",
        fill: "currentColor",
        stroke: "none",
      },
    ],
  ],
  pinFill: [
    [
      "path",
      {
        d: "M12 2.5a7 7 0 0 0-7 7c0 5.2 7 12 7 12s7-6.8 7-12a7 7 0 0 0-7-7Zm0 4.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5Z",
        fill: "currentColor",
        stroke: "none",
        fillRule: "evenodd",
      },
    ],
  ],
  eyeFill: [
    [
      "path",
      {
        d: "M12 5c5 0 9 4.4 10 7-1 2.6-5 7-10 7S3 14.6 2 12c1-2.6 5-7 10-7Zm0 3.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7Zm0 1.8a1.7 1.7 0 1 1 0 3.4 1.7 1.7 0 0 1 0-3.4Z",
        fill: "currentColor",
        stroke: "none",
        fillRule: "evenodd",
      },
    ],
  ],
  lockFill: [
    [
      "path",
      {
        d: "M7.5 10V8a4.5 4.5 0 0 1 9 0v2H18a1.5 1.5 0 0 1 1.5 1.5v8A1.5 1.5 0 0 1 18 21H6a1.5 1.5 0 0 1-1.5-1.5v-8A1.5 1.5 0 0 1 6 10h1.5Zm2 0h5V8a2.5 2.5 0 0 0-5 0v2Zm2.5 4a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3Z",
        fill: "currentColor",
        stroke: "none",
        fillRule: "evenodd",
      },
    ],
  ],
  infoFill: [
    [
      "path",
      {
        d: "M12 2.5a9.5 9.5 0 1 1 0 19 9.5 9.5 0 0 1 0-19ZM11 10.5v6.5h2v-6.5Zm0-3.5v2h2V7Z",
        fill: "currentColor",
        stroke: "none",
        fillRule: "evenodd",
      },
    ],
  ],
  trashFill: [
    [
      "path",
      {
        d: "M8.5 3.5h7l.8 1.5H20v2H4V5h3.7ZM5.5 8h13l-1 11.5a1.8 1.8 0 0 1-1.8 1.5H8.3a1.8 1.8 0 0 1-1.8-1.5Z",
        fill: "currentColor",
        stroke: "none",
      },
    ],
  ],
  commentFill: [
    [
      "path",
      {
        d: "M4.5 3.5h15A1.5 1.5 0 0 1 21 5v11a1.5 1.5 0 0 1-1.5 1.5H7.5L3 21.5V5a1.5 1.5 0 0 1 1.5-1.5ZM7 7.5v1.8h10V7.5Zm0 3.5v1.8h10V11Zm0 3.5v1.8h7v-1.8Z",
        fill: "currentColor",
        stroke: "none",
        fillRule: "evenodd",
      },
    ],
  ],
  cameraFill: [
    [
      "path",
      {
        d: "M9 4h6l1.5 2H20a1.5 1.5 0 0 1 1.5 1.5v11A1.5 1.5 0 0 1 20 20H4a1.5 1.5 0 0 1-1.5-1.5v-11A1.5 1.5 0 0 1 4 6h3.5Zm3 4.5a4.3 4.3 0 1 0 0 8.6 4.3 4.3 0 0 0 0-8.6Zm0 2a2.3 2.3 0 1 1 0 4.6 2.3 2.3 0 0 1 0-4.6Z",
        fill: "currentColor",
        stroke: "none",
        fillRule: "evenodd",
      },
    ],
  ],
  dotsVFill: [
    ["circle", { cx: 12, cy: 5.5, r: 2, fill: "currentColor", stroke: "none" }],
    ["circle", { cx: 12, cy: 12, r: 2, fill: "currentColor", stroke: "none" }],
    ["circle", { cx: 12, cy: 18.5, r: 2, fill: "currentColor", stroke: "none" }],
  ],
  dotsHFill: [
    ["circle", { cx: 5.5, cy: 12, r: 2, fill: "currentColor", stroke: "none" }],
    ["circle", { cx: 12, cy: 12, r: 2, fill: "currentColor", stroke: "none" }],
    ["circle", { cx: 18.5, cy: 12, r: 2, fill: "currentColor", stroke: "none" }],
  ],
} as const satisfies Record<
  string,
  readonly (readonly [string, Record<string, string | number>])[]
>;

export type IconName = keyof typeof ICONS;
