/* @ds-bundle: {"format":4,"namespace":"BaseLima","components":[{"name":"Icon"},{"name":"IconStrip"},{"name":"ColorRing"},{"name":"TypeSpecimen"},{"name":"Button"},{"name":"IconButton"},{"name":"Tag"},{"name":"StatusChip"},{"name":"Callout"},{"name":"Avatar"},{"name":"IconTile"},{"name":"HeroTitle"},{"name":"SectionHeader"},{"name":"MetaStrip"},{"name":"StatBand"},{"name":"PullQuote"},{"name":"Statement"},{"name":"GanttTimeline"},{"name":"PhaseList"},{"name":"PrincipleList"},{"name":"ProblemGrid"},{"name":"InsightBars"},{"name":"MediaStatement"},{"name":"ProcessSteps"},{"name":"PersonaCard"},{"name":"ListCard"},{"name":"InsightCard"},{"name":"HierarchyTree"},{"name":"FeatureCard"},{"name":"ResultList"},{"name":"ReflectionCard"},{"name":"ClosingHero"},{"name":"Sidebar"},{"name":"PageHeader"},{"name":"KpiCard"},{"name":"ActivityFeed"},{"name":"StatusPanel"},{"name":"Select"},{"name":"FilterBar"},{"name":"DataTable"},{"name":"Cell"},{"name":"StepTabs"},{"name":"Field"},{"name":"Toggle"},{"name":"Notice"},{"name":"Alert"},{"name":"EntityHeader"},{"name":"InfoList"},{"name":"HistoryList"},{"name":"MiniStat"},{"name":"TeamBadge"},{"name":"MatchCard"},{"name":"FormGuide"},{"name":"PredictionBar"},{"name":"ExpectedGoals"},{"name":"ScoreMatrix"},{"name":"StandingsTable"},{"name":"FactorList"},{"name":"GoalTimeline"},{"name":"HeadToHead"}]} */
(function () {
var React = window.React;
var h = React.createElement;
var P = {"plus": [["path", {"d": "M12 5v14M5 12h14"}]], "paperclip": [["path", {"d": "M20 11.5 12.2 19.3a5 5 0 0 1-7.1-7.1l8.5-8.5a3.3 3.3 0 0 1 4.7 4.7l-8.5 8.5a1.7 1.7 0 0 1-2.4-2.4l7.8-7.8"}]], "mic": [["rect", {"x": 9, "y": 3, "width": 6, "height": 11, "rx": 3}], ["path", {"d": "M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"}]], "send": [["path", {"d": "M20.5 3.5 3.5 10.3l7 2.6 2.6 7 7.4-16.4ZM10.5 12.9l4.6-4.6"}]], "search": [["circle", {"cx": 11, "cy": 11, "r": 6.5}], ["path", {"d": "m16 16 4.5 4.5"}]], "chevronRight": [["path", {"d": "m9.5 6 6 6-6 6"}]], "chevronDown": [["path", {"d": "m6 9.5 6 6 6-6"}]], "chevronLeft": [["path", {"d": "m14.5 6-6 6 6 6"}]], "chat": [["path", {"d": "M4 6.5A2.5 2.5 0 0 1 6.5 4h11A2.5 2.5 0 0 1 20 6.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 3.5V17A2.5 2.5 0 0 1 4 14.5v-8Z"}]], "target": [["circle", {"cx": 12, "cy": 12, "r": 8}], ["circle", {"cx": 12, "cy": 12, "r": 4.5}], ["circle", {"cx": 12, "cy": 12, "r": 1}]], "calendar": [["rect", {"x": 4, "y": 5, "width": 16, "height": 15, "rx": 2.5}], ["path", {"d": "M4 9.5h16M8.5 3v4M15.5 3v4"}]], "tasks": [["rect", {"x": 4, "y": 4, "width": 16, "height": 16, "rx": 3}], ["path", {"d": "m8.5 12.2 2.4 2.4 4.8-5"}]], "memory": [["path", {"d": "M9 4.5a3 3 0 0 0-3 3v.2A3 3 0 0 0 4.5 13 3 3 0 0 0 7 18.4 2.6 2.6 0 0 0 12 19.5V5.6A2.6 2.6 0 0 0 9 4.5ZM15 4.5a3 3 0 0 1 3 3v.2a3 3 0 0 1 1.5 5.3 3 3 0 0 1-2.5 5.4 2.6 2.6 0 0 1-5 1.1"}]], "folder": [["path", {"d": "M3.5 7A2.5 2.5 0 0 1 6 4.5h3.3l2 2.5H18A2.5 2.5 0 0 1 20.5 9.5v8A2.5 2.5 0 0 1 18 20H6a2.5 2.5 0 0 1-2.5-2.5V7Z"}]], "settings": [["circle", {"cx": 12, "cy": 12, "r": 3}], ["path", {"d": "M12 3.5v2M12 18.5v2M3.5 12h2M18.5 12h2M6 6l1.4 1.4M16.6 16.6 18 18M6 18l1.4-1.4M16.6 7.4 18 6"}]], "help": [["circle", {"cx": 12, "cy": 12, "r": 8.5}], ["path", {"d": "M9.6 9.5a2.5 2.5 0 0 1 4.8 1c0 1.7-2.4 2-2.4 3.5M12 17h.01"}]], "sparkle": [["path", {"d": "M12 3.5 13.8 10.2 20.5 12l-6.7 1.8L12 20.5l-1.8-6.7L3.5 12l6.7-1.8L12 3.5Z"}]], "file": [["path", {"d": "M14 3.5H7.5A2 2 0 0 0 5.5 5.5v13a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V8l-4.5-4.5ZM14 3.5V8h4.5"}]], "image": [["rect", {"x": 4, "y": 4.5, "width": 16, "height": 15, "rx": 2.5}], ["circle", {"cx": 9, "cy": 9.5, "r": 1.5}], ["path", {"d": "m4.5 17 4.5-4.5 3.5 3.5 2.5-2.5 4.5 4.5"}]], "download": [["path", {"d": "M12 4v11M7.5 10.5 12 15l4.5-4.5M5 19.5h14"}]], "cloud": [["path", {"d": "M7.5 18.5a4 4 0 0 1-.6-8 5.5 5.5 0 0 1 10.6 1.4A3.4 3.4 0 0 1 17 18.5H7.5Z"}]], "clock": [["circle", {"cx": 12, "cy": 12, "r": 8.5}], ["path", {"d": "M12 7.5V12l3 2"}]], "link": [["path", {"d": "M10 14a3.5 3.5 0 0 0 5 0l3-3a3.5 3.5 0 0 0-5-5l-1 1M14 10a3.5 3.5 0 0 0-5 0l-3 3a3.5 3.5 0 0 0 5 5l1-1"}]], "notes": [["rect", {"x": 5, "y": 3.5, "width": 14, "height": 17, "rx": 2.5}], ["path", {"d": "M8.5 8h7M8.5 12h7M8.5 16h4"}]], "more": [["circle", {"cx": 6, "cy": 12, "r": 1}], ["circle", {"cx": 12, "cy": 12, "r": 1}], ["circle", {"cx": 18, "cy": 12, "r": 1}]], "info": [["circle", {"cx": 12, "cy": 12, "r": 8.5}], ["path", {"d": "M12 11v5M12 8h.01"}]], "sun": [["circle", {"cx": 12, "cy": 13, "r": 3.5}], ["path", {"d": "M12 4.5v2M5.5 7l1.4 1.4M18.5 7l-1.4 1.4M3.5 13h2M18.5 13h2M4.5 18.5h15M7.5 21h9"}]], "grid": [["rect", {"x": 4, "y": 4, "width": 6.5, "height": 6.5, "rx": 1.5}], ["rect", {"x": 13.5, "y": 4, "width": 6.5, "height": 6.5, "rx": 1.5}], ["rect", {"x": 4, "y": 13.5, "width": 6.5, "height": 6.5, "rx": 1.5}], ["rect", {"x": 13.5, "y": 13.5, "width": 6.5, "height": 6.5, "rx": 1.5}]], "list": [["path", {"d": "M9 6.5h11M9 12h11M9 17.5h11M4.5 6.5h.01M4.5 12h.01M4.5 17.5h.01"}]], "edit": [["path", {"d": "M4.5 19.5h4l10-10a2.8 2.8 0 0 0-4-4l-10 10v4ZM13.5 6.5l4 4"}]], "heart": [["path", {"d": "M12 19.5s-7.5-4.4-7.5-10a4.2 4.2 0 0 1 7.5-2.6 4.2 4.2 0 0 1 7.5 2.6c0 5.6-7.5 10-7.5 10Z"}]], "briefcase": [["rect", {"x": 3.5, "y": 7.5, "width": 17, "height": 12, "rx": 2.5}], ["path", {"d": "M9 7.5V6a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v1.5M3.5 12.5h17"}]], "users": [["circle", {"cx": 9, "cy": 9, "r": 3.5}], ["path", {"d": "M3 19.5a6 6 0 0 1 12 0M16 5.8a3.5 3.5 0 0 1 0 6.4M18 14.2a6 6 0 0 1 3 5.3"}]], "trend": [["path", {"d": "M4 16.5 9.5 11l3.5 3.5L20 7.5M15 7.5h5v5"}]], "flag": [["path", {"d": "M5.5 21V4M5.5 4.5h11l-2 4 2 4h-11"}]], "ball": [["circle", {"cx": 12, "cy": 12, "r": 8.5}], ["path", {"d": "m12 8.3 3.2 2.3-1.2 3.8h-4l-1.2-3.8L12 8.3ZM12 8.3V3.6M15.2 10.6l4.4-1.4M14 14.4l2.7 3.8M10 14.4l-2.7 3.8M8.8 10.6 4.4 9.2"}]], "goal": [["path", {"d": "M3 18.5V6.5h18v12M3 18.5h18M7 6.5v12M11 6.5v12M15 6.5v12M3 10.5h18M3 14.5h18"}]], "whistle": [["path", {"d": "M14.5 9.5H21v3.5h-3.2a5.5 5.5 0 1 1-6.3-5.4l1.5 1.9h1.5Z"}], ["circle", {"cx": 9.5, "cy": 13, "r": 1.5}]], "pitch": [["rect", {"x": 3, "y": 5, "width": 18, "height": 14, "rx": 2}], ["path", {"d": "M12 5v14"}], ["circle", {"cx": 12, "cy": 12, "r": 2.5}], ["path", {"d": "M3 9h3v6H3M21 9h-3v6h3"}]], "trophy": [["path", {"d": "M8 4.5h8v5a4 4 0 0 1-8 0v-5ZM8 6.5H5a3 3 0 0 0 3 3.5M16 6.5h3a3 3 0 0 1-3 3.5M12 13.5v3.5M8.5 20h7l-1-3h-5l-1 3Z"}]], "shirt": [["path", {"d": "M9 4 4 6.5l1.8 4.3L8 10v10h8V10l2.2.8L20 6.5 15 4a3 3 0 0 1-6 0Z"}]], "stadium": [["ellipse", {"cx": 12, "cy": 9, "rx": 8.5, "ry": 3.5}], ["path", {"d": "M3.5 9v6c0 1.9 3.8 3.5 8.5 3.5s8.5-1.6 8.5-3.5V9M8 12.2v5.9M16 12.2v5.9M12 12.5v6"}]], "table": [["rect", {"x": 4, "y": 4.5, "width": 16, "height": 15, "rx": 2.5}], ["path", {"d": "M4 9.5h16M4 14.5h16M9.5 9.5v10"}]], "versus": [["path", {"d": "m4 6 3.5 12L11 6M20 7.5a3.5 3.5 0 0 0-3-1.5c-1.7 0-3 1-3 2.6 0 3.4 6.2 2 6.2 5.6 0 1.6-1.4 2.8-3.3 2.8a4 4 0 0 1-3.4-1.8"}]], "live": [["circle", {"cx": 12, "cy": 12, "r": 3}], ["path", {"d": "M7.1 7.1a7 7 0 0 0 0 9.8M16.9 7.1a7 7 0 0 1 0 9.8"}]], "checklist": [["rect", {"x": 4, "y": 4, "width": 16, "height": 16, "rx": 3}], ["path", {"d": "m7.5 9 1.5 1.5L11.5 8M7.5 15l1.5 1.5 2.5-2.5M14 9.5h3M14 15.5h3"}]], "loader": [["path", {"d": "M12 4v3M12 17v3M4 12h3M17 12h3M6.3 6.3l2.1 2.1M15.6 15.6l2.1 2.1M6.3 17.7l2.1-2.1M15.6 8.4l2.1-2.1"}]], "filter": [["path", {"d": "M4 7h16M7 12h10M10 17h4"}]], "panel": [["rect", {"x": 4, "y": 4.5, "width": 16, "height": 15, "rx": 2.5}], ["path", {"d": "M9.5 4.5v15"}]], "bars": [["path", {"d": "M6 19.5v-6M12 19.5V5M18 19.5v-10"}]], "dotsV": [["circle", {"cx": 12, "cy": 6, "r": 1}], ["circle", {"cx": 12, "cy": 12, "r": 1}], ["circle", {"cx": 12, "cy": 18, "r": 1}]], "receipt": [["path", {"d": "M6.5 3.5h11v17l-2.75-1.6-2.75 1.6-2.75-1.6-2.75 1.6v-17ZM9.5 8h5M9.5 12h5"}]], "plane": [["path", {"d": "M10.5 13.5 4 11l1.5-1.5 6 .5 4-4.5a1.8 1.8 0 0 1 2.5 2.5l-4.5 4 .5 6L12.5 19.5 10 13"}]], "scan": [["path", {"d": "M4 8.5V6a2 2 0 0 1 2-2h2.5M15.5 4H18a2 2 0 0 1 2 2v2.5M20 15.5V18a2 2 0 0 1-2 2h-2.5M8.5 20H6a2 2 0 0 1-2-2v-2.5M7 12h10"}]], "wand": [["path", {"d": "m4 20 10-10M13 6l1-2.5L15 6l2.5 1L15 8l-1 2.5L13 8l-2.5-1L13 6ZM18.5 13l.6 1.4 1.4.6-1.4.6-.6 1.4-.6-1.4-1.4-.6 1.4-.6.6-1.4Z"}]], "centerCircle": [["rect", {"x": 3, "y": 4, "width": 18, "height": 16, "rx": 2.5}], ["path", {"d": "M12 4v16"}], ["circle", {"cx": 12, "cy": 12, "r": 3.5}]], "user": [["circle", {"cx": 12, "cy": 8, "r": 3.5}], ["path", {"d": "M5 20a7 7 0 0 1 14 0"}]], "userPlus": [["circle", {"cx": 10, "cy": 8, "r": 3.5}], ["path", {"d": "M3.5 20a6.5 6.5 0 0 1 13 0M18.5 5v6M15.5 8h6"}]], "home": [["path", {"d": "M4 10.5 12 4l8 6.5V19a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19v-8.5ZM9.5 20.5v-6h5v6"}]], "building": [["path", {"d": "M3.5 9 12 4l8.5 5M5.5 10v8M9.8 10v8M14.2 10v8M18.5 10v8M3.5 20.5h17"}]], "audit": [["rect", {"x": 5, "y": 4.5, "width": 14, "height": 16, "rx": 2.5}], ["path", {"d": "M9 3.5h6v3H9ZM8.5 11h7M8.5 15h5"}]], "logout": [["path", {"d": "M14 4.5h3.5a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H14M10 16l-4-4 4-4M6 12h9"}]], "database": [["ellipse", {"cx": 12, "cy": 6, "rx": 7, "ry": 2.5}], ["path", {"d": "M5 6v12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5V6M5 12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5"}]], "pen": [["path", {"d": "M4.5 17.5 15 7a2.1 2.1 0 0 1 3 3L7.5 20.5h-3v-3ZM12.5 20.5h7"}]], "check": [["path", {"d": "m5 12.5 4.5 4.5L19 7.5"}]], "arrowRight": [["path", {"d": "M4.5 12h15M13.5 6l6 6-6 6"}]], "arrowLeft": [["path", {"d": "M19.5 12h-15M10.5 6l-6 6 6 6"}]], "arrowDown": [["path", {"d": "M12 4.5v15M6 13.5l6 6 6-6"}]], "arrowUp": [["path", {"d": "M12 19.5v-15M6 10.5l6-6 6 6"}]], "chevronUp": [["path", {"d": "m6 14.5 6-6 6 6"}]], "close": [["path", {"d": "M6 6l12 12M18 6 6 18"}]], "minus": [["path", {"d": "M5 12h14"}]], "menu": [["path", {"d": "M4 7h16M4 12h16M4 17h16"}]], "shield": [["path", {"d": "M12 3.5 19 6v5.5c0 4.4-3 7.7-7 9-4-1.3-7-4.6-7-9V6l7-2.5Z"}]], "ring": [["circle", {"cx": 12, "cy": 12, "r": 7.5}], ["circle", {"cx": 12, "cy": 12, "r": 3}]], "alert": [["circle", {"cx": 12, "cy": 12, "r": 8.5}], ["path", {"d": "M12 7.5v5.5M12 16.5h.01"}]], "alertFill": [["path", {"d": "M10.3 4.2a2 2 0 0 1 3.4 0l7.6 13.3a2 2 0 0 1-1.7 3H4.4a2 2 0 0 1-1.7-3L10.3 4.2ZM11 9h2v5h-2ZM11 15.5h2v2h-2Z", "fill": "currentColor", "stroke": "none", "fillRule": "evenodd"}]], "thumbFill": [["path", {"d": "M2.5 10H6v10H2.5ZM8 10l4-6.5c1.3 0 2.2 1.1 2 2.4L13.5 9.5h5.5a2 2 0 0 1 2 2.3l-1.2 6.5a2 2 0 0 1-2 1.7H8V10Z", "fill": "currentColor", "stroke": "none"}]], "starFill": [["polygon", {"points": "12,2.8 14.7,8.9 21.3,9.3 16.2,13.6 17.8,20.2 12,16.6 6.2,20.2 7.8,13.6 2.7,9.3 9.3,8.9", "fill": "currentColor", "stroke": "none"}]], "cartFill": [["path", {"d": "M6.6 5.5H21l-2.3 8.3a1.5 1.5 0 0 1-1.4 1.1H9.4a1.5 1.5 0 0 1-1.5-1.2L5.6 4.5H2.5V2.8h4.4Z", "fill": "currentColor", "stroke": "none"}], ["circle", {"cx": 9.5, "cy": 19.3, "r": 1.7, "fill": "currentColor", "stroke": "none"}], ["circle", {"cx": 17, "cy": 19.3, "r": 1.7, "fill": "currentColor", "stroke": "none"}]], "gearFill": [["circle", {"cx": 12, "cy": 12, "r": 8.2, "strokeWidth": 3.2, "strokeDasharray": "3.2 3.24", "strokeLinecap": "butt"}], ["circle", {"cx": 12, "cy": 12, "r": 5, "strokeWidth": 3.6}]], "sendFill": [["path", {"d": "M3 20.5 21.5 12 3 3.5l.2 6.6L15 12 3.2 13.9 3 20.5Z", "fill": "currentColor", "stroke": "none"}]], "pinFill": [["path", {"d": "M12 2.5a7 7 0 0 0-7 7c0 5.2 7 12 7 12s7-6.8 7-12a7 7 0 0 0-7-7Zm0 4.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5Z", "fill": "currentColor", "stroke": "none", "fillRule": "evenodd"}]], "eyeFill": [["path", {"d": "M12 5c5 0 9 4.4 10 7-1 2.6-5 7-10 7S3 14.6 2 12c1-2.6 5-7 10-7Zm0 3.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7Zm0 1.8a1.7 1.7 0 1 1 0 3.4 1.7 1.7 0 0 1 0-3.4Z", "fill": "currentColor", "stroke": "none", "fillRule": "evenodd"}]], "lockFill": [["path", {"d": "M7.5 10V8a4.5 4.5 0 0 1 9 0v2H18a1.5 1.5 0 0 1 1.5 1.5v8A1.5 1.5 0 0 1 18 21H6a1.5 1.5 0 0 1-1.5-1.5v-8A1.5 1.5 0 0 1 6 10h1.5Zm2 0h5V8a2.5 2.5 0 0 0-5 0v2Zm2.5 4a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3Z", "fill": "currentColor", "stroke": "none", "fillRule": "evenodd"}]], "infoFill": [["path", {"d": "M12 2.5a9.5 9.5 0 1 1 0 19 9.5 9.5 0 0 1 0-19ZM11 10.5v6.5h2v-6.5Zm0-3.5v2h2V7Z", "fill": "currentColor", "stroke": "none", "fillRule": "evenodd"}]], "trashFill": [["path", {"d": "M8.5 3.5h7l.8 1.5H20v2H4V5h3.7ZM5.5 8h13l-1 11.5a1.8 1.8 0 0 1-1.8 1.5H8.3a1.8 1.8 0 0 1-1.8-1.5Z", "fill": "currentColor", "stroke": "none"}]], "commentFill": [["path", {"d": "M4.5 3.5h15A1.5 1.5 0 0 1 21 5v11a1.5 1.5 0 0 1-1.5 1.5H7.5L3 21.5V5a1.5 1.5 0 0 1 1.5-1.5ZM7 7.5v1.8h10V7.5Zm0 3.5v1.8h10V11Zm0 3.5v1.8h7v-1.8Z", "fill": "currentColor", "stroke": "none", "fillRule": "evenodd"}]], "cameraFill": [["path", {"d": "M9 4h6l1.5 2H20a1.5 1.5 0 0 1 1.5 1.5v11A1.5 1.5 0 0 1 20 20H4a1.5 1.5 0 0 1-1.5-1.5v-11A1.5 1.5 0 0 1 4 6h3.5Zm3 4.5a4.3 4.3 0 1 0 0 8.6 4.3 4.3 0 0 0 0-8.6Zm0 2a2.3 2.3 0 1 1 0 4.6 2.3 2.3 0 0 1 0-4.6Z", "fill": "currentColor", "stroke": "none", "fillRule": "evenodd"}]], "dotsVFill": [["circle", {"cx": 12, "cy": 5.5, "r": 2, "fill": "currentColor", "stroke": "none"}], ["circle", {"cx": 12, "cy": 12, "r": 2, "fill": "currentColor", "stroke": "none"}], ["circle", {"cx": 12, "cy": 18.5, "r": 2, "fill": "currentColor", "stroke": "none"}]], "dotsHFill": [["circle", {"cx": 5.5, "cy": 12, "r": 2, "fill": "currentColor", "stroke": "none"}], ["circle", {"cx": 12, "cy": 12, "r": 2, "fill": "currentColor", "stroke": "none"}], ["circle", {"cx": 18.5, "cy": 12, "r": 2, "fill": "currentColor", "stroke": "none"}]]};
// Corpo do bundle: roda dentro de uma IIFE que já define React, h e P (os ícones).

function cx() {
  var out = [];
  for (var i = 0; i < arguments.length; i++)
    if (arguments[i]) out.push(arguments[i]);
  return out.join(" ");
}
function pct(n) {
  return Math.round(n * 100) + "%";
}
function dec(n, d) {
  return n.toFixed(d == null ? 1 : d).replace(".", ",");
}

function Icon(props) {
  var size = props.size || 18;
  var parts = P[props.name] || P.info;
  return h(
    "svg",
    {
      className: cx("lm-icon", props.className),
      width: size,
      height: size,
      viewBox: "0 0 24 24",
      fill: "none",
      stroke: "currentColor",
      strokeWidth: props.strokeWidth || 1.5,
      strokeLinecap: "round",
      strokeLinejoin: "round",
      "aria-hidden": props.label ? undefined : true,
      role: props.label ? "img" : undefined,
      "aria-label": props.label,
    },
    parts.map(function (p, i) {
      return h(p[0], Object.assign({ key: i }, p[1]));
    }),
  );
}

// ---------- componentes do sistema ----------

function pad2(i) {
  return (i < 9 ? "0" : "") + (i + 1);
}
function lines(t) {
  // título em várias linhas: aceita string com \n ou lista
  var arr = Array.isArray(t) ? t : String(t).split("\n");
  return arr.map(function (l, i) {
    return h(React.Fragment, { key: i }, i ? h("br") : null, l);
  });
}

// ----- Fundamentos -----

function IconStrip(props) {
  return h(
    "div",
    {
      className: "lm-iconstrip",
      role: "list",
      "aria-label": props.label || "Ícones",
    },
    (props.icons || []).map(function (n) {
      return h(
        "span",
        { key: n, role: "listitem", className: "lm-iconstrip-i", title: n },
        h(Icon, { name: n, size: props.size || 22, strokeWidth: 2 }),
      );
    }),
  );
}

function ColorRing(props) {
  var size = props.size || 120;
  return h(
    "figure",
    { className: "lm-ring" },
    h(
      "svg",
      {
        width: size,
        height: size,
        viewBox: "0 0 100 100",
        "aria-hidden": true,
      },
      h("circle", {
        cx: 50,
        cy: 50,
        r: 35.5,
        fill: "none",
        stroke: props.color,
        strokeWidth: 29,
      }),
    ),
    props.name
      ? h(
          "figcaption",
          { className: "lm-col", style: { gap: 2 } },
          h("span", { className: "title-sm" }, props.name),
          props.value
            ? h("span", { className: "caption lm-faint" }, props.value)
            : null,
        )
      : null,
  );
}

function TypeSpecimen(props) {
  var weights = props.weights || [
    { name: "Light", weight: 300 },
    { name: "Regular", weight: 400 },
    { name: "Medium", weight: 500 },
    { name: "Semibold", weight: 600 },
    { name: "Bold", weight: 700 },
  ];
  var rows = props.rows || ["ABCDEFGHIJ", "KLMNOPQRS", "TUVWXYZ"];
  return h(
    "div",
    { className: "lm-specimen" },
    props.eyebrow
      ? h("p", { className: "eyebrow lm-accent" }, props.eyebrow)
      : null,
    h(
      "h3",
      { className: "lm-specimen-name" },
      props.family || "Plus Jakarta Sans",
    ),
    h(
      "div",
      { className: "lm-specimen-grid" },
      weights.map(function (w) {
        return h(
          "div",
          {
            key: w.name,
            className: "lm-col",
            style: { fontWeight: w.weight, gap: 14 },
          },
          h("span", { className: "lm-specimen-w" }, w.name.toUpperCase()),
          h(
            "span",
            { className: "lm-specimen-abc" },
            rows.map(function (r, i) {
              return h("span", { key: i }, r);
            }),
          ),
        );
      }),
    ),
  );
}

// ----- Ações e rótulos -----

function Button(props) {
  var variant = props.variant || "primary";
  var size = props.size || "md";
  var rest = Object.assign({}, props);
  [
    "variant",
    "size",
    "icon",
    "iconEnd",
    "block",
    "children",
    "className",
  ].forEach(function (k) {
    delete rest[k];
  });
  return h(
    "button",
    Object.assign({ type: "button" }, rest, {
      className: cx(
        "lm-btn",
        "lm-btn-" + variant,
        "lm-btn-" + size,
        props.block && "lm-btn-block",
        props.className,
      ),
    }),
    props.icon
      ? h(Icon, { name: props.icon, size: size === "sm" ? 14 : 18 })
      : null,
    h("span", null, props.children),
    props.iconEnd
      ? h(Icon, { name: props.iconEnd, size: size === "sm" ? 14 : 18 })
      : null,
  );
}

function IconButton(props) {
  var rest = Object.assign({}, props);
  ["icon", "label", "variant", "className"].forEach(function (k) {
    delete rest[k];
  });
  return h(
    "button",
    Object.assign(
      { type: "button", "aria-label": props.label, title: props.label },
      rest,
      {
        className: cx(
          "lm-iconbtn",
          "lm-iconbtn-" + (props.variant || "ghost"),
          props.className,
        ),
      },
    ),
    h(Icon, { name: props.icon, size: 18 }),
  );
}

function Tag(props) {
  return h(
    "span",
    {
      className: cx(
        "lm-tag",
        "tag",
        props.tone === "accent" && "lm-tag-accent",
      ),
    },
    props.children,
  );
}

function StatusChip(props) {
  var tone = props.tone || "accent";
  return h(
    "span",
    { className: cx("lm-chip", "lm-chip-" + tone) },
    props.dot
      ? h("span", { className: "lm-chip-dot", "aria-hidden": true })
      : null,
    props.children,
  );
}

function Callout(props) {
  if (props.variant === "ribbon") {
    return h(
      "span",
      {
        className: "lm-ribbon",
        style: {
          transform:
            "rotate(" + (props.rotate == null ? -18 : props.rotate) + "deg)",
        },
      },
      h(Icon, { name: props.icon || "arrowDown", size: 16, strokeWidth: 2 }),
      props.children,
    );
  }
  return h(
    "span",
    { className: "lm-callout" },
    props.index ? h("span", { className: "lm-callout-n" }, props.index) : null,
    h("span", null, props.children),
  );
}

// ----- Identidade -----

function initialsOf(name) {
  return String(name || "")
    .split(/[\s-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map(function (w) {
      return w[0];
    })
    .join("")
    .toUpperCase();
}

function Avatar(props) {
  var size = props.size || 36;
  var label = props.initials || initialsOf(props.name);
  return h(
    "span",
    {
      className: cx("lm-avatar", props.shape === "square" && "lm-avatar-sq"),
      style: { width: size, height: size, fontSize: Math.round(size * 0.36) },
      role: "img",
      "aria-label": props.name || label,
    },
    props.src ? h("img", { src: props.src, alt: "" }) : label,
    props.presence
      ? h("span", {
          className: "lm-avatar-dot",
          style: {
            width: Math.max(8, size * 0.13),
            height: Math.max(8, size * 0.13),
          },
          "aria-hidden": true,
        })
      : null,
  );
}

function IconTile(props) {
  var s = { sm: 32, md: 44, lg: 52 }[props.size || "md"];
  return h(
    "span",
    { className: "lm-tile", style: { width: s, height: s } },
    h(Icon, {
      name: props.icon,
      size: Math.max(16, Math.round(s * 0.45)),
      label: props.label,
    }),
  );
}

// ----- Estudo de caso -----

function HeroTitle(props) {
  return h(
    "header",
    { className: "lm-hero" },
    props.kicker
      ? h("p", { className: "kicker lm-accent" }, props.kicker)
      : null,
    h("h1", { className: "display-xl lm-hero-t" }, lines(props.title)),
    props.description
      ? h("p", { className: "body-lg lm-soft lm-hero-d" }, props.description)
      : null,
    props.tags && props.tags.length
      ? h(
          "div",
          { className: "lm-row lm-wrap", style: { gap: 10 } },
          props.tags.map(function (t) {
            return h(Tag, { key: t }, t);
          }),
        )
      : null,
  );
}

function SectionHeader(props) {
  return h(
    "header",
    { className: cx("lm-section", props.description && "lm-section-split") },
    h(
      "div",
      { className: "lm-col", style: { gap: 14 } },
      props.eyebrow
        ? h("p", { className: "eyebrow lm-accent" }, props.eyebrow)
        : null,
      h(
        "h2",
        { className: props.caps ? "display lm-caps" : "title-xl" },
        lines(props.title),
      ),
    ),
    props.description
      ? h(
          "p",
          { className: "body lm-muted lm-section-d" },
          props.description,
        )
      : null,
  );
}

function MetaStrip(props) {
  return h(
    "dl",
    { className: "lm-meta" },
    (props.items || []).map(function (it, i) {
      return h(
        "div",
        { key: i, className: "lm-meta-c" },
        h("dt", { className: "label lm-faint" }, it.label),
        h("dd", { className: "body-lg" }, it.value),
      );
    }),
  );
}

function StatBand(props) {
  return h(
    "div",
    { className: "lm-band" },
    (props.items || []).map(function (it, i) {
      return h(
        "div",
        { key: i, className: "lm-band-c" },
        h(
          "span",
          { className: cx("number-lg", it.tone === "ink" ? "" : "lm-accent") },
          it.value,
        ),
        h(
          "span",
          { className: "lm-col", style: { gap: 4 } },
          h("span", { className: "title-sm" }, it.title),
          it.description
            ? h("span", { className: "body-sm lm-muted" }, it.description)
            : null,
        ),
      );
    }),
  );
}

function PullQuote(props) {
  return h(
    "figure",
    { className: "lm-pull" },
    h(
      "blockquote",
      { className: "lm-col", style: { gap: 10 } },
      h("span", { className: "lm-pull-mark", "aria-hidden": true }, "“"),
      h("p", { className: "quote" }, props.quote),
    ),
    props.aside
      ? h(
          "div",
          { className: "lm-col lm-pull-aside", style: { gap: 18 } },
          [].concat(props.aside).map(function (p, i) {
            return h("p", { key: i, className: "body lm-soft" }, p);
          }),
        )
      : null,
  );
}

function Statement(props) {
  return h(
    "p",
    {
      className: cx(
        props.tone === "plain" ? "title" : "statement",
        "lm-statement",
      ),
    },
    props.children,
  );
}

function GanttTimeline(props) {
  var periods = props.periods || [];
  var n = periods.length;
  var span = n - 0.5; // cada período tem uma trilha de meia largura; a última fecha a régua
  var rows = props.rows || 3;
  var rowH = props.rowHeight || 84;
  var top = 48;
  var height = top + rows * rowH + 56;
  function x(u) {
    return (u / span) * 100 + "%";
  }
  return h(
    "div",
    {
      className: "lm-gantt",
      role: "img",
      "aria-label": props.label || "Linha do tempo",
    },
    h(
      "div",
      { className: "lm-gantt-head" },
      periods.map(function (p, i) {
        return h(
          "span",
          { key: i, className: "body lm-soft", style: { left: x(i) } },
          p,
        );
      }),
    ),
    h(
      "div",
      { className: "lm-gantt-body", style: { height: height } },
      periods.map(function (p, i) {
        return h("span", {
          key: i,
          className: "lm-gantt-track",
          style: { left: x(i), width: x(0.5) },
        });
      }),
      (props.tasks || []).map(function (t, i) {
        return h(
          "span",
          {
            key: i,
            className: "lm-gantt-task",
            style: {
              left: x(t.from),
              width: x(t.to - t.from),
              top: top + t.row * rowH,
              height: rowH,
            },
          },
          h("span", { className: "title-sm" }, t.label),
        );
      }),
    ),
  );
}

function PhaseList(props) {
  return h(
    "div",
    {
      className: "lm-phases",
      style: {
        gridTemplateColumns: props.columns || "repeat(3, minmax(0, 1fr))",
      },
    },
    (props.phases || []).map(function (ph, i) {
      return h(
        "section",
        {
          key: i,
          className: "lm-phase",
          style: ph.span ? { gridColumn: "span " + ph.span } : null,
        },
        h(
          "h3",
          { className: "lm-phase-h title-sm" },
          pad2(i) + " – " + ph.title,
        ),
        h(
          "ul",
          { className: "lm-bullets body" },
          (ph.items || []).map(function (it, j) {
            return h("li", { key: j }, it);
          }),
        ),
      );
    }),
  );
}

function PrincipleList(props) {
  return h(
    "section",
    { className: "lm-principles" },
    h(
      "div",
      { className: "lm-col", style: { gap: 18 } },
      props.eyebrow
        ? h("p", { className: "eyebrow lm-accent" }, props.eyebrow)
        : null,
      props.title
        ? h("h2", { className: "title-lg" }, lines(props.title))
        : null,
      props.description
        ? h(
            "p",
            { className: "body lm-muted", style: { maxWidth: 320 } },
            props.description,
          )
        : null,
    ),
    h(
      "ol",
      { className: "lm-plist" },
      (props.items || []).map(function (it, i) {
        return h(
          "li",
          { key: i, className: "lm-plist-r" },
          h("span", { className: "lm-plist-n lm-accent" }, pad2(i)),
          h(
            "span",
            { className: "lm-col", style: { gap: 6, flex: 1 } },
            h("span", { className: "body-lg" }, it.title),
            it.description
              ? h("span", { className: "body lm-muted" }, it.description)
              : null,
          ),
          h(Icon, { name: "arrowRight", size: 18, className: "lm-faint" }),
        );
      }),
    ),
  );
}

function ProblemGrid(props) {
  return h(
    "div",
    { className: "lm-problems", style: { gridTemplateRows: "repeat(" + Math.ceil((props.items || []).length / 2) + ", auto)" } },
    (props.items || []).map(function (it, i) {
      return h(
        "article",
        { key: i, className: "lm-problem" },
        h(
          "div",
          { className: "lm-row lm-between lm-top" },
          h("span", { className: "index lm-faint" }, pad2(i)),
          h(IconTile, { icon: it.icon || "info", size: "lg" }),
        ),
        h("h3", { className: "title" }, it.title),
        it.description
          ? h("p", { className: "body-lg lm-muted" }, it.description)
          : null,
      );
    }),
  );
}

var BAR_TONES = ["accent", "accent-700", "accent-900"];

function InsightBars(props) {
  return h(
    "figure",
    { className: "lm-ibars" },
    props.title
      ? h("figcaption", { className: "lm-ibars-t body-lg" }, props.title)
      : null,
    h(
      "div",
      { className: "lm-col", style: { gap: 6 } },
      (props.items || []).map(function (it, i) {
        return h(
          "div",
          { key: i, className: "lm-ibars-r" },
          h("span", {
            className:
              "lm-ibars-b lm-fill-" + (it.tone || BAR_TONES[Math.min(i, 2)]),
            style: { width: "calc((100% - 72px) * " + it.value + ")" },
          }),
          h(
            "span",
            { className: "title-sm lm-ibars-v" },
            it.text || pct(it.value),
          ),
          it.label ? h("span", { className: "lm-sr" }, it.label) : null,
        );
      }),
    ),
  );
}

function MediaStatement(props) {
  return h(
    "figure",
    {
      className: "lm-media",
      style: props.image
        ? { backgroundImage: "url(" + props.image + ")" }
        : null,
    },
    h("span", { className: "lm-media-veil", "aria-hidden": true }),
    h(
      "figcaption",
      { className: "lm-media-c" },
      h("p", { className: "title-xl" }, lines(props.title)),
      props.description
        ? h("p", { className: "body-lg lm-muted" }, props.description)
        : null,
    ),
  );
}

function ProcessSteps(props) {
  var steps = props.steps || [];
  return h(
    "section",
    { className: "lm-col", style: { gap: 28 } },
    props.title || props.eyebrow
      ? h(
          "div",
          { className: "lm-col", style: { gap: 8 } },
          props.eyebrow
            ? h(
                "p",
                { className: "eyebrow lm-accent", style: { fontWeight: 400 } },
                props.eyebrow,
              )
            : null,
          props.title
            ? h("h2", { className: "display lm-caps" }, props.title)
            : null,
        )
      : null,
    h(
      "ol",
      {
        className: "lm-steps",
        style: {
          gridTemplateColumns: "repeat(" + steps.length + ", minmax(0, 1fr))",
        },
      },
      steps.map(function (s, i) {
        return h(
          "li",
          { key: i, className: "lm-col", style: { gap: 10 } },
          h(
            "span",
            { className: "lm-steps-rail", "aria-hidden": true },
            h("span", { className: "lm-steps-dot" }),
            i < steps.length - 1
              ? h("span", { className: "lm-steps-dash" })
              : null,
          ),
          h("h3", { className: "title", style: { marginTop: 18 } }, s.title),
          s.description
            ? h("p", { className: "body-lg lm-soft" }, s.description)
            : null,
        );
      }),
    ),
  );
}

function PersonaCard(props) {
  return h(
    "article",
    { className: "lm-persona" },
    h(Avatar, {
      name: props.name,
      initials: props.initials,
      size: 88,
      presence: true,
    }),
    props.tag
      ? h("span", { style: { marginTop: 28 } }, h(Tag, null, props.tag))
      : null,
    h("h3", { className: "title-lg", style: { marginTop: 28 } }, props.name),
    props.role
      ? h(
          "p",
          { className: "body lm-muted", style: { marginTop: 8 } },
          props.role,
        )
      : null,
    props.quote
      ? h(
          "blockquote",
          { className: "lm-persona-q body" },
          "“" + props.quote + "”",
        )
      : null,
    props.stats
      ? h(
          "dl",
          { className: "lm-persona-s" },
          props.stats.map(function (s, i) {
            return h(
              "div",
              { key: i, className: "lm-col", style: { gap: 2 } },
              h("dt", { className: "body-sm lm-muted lm-caps" }, s.label),
              h(
                "dd",
                { className: "title-sm", style: { fontWeight: 700 } },
                s.value,
              ),
            );
          }),
        )
      : null,
  );
}

function ListCard(props) {
  return h(
    "section",
    { className: "lm-listcard" },
    h("h3", { className: "kicker lm-accent" }, props.title),
    h(
      "ul",
      { className: "lm-dots body-lg" },
      (props.items || []).map(function (it, i) {
        return h("li", { key: i }, it);
      }),
    ),
  );
}

function InsightCard(props) {
  return h(
    "section",
    { className: "lm-insight" },
    props.label ? h("p", { className: "kicker" }, props.label) : null,
    h("p", { className: "title-lg" }, props.children),
  );
}

function HierarchyTree(props) {
  var br = props.branches || [];
  return h(
    "figure",
    {
      className: "lm-tree",
      role: "group",
      "aria-label": props.label || props.root,
    },
    h(
      "div",
      { className: "lm-tree-root" },
      h("span", { className: "lm-tree-rootn body-sm" }, props.root),
    ),
    h(
      "div",
      {
        className: "lm-tree-cols",
        style: {
          gridTemplateColumns: "repeat(" + br.length + ", minmax(0, 1fr))",
        },
      },
      br.map(function (b, i) {
        return h(
          "div",
          {
            key: i,
            className: cx(
              "lm-tree-col",
              i === 0 && "lm-tree-first",
              i === br.length - 1 && "lm-tree-last",
            ),
          },
          h("span", { className: "lm-tree-node lm-tree-parent body" }, b.label),
          (b.children || []).map(function (c, j) {
            return h(
              "span",
              { key: j, className: "lm-tree-node body lm-muted" },
              c,
            );
          }),
        );
      }),
    ),
  );
}

function FeatureCard(props) {
  return h(
    "article",
    { className: "lm-feature" },
    h("span", { className: "index lm-faint" }, props.index),
    h(IconTile, { icon: props.icon || "check", size: "md" }),
    h(
      "div",
      { className: "lm-col", style: { gap: 10, marginTop: "auto" } },
      h("h3", { className: "title-sm", style: { fontSize: 18 } }, props.title),
      props.description
        ? h("p", { className: "body lm-muted" }, props.description)
        : null,
    ),
  );
}

function ResultList(props) {
  return h(
    "ul",
    { className: "lm-results" },
    (props.items || []).map(function (it, i) {
      return h(
        "li",
        { key: i, className: "lm-results-r" },
        h("span", { className: "number-xl lm-accent" }, it.value),
        h("span", { className: "body lm-muted" }, it.text),
      );
    }),
  );
}

function ReflectionCard(props) {
  return h(
    "aside",
    { className: "lm-reflect" },
    props.label
      ? h(
          "p",
          { className: "label lm-faint", style: { fontSize: 12 } },
          props.label,
        )
      : null,
    h(
      "p",
      { className: "body-lg", style: { fontSize: 18, lineHeight: "30px" } },
      props.children,
    ),
    h("span", { className: "lm-reflect-rule", "aria-hidden": true }),
    props.note ? h("p", { className: "body-sm lm-muted" }, props.note) : null,
  );
}

function ClosingHero(props) {
  var f = props.footer || {};
  return h(
    "section",
    {
      className: "lm-closing",
      style: props.art ? { backgroundImage: "url(" + props.art + ")" } : null,
    },
    h(
      "div",
      { className: "lm-col", style: { gap: 18 } },
      props.eyebrow
        ? h("p", { className: "eyebrow lm-accent" }, props.eyebrow)
        : null,
      h("h2", { className: "display-xl lm-closing-t" }, props.title),
    ),
    props.cta
      ? h(
          "div",
          null,
          h(
            Button,
            { variant: "primary", size: "lg", iconEnd: "arrowRight" },
            props.cta,
          ),
        )
      : null,
    h(
      "footer",
      { className: "lm-closing-f caption lm-faint" },
      h("span", { className: "lm-caps" }, f.left),
      h(
        "nav",
        { className: "lm-row", style: { gap: 28 } },
        (f.links || []).map(function (l) {
          return h("a", { key: l, href: "#", className: "lm-caps lm-link" }, l);
        }),
      ),
    ),
  );
}

// ----- Produto (as telas dentro dos notebooks) -----

function Sidebar(props) {
  var u = props.user;
  return h(
    "nav",
    {
      className: "lm-side",
      "aria-label": props.label || "Navegação principal",
    },
    h(
      "div",
      { className: "lm-col", style: { gap: 18 } },
      (props.groups || []).map(function (g, i) {
        return h(
          "div",
          { key: i, className: "lm-col", style: { gap: 2 } },
          g.label ? h("p", { className: "lm-side-g" }, g.label) : null,
          (g.items || []).map(function (it, j) {
            return h(
              "a",
              {
                key: j,
                href: "#",
                className: cx("lm-side-i body-sm", it.active && "lm-side-on"),
                "aria-current": it.active ? "page" : undefined,
              },
              h(Icon, { name: it.icon || "grid", size: 17 }),
              h("span", null, it.label),
              it.badge != null
                ? h("span", { className: "lm-side-b" }, it.badge)
                : null,
            );
          }),
        );
      }),
    ),
    u
      ? h(
          "div",
          { className: "lm-side-u" },
          h(Avatar, { name: u.name, size: 32, src: u.src }),
          h(
            "span",
            { className: "lm-col", style: { gap: 0, flex: 1, minWidth: 0 } },
            h("span", { className: "body-sm lm-strong" }, u.name),
            h("span", { className: "caption lm-muted" }, u.role),
          ),
          h(IconButton, { icon: "logout", label: "Sair" }),
        )
      : null,
  );
}

function PageHeader(props) {
  var bc = props.breadcrumb || [];
  return h(
    "header",
    { className: "lm-page" },
    h(
      "div",
      { className: "lm-row lm-between", style: { gap: 16 } },
      bc.length
        ? h(
            "nav",
            {
              className: "lm-row body-sm",
              "aria-label": "Trilha",
              style: { gap: 6 },
            },
            bc.map(function (b, i) {
              return h(
                React.Fragment,
                { key: i },
                i ? h("span", { className: "lm-faint" }, "/") : null,
                h(
                  "span",
                  { className: i < bc.length - 1 ? "lm-accent" : "lm-soft" },
                  b,
                ),
              );
            }),
          )
        : h("span"),
      props.date
        ? h(
            "span",
            { className: "lm-row caption lm-muted", style: { gap: 6 } },
            h(Icon, { name: "calendar", size: 15 }),
            props.date,
          )
        : null,
    ),
    props.title
      ? h(
          "div",
          {
            className: "lm-row lm-between lm-wrap",
            style: { gap: 16, alignItems: "flex-end" },
          },
          h(
            "div",
            { className: "lm-col", style: { gap: 4 } },
            h("h1", { className: "title-lg" }, props.title),
            props.subtitle
              ? h("p", { className: "body-sm lm-muted" }, props.subtitle)
              : null,
          ),
          props.actions
            ? h(
                "div",
                { className: "lm-row", style: { gap: 8 } },
                props.actions,
              )
            : null,
        )
      : null,
  );
}

function KpiCard(props) {
  return h(
    "article",
    { className: "lm-kpi" },
    h(
      "div",
      { className: "lm-row lm-between lm-top" },
      h("span", { className: "body-sm lm-muted" }, props.label),
      props.icon ? h(IconTile, { icon: props.icon, size: "sm" }) : null,
    ),
    h("span", { className: "number" }, props.value),
    props.sub ? h("span", { className: "caption lm-muted" }, props.sub) : null,
  );
}

function ActivityFeed(props) {
  return h(
    "section",
    { className: "lm-panel" },
    h(
      "header",
      { className: "lm-col", style: { gap: 2 } },
      h("h3", { className: "title-sm" }, props.title),
      props.subtitle
        ? h("p", { className: "caption lm-muted" }, props.subtitle)
        : null,
    ),
    h(
      "ul",
      { className: "lm-feed" },
      (props.items || []).map(function (it, i) {
        return h(
          "li",
          { key: i, className: "lm-feed-r" },
          h(Avatar, { name: it.name, initials: it.initials, size: 32 }),
          h(
            "span",
            { className: "lm-col", style: { gap: 2, minWidth: 0 } },
            h(
              "span",
              { className: "body-sm" },
              h("span", { className: "lm-strong" }, it.name),
              it.change ? " — " + it.change : null,
            ),
            it.meta
              ? h("span", { className: "caption lm-muted" }, it.meta)
              : null,
          ),
        );
      }),
    ),
  );
}

function StatusPanel(props) {
  var items = props.items || [];
  return h(
    "section",
    { className: cx("lm-spanel", props.tone === "neutral" && "lm-spanel-n") },
    h(
      "header",
      { className: "lm-row lm-between lm-spanel-h" },
      h("h3", { className: "body-sm lm-strong" }, props.title),
      h(
        "span",
        { className: "caption lm-muted" },
        props.count != null ? props.count : items.length,
      ),
    ),
    h(
      "ul",
      null,
      items.map(function (it, i) {
        return h(
          "li",
          { key: i, className: "lm-spanel-r" },
          h("span", { className: "lm-dot", "aria-hidden": true }),
          h(
            "span",
            { className: "lm-col", style: { gap: 1, flex: 1, minWidth: 0 } },
            h("span", { className: "body-sm" }, it.title),
            it.sub
              ? h("span", { className: "caption lm-muted" }, it.sub)
              : null,
          ),
          it.meta
            ? h("span", { className: "caption lm-accent" }, it.meta)
            : null,
        );
      }),
    ),
  );
}

function Select(props) {
  return h(
    "button",
    {
      type: "button",
      className: "lm-select body-sm",
      "aria-haspopup": "listbox",
    },
    h("span", null, props.children),
    h(Icon, { name: "chevronDown", size: 15 }),
  );
}

function FilterBar(props) {
  return h(
    "div",
    { className: "lm-filters", role: "search" },
    h(
      "label",
      { className: "lm-search" },
      h(Icon, { name: "search", size: 16 }),
      h("input", {
        className: "body-sm",
        placeholder: props.placeholder || "Buscar",
        "aria-label": props.placeholder || "Buscar",
      }),
    ),
    (props.filters || []).map(function (f) {
      return h(Select, { key: f }, f);
    }),
  );
}

function DataTable(props) {
  var cols = props.columns || [];
  var pg = props.pagination;
  return h(
    "div",
    { className: "lm-table-w" },
    h(
      "table",
      { className: "lm-table" },
      h(
        "thead",
        null,
        h(
          "tr",
          null,
          cols.map(function (c) {
            return h(
              "th",
              {
                key: c.key,
                className: "label",
                style: { textAlign: c.align || "left", width: c.width },
              },
              c.label,
            );
          }),
        ),
      ),
      h(
        "tbody",
        null,
        (props.rows || []).map(function (r, i) {
          return h(
            "tr",
            { key: i, className: r._highlight ? "lm-table-on" : null },
            cols.map(function (c) {
              return h(
                "td",
                {
                  key: c.key,
                  className: "body-sm",
                  style: { textAlign: c.align || "left" },
                },
                r[c.key],
              );
            }),
          );
        }),
      ),
    ),
    pg
      ? h(
          "div",
          {
            className: "lm-row lm-end caption lm-muted",
            style: { gap: 10, padding: "12px 4px 0" },
          },
          h("span", null, pg.page + " de " + pg.total),
          h(Select, null, String(pg.perPage || 25)),
        )
      : null,
  );
}

function Cell(props) {
  // célula de duas linhas da tabela: nome e sublinha, com avatar opcional
  return h(
    "span",
    { className: "lm-row", style: { gap: 10 } },
    props.avatar ? h(Avatar, { name: props.title, size: 30 }) : null,
    h(
      "span",
      { className: "lm-col", style: { gap: 1 } },
      h("span", { className: "body-sm lm-strong" }, props.title),
      props.sub
        ? h("span", { className: "caption lm-muted" }, props.sub)
        : null,
    ),
  );
}

function StepTabs(props) {
  var cur = props.current || 0;
  return h(
    "div",
    { className: "lm-stabs", role: "tablist" },
    (props.steps || []).map(function (s, i) {
      return h(
        "button",
        {
          key: i,
          type: "button",
          role: "tab",
          "aria-selected": i === cur,
          className: cx("lm-stab body-sm", i === cur && "lm-stab-on"),
        },
        h("span", { className: "lm-stab-n" }, i + 1),
        s,
      );
    }),
  );
}

function Field(props) {
  var id =
    props.id || "f-" + String(props.label).replace(/\W+/g, "-").toLowerCase();
  return h(
    "div",
    { className: "lm-col", style: { gap: 6 } },
    h(
      "label",
      { htmlFor: id, className: "caption lm-muted" },
      props.label,
      props.required
        ? h("span", { className: "lm-accent", "aria-hidden": true }, " *")
        : null,
    ),
    props.select
      ? h(
          "button",
          {
            id: id,
            type: "button",
            className: cx(
              "lm-field lm-field-sel body-sm",
              props.highlight && "lm-field-hl",
            ),
            "aria-haspopup": "listbox",
          },
          h(
            "span",
            { className: props.value ? "" : "lm-faint" },
            props.value || props.placeholder,
          ),
          h(Icon, { name: "chevronDown", size: 15 }),
        )
      : h("input", {
          id: id,
          className: cx("lm-field body-sm", props.highlight && "lm-field-hl"),
          defaultValue: props.value,
          placeholder: props.placeholder,
          required: props.required,
        }),
    props.hint
      ? h("span", { className: "caption lm-muted" }, props.hint)
      : null,
  );
}

function Toggle(props) {
  var st = React.useState(!!props.checked);
  return h(
    "label",
    { className: "lm-row lm-top", style: { gap: 12, cursor: "pointer" } },
    h(
      "button",
      {
        type: "button",
        role: "switch",
        "aria-checked": st[0],
        className: cx("lm-switch", st[0] && "lm-switch-on"),
        onClick: function () {
          st[1](!st[0]);
        },
      },
      h("span", { className: "lm-switch-k" }),
    ),
    h(
      "span",
      { className: "lm-col", style: { gap: 2 } },
      h(
        "span",
        { className: cx("body-sm", st[0] ? "lm-accent" : "lm-strong") },
        props.label,
      ),
      props.description
        ? h("span", { className: "caption lm-muted" }, props.description)
        : null,
    ),
  );
}

function Notice(props) {
  return h(
    "div",
    { className: "lm-notice", role: "note" },
    h(Icon, { name: props.icon || "ring", size: 18, className: "lm-accent" }),
    h(
      "p",
      { className: "body-sm lm-soft" },
      props.title
        ? h("strong", { className: "lm-strong" }, props.title + ": ")
        : null,
      props.children,
    ),
  );
}

// O aviso de erro: o único lugar com o vermelho cheio. Sempre com a frase do erro.
function Alert(props) {
  return h(
    "div",
    { className: "lm-alert", role: "alert" },
    h(Icon, { name: props.icon || "alert", size: 18, className: "lm-alert-icon" }),
    h(
      "div",
      { style: { minWidth: 0 } },
      props.title ? h("strong", { className: "lm-alert-title" }, props.title) : null,
      h("p", { className: "body-sm lm-soft" }, props.children),
    ),
    props.action ? h("div", { className: "lm-alert-action" }, props.action) : null,
  );
}

function EntityHeader(props) {
  return h(
    "header",
    { className: "lm-entity" },
    h(Avatar, {
      name: props.title,
      initials: props.initials,
      size: 56,
      shape: "square",
    }),
    h(
      "div",
      { className: "lm-col", style: { gap: 4, flex: 1, minWidth: 0 } },
      h("h2", { className: "title" }, props.title),
      props.subtitle
        ? h("p", { className: "body-sm lm-muted" }, props.subtitle)
        : null,
      h(
        "div",
        { className: "lm-row", style: { gap: 6, marginTop: 4 } },
        props.code ? h(StatusChip, { tone: "neutral" }, props.code) : null,
        props.status ? h(StatusChip, null, props.status) : null,
        props.since
          ? h("span", { className: "caption lm-muted" }, props.since)
          : null,
      ),
    ),
    props.actions
      ? h("div", { className: "lm-row", style: { gap: 8 } }, props.actions)
      : null,
  );
}

function InfoList(props) {
  return h(
    "section",
    { className: "lm-panel" },
    props.title ? h("h3", { className: "title-sm" }, props.title) : null,
    h(
      "dl",
      {
        className: "lm-info",
        style: props.columns
          ? {
              gridTemplateColumns:
                "repeat(" + props.columns + ", minmax(0, 1fr))",
            }
          : null,
      },
      (props.items || []).map(function (it, i) {
        return h(
          "div",
          { key: i, className: "lm-col", style: { gap: 3 } },
          h("dt", { className: "caption lm-muted" }, it.label),
          h("dd", { className: "body" }, it.value),
        );
      }),
    ),
  );
}

function HistoryList(props) {
  return h(
    "section",
    { className: "lm-panel" },
    props.title ? h("h3", { className: "title-sm" }, props.title) : null,
    h(
      "ul",
      { className: "lm-hist" },
      (props.items || []).map(function (it, i) {
        return h(
          "li",
          { key: i, className: "lm-row lm-between lm-top", style: { gap: 12 } },
          h(
            "span",
            { className: "lm-col", style: { gap: 2 } },
            h(
              "span",
              { className: "body-sm lm-accent", style: { fontWeight: 600 } },
              it.event,
            ),
            it.by ? h("span", { className: "caption lm-muted" }, it.by) : null,
          ),
          h("span", { className: "caption lm-faint" }, it.date),
        );
      }),
    ),
  );
}

function MiniStat(props) {
  return h(
    "div",
    { className: "lm-mini" },
    h(IconTile, { icon: props.icon || "home", size: "md" }),
    h(
      "span",
      { className: "lm-col", style: { gap: 0 } },
      h(
        "span",
        { className: "title-lg", style: { fontWeight: 600 } },
        props.value,
      ),
      h("span", { className: "caption lm-muted" }, props.label),
    ),
  );
}

// ----- Futebol (sabor ssh) -----

function TeamBadge(props) {
  var size = props.size || 40;
  var code = props.code || initialsOf(props.name);
  var shape = props.shape || "tile";
  var mark =
    shape === "shield"
      ? h(
          "svg",
          {
            width: size,
            height: size * 1.14,
            viewBox: "0 0 40 46",
            className: "lm-badge-sh",
            role: "img",
            "aria-label": props.name || code,
          },
          h("path", {
            d: "M20 1.5 37.5 7v14c0 11.2-7.6 19.4-17.5 23.5C10.1 40.4 2.5 32.2 2.5 21V7L20 1.5Z",
            fill: props.color || "var(--surface-raised)",
          }),
          h("path", {
            d: "M20 1.5 37.5 7v14c0 11.2-7.6 19.4-17.5 23.5C10.1 40.4 2.5 32.2 2.5 21V7L20 1.5Z",
            fill: "none",
            className: "lm-badge-edge",
            strokeWidth: 1.5,
          }),
          h(
            "text",
            {
              x: 20,
              y: 26.5,
              textAnchor: "middle",
              className: "lm-badge-tx",
              style: { fontSize: code.length > 3 ? 9 : 11 },
            },
            code,
          ),
        )
      : h(
          "span",
          {
            className: "lm-badge",
            style: {
              width: size,
              height: size,
              background: props.color,
              fontSize: Math.round(size * (code.length > 3 ? 0.26 : 0.32)),
            },
            role: "img",
            "aria-label": props.name || code,
          },
          code,
        );
  if (!props.showName) return mark;
  return h(
    "span",
    { className: "lm-row", style: { gap: 10 } },
    mark,
    h("span", { className: "title-sm" }, props.name),
  );
}

var FORM_LABEL = { V: "vitória", E: "empate", D: "derrota" };

function FormGuide(props) {
  var res = props.results || [];
  return h(
    "span",
    {
      className: cx("lm-form", props.size === "sm" && "lm-form-sm"),
      role: "img",
      "aria-label":
        (props.label || "Últimos jogos") +
        ": " +
        res
          .map(function (r) {
            return FORM_LABEL[r] || r;
          })
          .join(", "),
    },
    res.map(function (r, i) {
      return h(
        "span",
        { key: i, className: "lm-form-i lm-form-" + r, "aria-hidden": true },
        r,
      );
    }),
  );
}

function PredictionBar(props) {
  var parts = [
    {
      k: "home",
      label: props.homeLabel || "Mandante",
      v: props.home,
      tone: "accent",
    },
    { k: "draw", label: "Empate", v: props.draw, tone: "draw" },
    {
      k: "away",
      label: props.awayLabel || "Visitante",
      v: props.away,
      tone: "accent-700",
    },
  ];
  if (props.variant === "compact") {
    return h(
      "div",
      {
        className: "lm-pred lm-pred-c",
        role: "img",
        "aria-label": parts
          .map(function (p) {
            return p.label + " " + pct(p.v);
          })
          .join(", "),
      },
      h(
        "div",
        { className: "lm-pred-strip", "aria-hidden": true },
        parts.map(function (p) {
          return h("span", {
            key: p.k,
            className: "lm-fill-" + p.tone,
            style: { flexGrow: p.v },
          });
        }),
      ),
      h(
        "div",
        { className: "lm-pred-legend", "aria-hidden": true },
        parts.map(function (p) {
          return h(
            "span",
            { key: p.k, className: "lm-row", style: { gap: 6 } },
            h("span", { className: "lm-swatch lm-fill-" + p.tone }),
            h("span", { className: "caption lm-muted" }, p.label),
            h("span", { className: "body-sm lm-strong" }, pct(p.v)),
          );
        }),
      ),
    );
  }
  return h(
    "figure",
    { className: "lm-ibars" },
    props.title !== false
      ? h(
          "figcaption",
          { className: "lm-ibars-t body-lg" },
          props.title || "Predição do modelo",
        )
      : null,
    h(
      "div",
      { className: "lm-col", style: { gap: 6 } },
      parts.map(function (p) {
        return h(
          "div",
          { key: p.k, className: "lm-pred-r" },
          h("span", { className: "body-sm lm-soft lm-pred-l" }, p.label),
          h(
            "span",
            { className: "lm-ibars-r", style: { flex: 1 } },
            h("span", {
              className: "lm-ibars-b lm-fill-" + p.tone,
              style: { width: "calc((100% - 72px) * " + p.v + ")" },
            }),
            h("span", { className: "title-sm lm-ibars-v" }, pct(p.v)),
          ),
        );
      }),
    ),
  );
}

function ExpectedGoals(props) {
  return h(
    "div",
    { className: "lm-band lm-band-3" },
    h(
      "div",
      { className: "lm-band-c" },
      h(
        "span",
        { className: "label lm-faint" },
        "λ " + (props.homeLabel || "Mandante"),
      ),
      h("span", { className: "number-lg lm-accent" }, dec(props.home, 2)),
      h("span", { className: "body-sm lm-muted" }, "gols esperados"),
    ),
    h(
      "div",
      { className: "lm-band-c" },
      h(
        "span",
        { className: "label lm-faint" },
        "λ " + (props.awayLabel || "Visitante"),
      ),
      h("span", { className: "number-lg lm-accent" }, dec(props.away, 2)),
      h("span", { className: "body-sm lm-muted" }, "gols esperados"),
    ),
    h(
      "div",
      { className: "lm-band-c lm-band-hl" },
      h("span", { className: "label" }, "Placar mais provável"),
      h("span", { className: "number-lg" }, props.likely),
      props.likelyP != null
        ? h("span", { className: "body-sm" }, pct(props.likelyP) + " de chance")
        : null,
    ),
  );
}

function ScoreMatrix(props) {
  var m = props.matrix || [];
  var max = 0,
    best = [0, 0];
  m.forEach(function (row, i) {
    row.forEach(function (v, j) {
      if (v > max) {
        max = v;
        best = [i, j];
      }
    });
  });
  return h(
    "figure",
    {
      className: "lm-matrix",
      role: "table",
      "aria-label": props.title || "Probabilidade de cada placar",
    },
    h(
      "div",
      {
        className: "lm-matrix-g",
        style: {
          gridTemplateColumns:
            "28px repeat(" + (m[0] || []).length + ", minmax(0, 1fr))",
        },
      },
      h(
        "span",
        { className: "caption lm-faint lm-matrix-corner" },
        (props.homeCode || "M") + "↓ " + (props.awayCode || "V") + "→",
      ),
      (m[0] || []).map(function (_, j) {
        return h(
          "span",
          { key: "c" + j, className: "lm-matrix-ax caption lm-muted" },
          j,
        );
      }),
      m.map(function (row, i) {
        return [
          h(
            "span",
            { key: "r" + i, className: "lm-matrix-ax caption lm-muted" },
            i,
          ),
        ].concat(
          row.map(function (v, j) {
            var top = i === best[0] && j === best[1];
            return h(
              "span",
              {
                key: i + "-" + j,
                className: cx("lm-matrix-c", top && "lm-matrix-top"),
                role: "cell",
                "aria-label": i + " a " + j + ": " + dec(v * 100, 1) + "%",
              },
              h("span", { className: "caption" }, dec(v * 100, 1) + "%"),
              top
                ? null
                : h("span", {
                    className: "lm-matrix-bar",
                    style: { height: Math.max(3, (v / max) * 60) + "%" },
                  }),
            );
          }),
        );
      }),
    ),
    h(
      "figcaption",
      { className: "caption lm-muted" },
      "Linhas: gols do " +
        (props.homeLabel || "mandante") +
        ". Colunas: gols do " +
        (props.awayLabel || "visitante") +
        ". Em destaque, o placar mais provável.",
    ),
  );
}

function StandingsTable(props) {
  var cols = ["J", "V", "E", "D", "SG", "Pts"];
  return h(
    "div",
    { className: "lm-table-w" },
    h(
      "table",
      { className: "lm-table lm-standings" },
      h(
        "thead",
        null,
        h(
          "tr",
          null,
          h("th", { className: "label", style: { width: 36 } }, "#"),
          h("th", { className: "label" }, "Clube"),
          cols.map(function (c) {
            return h(
              "th",
              { key: c, className: "label", style: { textAlign: "right" } },
              c,
            );
          }),
          h(
            "th",
            { className: "label", style: { textAlign: "right" } },
            "Forma",
          ),
        ),
      ),
      h(
        "tbody",
        null,
        (props.rows || []).map(function (r) {
          var sg = r.gd > 0 ? "+" + r.gd : String(r.gd);
          return h(
            "tr",
            { key: r.pos, className: r.highlight ? "lm-table-on" : null },
            h(
              "td",
              { className: "body-sm" },
              h(
                "span",
                { className: cx("lm-pos", r.zone && "lm-pos-z") },
                r.pos,
              ),
            ),
            h(
              "td",
              { className: "body-sm" },
              h(TeamBadge, {
                code: r.code,
                color: r.color,
                name: r.team,
                size: 26,
                showName: true,
              }),
            ),
            [r.p, r.w, r.d, r.l, sg].map(function (v, k) {
              return h(
                "td",
                {
                  key: k,
                  className: "body-sm lm-num",
                  style: { textAlign: "right" },
                },
                v,
              );
            }),
            h(
              "td",
              {
                className: "body-sm lm-num lm-strong",
                style: { textAlign: "right", fontWeight: 700 },
              },
              r.pts,
            ),
            h(
              "td",
              { style: { textAlign: "right" } },
              h(FormGuide, { results: r.form, size: "sm" }),
            ),
          );
        }),
      ),
    ),
  );
}

function FactorList(props) {
  return h(
    "section",
    { className: "lm-col", style: { gap: 10 } },
    h(
      "header",
      { className: "lm-row lm-between" },
      h("span", { className: "label lm-faint" }, props.homeLabel || "Mandante"),
      h(
        "span",
        { className: "body-sm lm-soft" },
        props.title || "Por que o modelo acha isso",
      ),
      h(
        "span",
        { className: "label lm-faint" },
        props.awayLabel || "Visitante",
      ),
    ),
    h(
      "ul",
      { className: "lm-factors" },
      (props.factors || []).map(function (f, i) {
        var tot = Math.abs(f.home) + Math.abs(f.away) || 1;
        var hb = f.lowerIsBetter ? f.home < f.away : f.home > f.away;
        var ab = f.lowerIsBetter ? f.away < f.home : f.away > f.home;
        return h(
          "li",
          { key: i, className: "lm-factor" },
          h(
            "div",
            { className: "lm-row lm-between" },
            h(
              "span",
              { className: cx("title-sm lm-num", hb && "lm-accent") },
              f.homeText || f.home,
            ),
            h(
              "span",
              { className: "body-sm lm-muted", style: { textAlign: "center" } },
              f.label,
            ),
            h(
              "span",
              { className: cx("title-sm lm-num", ab && "lm-accent") },
              f.awayText || f.away,
            ),
          ),
          h(
            "div",
            { className: "lm-factor-bar", "aria-hidden": true },
            h(
              "span",
              { className: "lm-factor-side lm-factor-l" },
              h("span", {
                className: hb ? "lm-fill-accent" : "lm-fill-draw",
                style: { width: (Math.abs(f.home) / tot) * 100 + "%" },
              }),
            ),
            h(
              "span",
              { className: "lm-factor-side" },
              h("span", {
                className: ab ? "lm-fill-accent" : "lm-fill-draw",
                style: { width: (Math.abs(f.away) / tot) * 100 + "%" },
              }),
            ),
          ),
        );
      }),
    ),
  );
}

function GoalTimeline(props) {
  var dur = props.duration || 90;
  var goals = props.goals || [];
  var marks = [0, 15, 30, 45, 60, 75, 90];
  function x(min) {
    return (Math.min(min, dur) / dur) * 100 + "%";
  }
  function track(side, label) {
    return h(
      "div",
      { className: "lm-gt-row" },
      h("span", { className: "label lm-faint lm-gt-team" }, label),
      h(
        "div",
        { className: "lm-gt-track" },
        h(
          "div",
          { className: "lm-gt-lane" },
          h("span", {
            className: "lm-gt-half",
            style: { left: x(45) },
            "aria-hidden": true,
          }),
          goals
            .filter(function (g) {
              return g.side === side;
            })
            .map(function (g, i) {
              return h(
                "span",
                {
                  key: i,
                  className: "lm-gt-goal",
                  style: { left: x(g.minute) },
                },
                h("span", { className: "lm-gt-chip caption" }, g.minute + "'"),
                g.player
                  ? h(
                      "span",
                      { className: "caption lm-soft lm-gt-name" },
                      g.player,
                    )
                  : null,
              );
            }),
        ),
      ),
    );
  }
  return h(
    "figure",
    {
      className: "lm-gt",
      role: "img",
      "aria-label":
        (props.title || "Gols da partida") +
        ": " +
        goals
          .map(function (g) {
            return g.minute + "' " + (g.player || g.side);
          })
          .join(", "),
    },
    h(
      "div",
      { className: "lm-gt-row lm-gt-axis", "aria-hidden": true },
      h("span", { className: "lm-gt-team" }),
      h(
        "div",
        { className: "lm-gt-scale" },
        marks.map(function (m) {
          return h(
            "span",
            { key: m, className: "caption lm-muted", style: { left: x(m) } },
            m + "'",
          );
        }),
      ),
    ),
    track("home", props.homeLabel || "MAN"),
    track("away", props.awayLabel || "VIS"),
  );
}

function HeadToHead(props) {
  return h(
    "section",
    { className: "lm-col", style: { gap: 20 } },
    h(StatBand, {
      items: [
        {
          value: props.homeWins,
          title: "Vitórias " + (props.homeLabel || "mandante"),
        },
        { value: props.draws, title: "Empates", tone: "ink" },
        {
          value: props.awayWins,
          title: "Vitórias " + (props.awayLabel || "visitante"),
        },
      ],
    }),
    props.last && props.last.length
      ? h(
          "ol",
          { className: "lm-plist" },
          props.last.map(function (g, i) {
            return h(
              "li",
              { key: i, className: "lm-plist-r", style: { padding: "16px 0" } },
              h(
                "span",
                { className: "caption lm-faint", style: { width: 84 } },
                g.date,
              ),
              h("span", { className: "body-lg", style: { flex: 1 } }, g.score),
              g.competition
                ? h("span", { className: "caption lm-muted" }, g.competition)
                : null,
            );
          }),
        )
      : null,
  );
}

var STATUS_TXT = {
  scheduled: "Agendado",
  live: "Ao vivo",
  finished: "Encerrado",
};

function MatchCard(props) {
  var st = props.status || "scheduled";
  var hm = props.home || {},
    aw = props.away || {};
  function side(t, right) {
    return h(
      "div",
      { className: cx("lm-col lm-mc-side", right && "lm-mc-right") },
      h(TeamBadge, { code: t.code, color: t.color, name: t.name, size: 48 }),
      h("span", { className: "title-sm" }, t.name),
      t.form
        ? h(FormGuide, {
            results: t.form,
            size: "sm",
            label: "Últimos jogos de " + t.name,
          })
        : null,
    );
  }
  var center =
    st === "scheduled"
      ? h(
          "div",
          { className: "lm-col lm-mc-mid" },
          h("span", { className: "number" }, props.time),
          props.date
            ? h("span", { className: "caption lm-muted" }, props.date)
            : null,
        )
      : h(
          "div",
          { className: "lm-col lm-mc-mid" },
          h(
            "span",
            { className: cx("lm-mc-score", st === "live" && "lm-accent") },
            hm.score + " – " + aw.score,
          ),
          st === "live" && props.minute != null
            ? h("span", { className: "caption lm-accent" }, props.minute + "'")
            : h("span", { className: "caption lm-muted" }, props.date || ""),
        );
  return h(
    "article",
    { className: "lm-mc" },
    h(
      "header",
      { className: "lm-row lm-between" },
      h(
        "span",
        { className: "label lm-faint" },
        [props.competition, props.round].filter(Boolean).join(" · "),
      ),
      h(
        StatusChip,
        {
          tone:
            st === "live" ? "solid" : st === "finished" ? "neutral" : "outline",
          dot: st === "live",
        },
        STATUS_TXT[st],
      ),
    ),
    h("div", { className: "lm-mc-teams" }, side(hm), center, side(aw, true)),
    props.prediction
      ? h(
          "div",
          { className: "lm-mc-pred" },
          h(
            PredictionBar,
            Object.assign(
              { variant: "compact", homeLabel: hm.name, awayLabel: aw.name },
              props.prediction,
            ),
          ),
        )
      : null,
  );
}

var C = window;
C.BaseLima = Object.assign(C.BaseLima || {}, { Icon: Icon, IconStrip: IconStrip, ColorRing: ColorRing, TypeSpecimen: TypeSpecimen, Button: Button, IconButton: IconButton, Tag: Tag, StatusChip: StatusChip, Callout: Callout, Avatar: Avatar, IconTile: IconTile, HeroTitle: HeroTitle, SectionHeader: SectionHeader, MetaStrip: MetaStrip, StatBand: StatBand, PullQuote: PullQuote, Statement: Statement, GanttTimeline: GanttTimeline, PhaseList: PhaseList, PrincipleList: PrincipleList, ProblemGrid: ProblemGrid, InsightBars: InsightBars, MediaStatement: MediaStatement, ProcessSteps: ProcessSteps, PersonaCard: PersonaCard, ListCard: ListCard, InsightCard: InsightCard, HierarchyTree: HierarchyTree, FeatureCard: FeatureCard, ResultList: ResultList, ReflectionCard: ReflectionCard, ClosingHero: ClosingHero, Sidebar: Sidebar, PageHeader: PageHeader, KpiCard: KpiCard, ActivityFeed: ActivityFeed, StatusPanel: StatusPanel, Select: Select, FilterBar: FilterBar, DataTable: DataTable, Cell: Cell, StepTabs: StepTabs, Field: Field, Toggle: Toggle, Notice: Notice, Alert: Alert, EntityHeader: EntityHeader, InfoList: InfoList, HistoryList: HistoryList, MiniStat: MiniStat, TeamBadge: TeamBadge, MatchCard: MatchCard, FormGuide: FormGuide, PredictionBar: PredictionBar, ExpectedGoals: ExpectedGoals, ScoreMatrix: ScoreMatrix, StandingsTable: StandingsTable, FactorList: FactorList, GoalTimeline: GoalTimeline, HeadToHead: HeadToHead, iconNames: Object.keys(P), iconPaths: P });

})();
