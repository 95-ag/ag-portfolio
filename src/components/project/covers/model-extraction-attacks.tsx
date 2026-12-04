// Cover — "queries → black box → pseudo labels → surrogate" (the extraction pipeline).
// Entropy ranking picks the queries out of a candidate pool; they go into an opaque victim API, a large network the
// attacker cannot see into; its answers come back as label distributions; a small surrogate network trained on them
// matches eight of the victim's ten answers — the page's extraction accuracy is agreement with the victim on held-out
// inputs (~80%). The single focal subject is the surrogate — its network and its matches take the focal colour.
// Motion (model-extraction-attacks.css): busy and machine-like, one beat at a time — the ranking picks its queries,
// the queries leave the picked dots for the victim at an irregular rate, a signal passes through the victim layer by
// layer while its ten answers draw under it, the answers come back and the label bars fill, the labels are carried
// into the surrogate with the answer track gliding under it, and the surrogate trains in three passes, its links
// strengthening and more of the answers matching after each; each note writes after its beat. Both networks stay
// drawn; the finished frame holds, then everything else built erases.

import type { CSSProperties } from "react";
import { COVER_ANNOTATION, COVER_LABEL } from "./cover-styles";
import "./model-extraction-attacks.css";

const AXIS_Y = 337;

// The candidate pool: a 4×4 grid, of which entropy ranking picks six, in rank order.
const POOL_X = 94;
const POOL_Y = 295;
const POOL_GAP = 28;
const PICKS: [number, number][] = [
  [1, 2],
  [2, 0],
  [0, 3],
  [3, 1],
  [2, 2],
  [0, 1],
];
const QUERIES = 12;
const ANSWERS = 6;
const FEEDS = 3;
// Where a query dot vanishes: just inside the victim box's left edge, on the axis.
const VICTIM_ENTRY = 342;

const VICTIM = { x: 336, y: 262, w: 260, h: 150 };
const SURROGATE = { x: 946, y: 247, w: 160, h: 180 };

// Extraction accuracy is agreement with the victim on held-out inputs (the page's own definition): the track is ten of
// the victim's answers, and the surrogate matches eight (79.8%, CIFAR-10, labels only, 25k queries). It is drawn where
// it ends, under the surrogate; the motion starts it under the victim.
const CELLS = 10;
const MATCHES = 8;
const CELL = { w: 11, h: 22, step: 14 };
const TRACK_Y = 486;
const TRACK_CENTRE = 1026;
const TRACK_X = TRACK_CENTRE - ((CELLS - 1) * CELL.step + CELL.w) / 2;

// 0 … n−1, for the fixed, ordered sets below.
const range = (n: number) => Array.from({ length: n }, (_, i) => i);
// A motion-only dot's travel from where it is drawn.
const move = (dx: number, dy = 0) =>
  ({ "--dx": `${dx}px`, "--dy": `${dy}px` }) as CSSProperties;

interface NetworkProps {
  // Class prefix: `mea-<name>-n<layer>` on each neuron, `mea-<name>-e<layer>` on the links leaving a layer.
  name: "v" | "s";
  layers: number[];
  x: number;
  w: number;
  h: number;
  r: number;
  colour: string;
  edgeOpacity: number;
  focal?: boolean;
}

// A fully connected network, left to right, centred on the axis. Always drawn; the motion only pulses a signal
// through it, layer by layer.
function Network({
  name,
  layers,
  x,
  w,
  h,
  r,
  colour,
  edgeOpacity,
  focal = false,
}: NetworkProps) {
  const xs = layers.map(
    (_, layer) => x + r + (layer * (w - 2 * r)) / (layers.length - 1),
  );
  const ys = layers.map((count) =>
    range(count).map(
      (i) => AXIS_Y - h / 2 + r + (i * (h - 2 * r)) / (count - 1),
    ),
  );
  return (
    <>
      {range(layers.length - 1).map((layer) => (
        <g
          key={`e-${layer}`}
          className={`mea-${name}-e${layer}`}
          opacity={edgeOpacity}
        >
          {ys[layer].flatMap((y1) =>
            ys[layer + 1].map((y2) => (
              <line
                key={`${y1}-${y2}`}
                x1={xs[layer]}
                y1={y1}
                x2={xs[layer + 1]}
                y2={y2}
                stroke={colour}
                strokeWidth="1.5"
              />
            )),
          )}
        </g>
      ))}
      {layers.map((_, layer) =>
        ys[layer].map((y, i) => (
          <circle
            key={`n-${xs[layer]}-${y}`}
            className={`mea-${name}-n${layer}`}
            data-focal={focal && layer === 0 && i === 0 ? "" : undefined}
            cx={xs[layer]}
            cy={y}
            r={r}
            fill={colour}
          />
        )),
      )}
    </>
  );
}

