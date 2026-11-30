import { useEffect, useRef } from 'react';

export function Blossom({ className }: { className?: string }) {
  return (
    <svg aria-hidden="true" className={className} viewBox="0 0 40 40">
      <g fill="currentColor">
        <ellipse cx="20" cy="11" rx="5.5" ry="8" />
        <ellipse cx="20" cy="11" rx="5.5" ry="8" transform="rotate(72 20 20)" />
        <ellipse cx="20" cy="11" rx="5.5" ry="8" transform="rotate(144 20 20)" />
        <ellipse cx="20" cy="11" rx="5.5" ry="8" transform="rotate(216 20 20)" />
        <ellipse cx="20" cy="11" rx="5.5" ry="8" transform="rotate(288 20 20)" />
      </g>
      <circle cx="20" cy="20" r="4.5" fill="var(--butter)" />
    </svg>
  );
}

export function SavePetal() {
  return <span className="save-petal" aria-hidden="true" />;
}

const PROTECTED = 'table, .table-wrap, .statement-table, .table-scroll, .scroll-x, form, dialog, '
  + 'button, a, input, select, textarea, label, summary, [role="button"], [contenteditable]';

const TRAIL_PATTERN = [
  [-3, 0, -12, 13, 110, 8, ''],
  [4, -5, 8, -4, -95, 7, 'trail-spark cream'],
  [1, 5, -4, 17, 150, 5, 'cream'],
  [7, 2, 14, 9, 80, 5, 'trail-spark'],
] as const;
const SPARK_PATTERN = [[-24, -8], [-17, -20], [0, -25], [17, -20], [24, -8], [16, 12], [-16, 12]];
const SVG_NS = 'http://www.w3.org/2000/svg';

function createHammer() {
  const hammer = document.createElementNS(SVG_NS, 'svg');
  // The center of the striking face is (0, 0) in the artwork.
  hammer.setAttribute('viewBox', '-36 -50 72 72');
  hammer.setAttribute('class', 'click-hammer');
  hammer.innerHTML = `
    <path d="M3-15q4-4 8 0l15 29q2 5-3 7-4 2-7-3L2-8q-2-4 1-7Z"
      fill="#f294b6" stroke="#82284e" stroke-width="2"/>
    <rect class="hammer-face" x="-21" y="-26" width="42" height="25" rx="8"
      fill="#f77ba8" stroke="#82284e" stroke-width="2"/>
    <path d="M-14-20q1-2 5-2H9" fill="none" stroke="#ffe5ee" stroke-width="3" stroke-linecap="round"/>
    <path d="M-12-5h24q6 0 6-6" fill="none" stroke="#cf416f" stroke-width="3" stroke-linecap="round"/>
    <path d="m10-19 2 3 3 2-3 1-1 4-2-3-3-2 3-1Z" fill="#fff0df"/>
  `;
  return hammer;
}

export function PetalTrail() {
  const layer = useRef<HTMLDivElement>(null);
  const impacts = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const surface = layer.current;
    const impactLayer = impacts.current;
    if (!surface || !impactLayer) return;
    const enabled = window.matchMedia('(any-hover: hover) and (any-pointer: fine) and (prefers-reduced-motion: no-preference)');
    let last: { x: number; y: number; time: number } | undefined;
    const clear = () => {
      surface.replaceChildren();
      last = undefined;
    };
    const clearEffects = () => {
      clear();
      impactLayer.replaceChildren();
    };
    const clearOnExit = (event: PointerEvent) => { if (!event.relatedTarget) clear(); };
    const move = (event: PointerEvent) => {
      const target = event.target;
      if (!enabled.matches || event.pointerType !== 'mouse' || event.buttons ||
          !(target instanceof Element) || target.closest(PROTECTED) ||
          !target.closest('[data-petal-surface]') ||
          window.getSelection()?.type === 'Range' ||
          document.querySelector('dialog[open]') ||
          (getComputedStyle(target).userSelect !== 'none' &&
            Array.from(target.childNodes).some((node) =>
              node.nodeType === Node.TEXT_NODE && node.textContent?.trim()))) {
        if (surface.firstChild) clear();
        return;
      }
      if (last && (event.timeStamp - last.time < 28 ||
          Math.hypot(event.clientX - last.x, event.clientY - last.y) < 7)) return;
      for (const [x, y, dx, dy, spin, size, appearance] of TRAIL_PATTERN) {
        const petal = document.createElement('span');
        petal.style.left = `${event.clientX + x}px`;
        petal.style.top = `${event.clientY + y}px`;
        petal.style.setProperty('--drift-x', `${dx}px`);
        petal.style.setProperty('--drift-y', `${dy}px`);
        petal.style.setProperty('--spin', `${spin}deg`);
        petal.style.setProperty('--particle-size', `${size}px`);
        petal.className = appearance;
        petal.addEventListener('animationend', () => petal.remove(), { once: true });
        if (surface.childElementCount >= 40) surface.firstElementChild?.remove();
        surface.append(petal);
      }
      last = { x: event.clientX, y: event.clientY, time: event.timeStamp };
    };

    const click = (event: MouseEvent) => {
      if (!enabled.matches || event.button !== 0 || !event.detail ||
          ('pointerType' in event && event.pointerType !== 'mouse') ||
          !(event.target instanceof Element) || !event.target.closest('.app')) return;
      const box = document.createElement('div');
      box.className = 'click-impact';
      box.style.left = `${event.clientX}px`;
      box.style.top = `${event.clientY}px`;
      if (event.clientX > window.innerWidth - 52) box.classList.add('impact-flip-x');
      if (event.clientY < 62) box.classList.add('impact-flip-y');

      const hammer = createHammer();
      box.append(hammer);
      for (const [x, y] of SPARK_PATTERN) {
        const spark = document.createElement('span');
        spark.className = 'click-spark';
        spark.style.setProperty('--spark-x', `${x}px`);
        spark.style.setProperty('--spark-y', `${y}px`);
        box.append(spark);
      }
      hammer.addEventListener('animationend', () => box.remove(), { once: true });
      if (impactLayer.childElementCount >= 3) impactLayer.firstElementChild?.remove();
      impactLayer.append(box);
    };

    window.addEventListener('pointermove', move, { passive: true });
    window.addEventListener('pointerout', clearOnExit);
    window.addEventListener('pointerdown', clear);
    window.addEventListener('click', click, { capture: true, passive: true });
    window.addEventListener('scroll', clear, true);
    window.addEventListener('blur', clearEffects);
    enabled.addEventListener('change', clearEffects);
    return () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerout', clearOnExit);
      window.removeEventListener('pointerdown', clear);
      window.removeEventListener('click', click, true);
      window.removeEventListener('scroll', clear, true);
      window.removeEventListener('blur', clearEffects);
      enabled.removeEventListener('change', clearEffects);
      clearEffects();
    };
  }, []);

  return <>
    <div className="petal-trail" ref={layer} aria-hidden="true" />
    <div className="click-effects" ref={impacts} aria-hidden="true" />
  </>;
}
