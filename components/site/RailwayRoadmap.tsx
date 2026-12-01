"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { prefersReducedMotion } from "./motion";

export type RailItem = { name: string; detail: string };
export type Station = { name: string; lede: string; items: RailItem[]; done: boolean };

/*
 * The roadmap as a railway: stations along a winding track. The train follows the track as the page scrolls,
 * lighting the stations it passes, and stops at the last done station ("You are here"). Beyond it the track is
 * dashed: the stations still ahead. Desktop: an S-curve with cards on the outside of each bend. Phones: a gently
 * winding line on the left with the cards beside it. With reduced motion the train simply waits at "You are here".
 */

const W = 1000;          // viewBox width (desktop)
const SEG = 430;         // vertical distance between stations (desktop units)
const XL = 400, XR = 600; // station x on the left and right bends

function trackPath(points: { x: number; y: number }[]) {
    let d = `M ${points[0].x} ${points[0].y}`;
    for (let i = 1; i < points.length; i++) {
        const a = points[i - 1], b = points[i], h = (b.y - a.y) / 2;
        d += ` C ${a.x} ${a.y + h} ${b.x} ${b.y - h} ${b.x} ${b.y}`;
    }
    return d;
}

/** A side-view train (locomotive + one carriage), facing right, wheels resting on y = 0. */
function TrainArt() {
    return (
        <g>
            {/* smoke */}
            <circle cx={24} cy={-50} r={5} className="fill-ink-3/40" />
            <circle cx={33} cy={-58} r={7} className="fill-ink-3/30" />
            <circle cx={45} cy={-63} r={9} className="fill-ink-3/20" />
            {/* carriage */}
            <rect x={-86} y={-36} width={44} height={26} rx={5} className="fill-[var(--color-cream)] stroke-[var(--color-navy)]" strokeWidth={2.5} />
            <rect x={-80} y={-31} width={11} height={9} rx={2} className="fill-[var(--color-navy)]" />
            <rect x={-64} y={-31} width={11} height={9} rx={2} className="fill-[var(--color-navy)]" />
            <rect x={-88} y={-40} width={48} height={5} rx={2} className="fill-[var(--color-navy)]" />
            <line x1={-42} y1={-14} x2={-34} y2={-14} className="stroke-[var(--color-navy)]" strokeWidth={3} />
            {/* locomotive: cab, roof, boiler, chimney, base, cow-catcher, headlight */}
            <rect x={-34} y={-40} width={24} height={30} rx={3} className="fill-accent" />
            <rect x={-37} y={-45} width={30} height={6} rx={2} className="fill-[var(--color-navy)]" />
            <rect x={-29} y={-35} width={13} height={10} rx={2} className="fill-[var(--color-cream)]" />
            <rect x={-12} y={-30} width={42} height={20} rx={9} className="fill-accent" />
            <rect x={16} y={-42} width={8} height={13} rx={1.5} className="fill-[var(--color-navy)]" />
            <rect x={14} y={-44} width={12} height={4} rx={1.5} className="fill-[var(--color-navy)]" />
            <rect x={-36} y={-12} width={70} height={5} rx={2} className="fill-[var(--color-navy)]" />
            <path d="M 34 -12 L 42 -1 L 34 -1 Z" className="fill-[var(--color-navy)]" />
            <circle cx={31} cy={-22} r={3.5} className="fill-[var(--color-warn)]" />
            {/* wheels */}
            {[-76, -52, -26, -8, 12, 26].map((cx) => (
                <g key={cx}>
                    <circle cx={cx} cy={-4} r={cx > -40 && cx < 0 ? 7 : 5.5} className="fill-[var(--color-navy)]" />
                    <circle cx={cx} cy={-4} r={2} className="fill-[var(--color-cream)]" />
                </g>
            ))}
        </g>
    );
}

/** The train on the track: rotated along the rails, nose first, kept right side up on every bend. */
function Train({ x, y, angle }: { x: number; y: number; angle: number }) {
    const flip = Math.cos((angle * Math.PI) / 180) < 0;   // heading left: mirror so the roof stays on top
    return (
        <g transform={`translate(${x} ${y}) rotate(${angle}) scale(1 ${flip ? -1 : 1}) scale(0.82) translate(0 20)`} aria-hidden="true">
            <TrainArt />
        </g>
    );
}