export function ModelExtractionAttacksCover() {
  const labelStyle: CSSProperties = { ...COVER_LABEL, fill: "var(--ink)" };
  const noteStyle: CSSProperties = { ...COVER_ANNOTATION };
  const lead = {
    fill: "none",
    stroke: "var(--cover-focal)",
    strokeWidth: 1.5,
    strokeLinecap: "round",
  } as const;

  return (
    <div
      className="relative w-full h-full"
      aria-hidden="true"
      data-cover-seamless
    >
      <svg
        className="mea w-full h-full"
        viewBox="0 -37.5 1200 750"
        preserveAspectRatio="xMidYMid meet"
        aria-hidden="true"
      >
        {/* ── QUERIES ── the candidate pool, faint; the ranked picks solid on top of it. */}
        <text x="136" y="230" textAnchor="middle" style={labelStyle}>
          QUERIES
        </text>
        {range(16).map((i) => (
          <circle
            key={`pool-${i}`}
            cx={POOL_X + (i % 4) * POOL_GAP}
            cy={POOL_Y + Math.floor(i / 4) * POOL_GAP}
            r={5}
            fill="var(--ink)"
            opacity={0.28}
          />
        ))}
        {PICKS.map(([row, col], i) => (
          <circle
            key={`pick-${row}-${col}`}
            className={`mea-pick-${i}`}
            cx={POOL_X + col * POOL_GAP}
            cy={POOL_Y + row * POOL_GAP}
            r={5}
            fill="var(--ink)"
          />
        ))}

        <line
          x1="236"
          y1={AXIS_Y}
          x2="326"
          y2={AXIS_Y}
          stroke="var(--ink)"
          strokeWidth="2"
        />
        <polyline
          points="318,329 326,337 318,345"
          fill="none"
          stroke="var(--ink)"
          strokeWidth="2"
          strokeLinejoin="round"
        />

        {/* Motion only: each query leaves from a picked dot (two per pick, in rank order) and vanishes into the
            victim; the answers leave it from under the box, drawn after them. */}
        {range(QUERIES).map((i) => {
          const [row, col] = PICKS[i % PICKS.length];
          const x = POOL_X + col * POOL_GAP;
          const y = POOL_Y + row * POOL_GAP;
          return (
            <circle
              key={`q-${i}`}
              className={`mea-dot mea-q-${i}`}
              cx={x}
              cy={y}
              r={4.5}
              fill="var(--ink)"
              style={move(VICTIM_ENTRY - x, AXIS_Y - y)}
            />
          );
        })}
        {range(ANSWERS).map((i) => (
          <circle
            key={`a-${i}`}
            className={`mea-dot mea-a-${i}`}
            cx={588}
            cy={AXIS_Y}
            r={4.5}
            fill="var(--ink)"
            style={move(112)}
          />
        ))}

        {/* ── VICTIM ── a black box with a large network just visible inside it. */}
        <text
          x={VICTIM.x + VICTIM.w / 2}
          y="230"
          textAnchor="middle"
          style={labelStyle}
        >
          VICTIM API
        </text>
        <rect
          x={VICTIM.x}
          y={VICTIM.y}
          width={VICTIM.w}
          height={VICTIM.h}
          fill="var(--ink)"
          opacity="0.9"
          rx="2"
        />
        <Network
          name="v"
          layers={[4, 6, 6, 3]}
          x={VICTIM.x + 20}
          w={VICTIM.w - 40}
          h={VICTIM.h - 28}
          r={5.5}
          colour="var(--surface)"
          edgeOpacity={0.35}
        />

        <line
          x1="596"
          y1={AXIS_Y}
          x2="676"
          y2={AXIS_Y}
          stroke="var(--ink)"
          strokeWidth="2"
        />
        <polyline
          points="668,329 676,337 668,345"
          fill="none"
          stroke="var(--ink)"
          strokeWidth="2"
          strokeLinejoin="round"
        />

        {/* ── PSEUDO LABELS ── a label distribution per answer. */}
        <text x="766" y="230" textAnchor="middle" style={labelStyle}>
          PSEUDO LABELS
        </text>
        {[
          { y: 272, w: 120, o: 1 },
          { y: 296, w: 78, o: 0.65 },
          { y: 320, w: 38, o: 0.35 },
        ].map(({ y, w, o }, i) => (
          <rect
            key={y}
            className={`mea-bar-${i}`}
            x="706"
            y={y}
            width={w}
            height="14"
            fill="var(--ink)"
            opacity={o}
            style={{ "--o": o } as CSSProperties}
            rx="2"
          />
        ))}

        <line
          x1="836"
          y1={AXIS_Y}
          x2="926"
          y2={AXIS_Y}
          stroke="var(--ink)"
          strokeWidth="2"
        />
        <polyline
          points="918,329 926,337 918,345"
          fill="none"
          stroke="var(--ink)"
          strokeWidth="2"
          strokeLinejoin="round"
        />

        {/* Motion only: the labels carried into the surrogate to train it. */}
        {range(FEEDS).map((i) => (
          <circle
            key={`f-${i}`}
            className={`mea-dot mea-f-${i}`}
            cx={840}
            cy={AXIS_Y}
            r={4.5}
            fill="var(--ink)"
            style={move(SURROGATE.x - 840)}
          />
        ))}

        {/* ── SURROGATE ── the focal subject: a small network that learns from the labels. */}
        <text
          x={SURROGATE.x + SURROGATE.w / 2}
          y="230"
          textAnchor="middle"
          style={labelStyle}
        >
          SURROGATE
        </text>
        <Network
          name="s"
          layers={[3, 3, 2]}
          x={SURROGATE.x + 10}
          w={SURROGATE.w - 20}
          h={110}
          r={7}
          colour="var(--cover-focal)"
          edgeOpacity={0.6}
          focal
        />

        {/* Its agreement with the victim: ten of the victim's answers, outlined; the surrogate's matches fill them. */}
        <g
          className="mea-track"
          style={move(VICTIM.x + VICTIM.w / 2 - TRACK_CENTRE)}
        >
          <text
            className="mea-tracklabel"
            x={TRACK_CENTRE}
            y={TRACK_Y - 12}
            textAnchor="middle"
            style={labelStyle}
            opacity="0.6"
          >
            VICTIM'S ANSWERS
          </text>
          {range(CELLS).map((i) => (
            <rect
              key={`cell-${i}`}
              className={`mea-cell-${i}`}
              x={TRACK_X + i * CELL.step + 0.75}
              y={TRACK_Y + 0.75}
              width={CELL.w - 1.5}
              height={CELL.h - 1.5}
              rx="1.5"
              fill="none"
              stroke="var(--ink)"
              strokeOpacity="0.6"
              strokeWidth="1.5"
            />
          ))}
          {range(MATCHES).map((i) => (
            <rect
              key={`match-${i}`}
              className={`mea-match-${i}`}
              x={TRACK_X + i * CELL.step}
              y={TRACK_Y}
              width={CELL.w}
              height={CELL.h}
              rx="1.5"
              fill="var(--cover-focal)"
            />
          ))}
        </g>

        {/* ── NOTES (Caveat, focal colour — notebook gesture, head at the note), one after each beat. ── */}
        <g className="mea-note-on-0">
          <text
            className="cover-note mea-n0-l1"
            x="225"
            y="490"
            textAnchor="middle"
            style={noteStyle}
            fill="var(--cover-focal)"
          >
            entropy-ranked
          </text>
          <text
            className="cover-note mea-n0-l2"
            x="225"
            y="522"
            textAnchor="middle"
            style={noteStyle}
            fill="var(--cover-focal)"
          >
            selection
          </text>
          {/* tail at the pool, convex sweep bowing left, head into the note */}
          <path
            className="mea-n0-lead"
            pathLength={1}
            d="M 115,388 C 88,435 97,469 129,476"
            {...lead}
          />
          <path
            className="mea-n0-barb"
            d="M 129,472 L 137,478 L 127,481"
            {...lead}
          />
        </g>
        <g className="mea-note-on-1">
          <text
            className="cover-note mea-n1-l1"
            x="310"
            y="168"
            textAnchor="middle"
            style={noteStyle}
            fill="var(--cover-focal)"
          >
            only 25K queries
          </text>
          {/* tail at the query arrow, tall convex sweep up (bows left), head at the note */}
          <path
            className="mea-n1-lead"
            pathLength={1}
            d="M 305,330 C 289,288 302,225 309,192"
            {...lead}
          />
          <path
            className="mea-n1-barb"
            d="M 305,192 L 311,184 L 314,194"
            {...lead}
          />
        </g>
        <g className="mea-note-on-2">
          <text
            className="cover-note mea-n2-l1"
            x="845"
            y="605"
            textAnchor="middle"
            style={noteStyle}
            fill="var(--cover-focal)"
          >
            surrogate matches ~80%
          </text>
          {/* tail at the track's end, hooks out right and down, head into the note */}
          <path
            className="mea-n2-lead"
            pathLength={1}
            d="M 1104,497 C 1138,533 1118,588 1000,598"
            {...lead}
          />
          <path
            className="mea-n2-barb"
            d="M 1000,593 L 992,598 L 1001,603"
            {...lead}
          />
        </g>
      </svg>
    </div>
  );
}