/** A railway signal at danger: post, head, red lamp lit. Drawn upright with its foot at (0, 0). */
function Signal({ x, y, label }: { x: number; y: number; label: string }) {
    return (
        <g transform={`translate(${x} ${y})`}>
            <title>{label}</title>
            <line x1={0} y1={0} x2={0} y2={-40} className="stroke-[var(--color-navy)]" strokeWidth={3} />
            <line x1={-7} y1={0} x2={7} y2={0} className="stroke-[var(--color-navy)]" strokeWidth={3} strokeLinecap="round" />
            <rect x={-8} y={-66} width={16} height={30} rx={6} className="fill-[var(--color-navy)]" />
            <circle cx={0} cy={-58} r={8} className="fill-[#ff3b30]" opacity={0.25} />
            <circle cx={0} cy={-58} r={4.5} className="fill-[#ff3b30]" />
            <circle cx={0} cy={-44} r={4} className="fill-ink-3/50" />
        </g>
    );
}

function StationCard({ s, lit, current }: { s: Station; lit: boolean; current: boolean }) {
    return (
        <div className={`rounded-[22px] card-edge p-5 md:p-6 transition-opacity duration-500 ${lit || !s.done ? "opacity-100" : "opacity-60"}`}>
            <div className="flex items-center gap-2 flex-wrap">
                <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${s.done ? "bg-good/15 text-good" : "bg-accent/15 text-accent"}`}>
                    {s.done ? "Done" : "Ahead"}
                </span>
                {current && <span className="rounded-full px-2.5 py-0.5 text-[11px] font-semibold bg-accent text-cta-ink">You are here</span>}
            </div>
            <h3 className="mt-3 text-[20px] font-semibold leading-snug text-ink">{s.name}</h3>
            <p className="mt-1 text-[14px] text-ink-2">{s.lede}</p>
            <ul className="mt-3 space-y-1.5">
                {s.items.map((it) => (
                    <li key={it.name}>
                        <details className="group">
                            <summary className="cursor-pointer list-none text-[14px] text-ink flex gap-2 items-start">
                                <span className={`mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full ${s.done ? "bg-good" : "bg-accent"}`} />
                                <span className="group-open:font-semibold">{it.name}</span>
                            </summary>
                            <p className="ml-3.5 mt-1 text-[13px] leading-relaxed text-ink-2">{it.detail}</p>
                        </details>
                    </li>
                ))}
            </ul>
        </div>
    );
}

function useTrainProgress(ref: React.RefObject<HTMLElement | null>, stopAt: number) {
    // 0..stopAt as the track scrolls past the middle of the screen; the train never runs beyond "You are here"
    const [p, setP] = useState(stopAt);
    useEffect(() => {
        const el = ref.current;
        if (!el || prefersReducedMotion()) { setP(stopAt); return; }
        let frame = 0;
        const update = () => {
            frame = 0;
            const r = el.getBoundingClientRect(), mid = window.innerHeight * 0.55;
            const raw = (mid - r.top) / Math.max(1, r.height);
            setP(Math.max(0, Math.min(stopAt, raw)));
        };
        const onScroll = () => { if (!frame) frame = requestAnimationFrame(update); };
        update();
        window.addEventListener("scroll", onScroll, { passive: true });
        window.addEventListener("resize", onScroll);
        return () => { window.removeEventListener("scroll", onScroll); window.removeEventListener("resize", onScroll); if (frame) cancelAnimationFrame(frame); };
    }, [ref, stopAt]);
    return p;
}

export function RailwayRoadmap({ stations }: { stations: Station[] }) {
    const nowIndex = stations.reduce((last, s, i) => (s.done ? i : last), 0);
    const H = SEG * (stations.length - 1) + 160;
    const points = useMemo(() => stations.map((_, i) => ({ x: i % 2 === 0 ? XL : XR, y: 80 + i * SEG })), [stations]);
    const d = useMemo(() => trackPath(points), [points]);

    const pathRef = useRef<SVGPathElement>(null);
    const wrapRef = useRef<HTMLDivElement>(null);
    const STEP = 2;
    // The track sampled once after it is drawn: points every STEP units, its length, and the length at each station.
    const [lens, setLens] = useState<{ total: number; at: number[]; samples: { x: number; y: number }[] } | null>(null);
    useEffect(() => {
        const path = pathRef.current;
        if (!path) return;
        const total = path.getTotalLength();
        const samples: { x: number; y: number }[] = [];
        const at: number[] = [];
        let k = 0;
        for (let L = 0; L <= total; L += STEP) {
            const pt = path.getPointAtLength(L);
            samples.push({ x: pt.x, y: pt.y });
            if (k < points.length && Math.abs(pt.y - points[k].y) < 2) { at.push(L); k++; }
        }
        while (at.length < points.length) at.push(total);
        setLens({ total, at, samples });
    }, [points]);

    const stopFrac = lens ? lens.at[nowIndex] / lens.total : 1;
    const p = useTrainProgress(wrapRef, stopFrac);
    const trainLen = lens ? p * lens.total : 0;
    const doneLen = lens ? lens.at[nowIndex] : 0;
    const pos = (() => {
        if (!lens || lens.samples.length < 2) return { x: points[0].x, y: points[0].y, angle: 90 };
        const i = Math.min(lens.samples.length - 2, Math.max(0, Math.round(trainLen / STEP)));
        const a = lens.samples[i], b = lens.samples[i + 1];
        return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, angle: (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI };
    })();
    // The double track built from the sampled centre line: two rails RAIL units either side, sleepers every few
    // samples, and a red signal on the inside of the curve just before every station still ahead.
    const RAIL = 8;
    const rails = (() => {
        if (!lens || lens.samples.length < 2) return null;
        const S = lens.samples, n = S.length;
        const normal = (i: number) => {
            const a = S[Math.max(0, i - 1)], b = S[Math.min(n - 1, i + 1)];
            const tx = b.x - a.x, ty = b.y - a.y, l = Math.hypot(tx, ty) || 1;
            return { x: -ty / l, y: tx / l };
        };
        const railPath = (from: number, to: number, side: 1 | -1) => {
            if (to - from < 1) return "";
            let out = "";
            for (let i = from; i <= to; i++) {
                const nn = normal(i), x = S[i].x + side * RAIL * nn.x, y = S[i].y + side * RAIL * nn.y;
                out += `${i === from ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)} `;
            }
            return out;
        };
        const idx = (L: number) => Math.max(0, Math.min(n - 1, Math.round(L / STEP)));
        const tI = idx(trainLen), dI = idx(doneLen);
        const both = (f: number, t: number) => [railPath(f, t, 1), railPath(f, t, -1)];
        const sleepers = [];
        for (let i = 0; i < n; i += 8) {
            const nn = normal(i), e = RAIL + 5;
            sleepers.push({ x1: S[i].x - e * nn.x, y1: S[i].y - e * nn.y, x2: S[i].x + e * nn.x, y2: S[i].y + e * nn.y });
        }
        const signals = stations.flatMap((st, k) => {
            if (st.done) return [];
            const i = idx(lens.at[k] - 70), nn = normal(i);
            const side = (S[i].x + nn.x * 10 - W / 2) ** 2 < (S[i].x - nn.x * 10 - W / 2) ** 2 ? 1 : -1;  // inside of the bend
            return [{ x: S[i].x + side * 34 * nn.x, y: S[i].y + side * 34 * nn.y + 30, label: `Not built yet: ${st.name}` }];
        });
        return { travelled: both(0, tI), waiting: both(tI, dI), ahead: both(dI, n - 1), sleepers, signals };
    })();
    const litUpTo = lens ? lens.at.filter((L) => L <= trainLen + 4).length - 1 : nowIndex;

    return (
        <div ref={wrapRef}>
            {/* Desktop: S-curve, cards on the outside of each bend */}
            <div className="relative hidden md:block" style={{ aspectRatio: `${W} / ${H}` }}>
                <svg viewBox={`0 0 ${W} ${H}`} className="absolute inset-0 h-full w-full" role="img"
                     aria-label={`Roadmap as a railway: ${stations.filter((s) => s.done).length} stations done, ${stations.filter((s) => !s.done).length} ahead.`}>
                    {/* measuring line (invisible): the track's centre */}
                    <path ref={pathRef} d={d} fill="none" stroke="none" />
                    {rails && (
                        <>
                            {/* sleepers between and under the rails */}
                            {rails.sleepers.map((sl, k) => (
                                <line key={k} x1={sl.x1} y1={sl.y1} x2={sl.x2} y2={sl.y2} className="stroke-[#c9b79c]" strokeWidth={4} strokeLinecap="round" />
                            ))}
                            {/* rails: ahead grey, done-but-not-yet-passed faded green, travelled green */}
                            {[rails.ahead, rails.waiting, rails.travelled].map((seg, k) => seg.map((d2, r) => (
                                <path key={`${k}-${r}`} d={d2} fill="none" strokeWidth={3.5} strokeLinecap="round"
                                      className={k === 0 ? "stroke-ink-3/70" : k === 1 ? "stroke-good/35" : "stroke-good"} />
                            )))}
                            {rails.signals.map((sg, k) => <Signal key={k} {...sg} />)}
                        </>
                    )}
                    {points.map((pt, i) => {
                        const s = stations[i], lit = i <= litUpTo && s.done;
                        return (
                            <g key={i}>
                                <circle cx={pt.x} cy={pt.y} r={20} className={s.done ? (lit ? "fill-good" : "fill-good/30") : "fill-[var(--color-paper)] stroke-accent"} strokeWidth={s.done ? 0 : 4} />
                                <circle cx={pt.x} cy={pt.y} r={7} className={s.done ? "fill-[var(--color-paper)]" : "fill-accent"} />
                            </g>
                        );
                    })}
                    <Train {...pos} />
                </svg>
                {points.map((pt, i) => {
                    const left = i % 2 === 0;
                    return (
                        <div key={i} className="absolute w-[28%]"
                             style={{ top: `${((pt.y - 60) / H) * 100}%`, ...(left ? { right: `${((W - pt.x + 110) / W) * 100}%` } : { left: `${((pt.x + 110) / W) * 100}%` }) }}>
                            <StationCard s={stations[i]} lit={i <= litUpTo} current={i === nowIndex} />
                        </div>
                    );
                })}
            </div>

            {/* Phones: a gently winding line on the left, cards beside it */}
            <ol className="md:hidden relative">
                {stations.map((s, i) => {
                    const lit = s.done && i <= Math.max(litUpTo, 0);
                    return (
                        <li key={i} className="relative pl-12 pb-10">
                            <svg className="absolute left-0 top-0 h-full w-10" viewBox="0 0 40 100" preserveAspectRatio="none" aria-hidden="true">
                                {i < stations.length - 1 && (() => {
                                    const seg = `M 20 12 C ${i % 2 ? 6 : 34} 40 ${i % 2 ? 34 : 6} 70 20 100`;
                                    const done = stations[i + 1].done;
                                    return (
                                        <>
                                            {/* sleepers, then two rails drawn as an outline (a wide stroke covered by a narrower one) */}
                                            <path d={seg} fill="none" className="stroke-[#c9b79c]" strokeWidth={16} strokeDasharray="3 7" vectorEffect="non-scaling-stroke" />
                                            <path d={seg} fill="none" className={done ? "stroke-good" : "stroke-ink-3/70"} strokeWidth={10} vectorEffect="non-scaling-stroke" />
                                            <path d={seg} fill="none" className="stroke-[var(--color-cloud)]" strokeWidth={5} vectorEffect="non-scaling-stroke" />
                                            <path d={seg} fill="none" className="stroke-[#c9b79c]" strokeWidth={5} strokeDasharray="2 8" vectorEffect="non-scaling-stroke" />
                                        </>
                                    );
                                })()}
                            </svg>
                            <span className={`absolute left-[11px] top-1 h-[18px] w-[18px] rounded-full ${s.done ? (lit ? "bg-good" : "bg-good/40") : "border-[3px] border-accent bg-[var(--color-paper)]"}`} />
                            {!s.done && (
                                <svg className="absolute left-[22px] -top-8 h-9 w-4" viewBox="-9 -68 18 70" aria-label={`Not built yet: ${s.name}`}>
                                    <Signal x={0} y={0} label={`Not built yet: ${s.name}`} />
                                </svg>
                            )}
                            {i === nowIndex && (
                                <svg className="absolute left-[20px] -top-[30px] h-8 w-[66px] -translate-x-1/2 -translate-y-1/2 rotate-90"
                                     viewBox="-92 -50 140 56" aria-hidden="true">
                                    <TrainArt />
                                </svg>
                            )}
                            <StationCard s={s} lit={lit} current={i === nowIndex} />
                        </li>
                    );
                })}
            </ol>
        </div>
    );
}
