import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { MASCOT_PHRASES } from './mascotPhrases';
import { Blossom } from './ThemeOrnaments';

const INTERVAL = 7_000;
const VISIBILITY_KEY = 'altamira.mascot.visible';
const CORNER_KEY = 'altamira.mascot.corner';

function readPreference(key: string) {
  try { return localStorage.getItem(key); } catch { return null; }
}

function remember(key: string, value: string) {
  try { localStorage.setItem(key, value); } catch { /* almacenamiento opcional */ }
}

function Rabbit({ pageTurn }: { pageTurn: string }) {
  const eyes = useRef<SVGGElement>(null);
  const outlines = useRef<SVGGElement>(null);

  useEffect(() => {
    const eyeGroup = eyes.current;
    const fixedEyes = outlines.current;
    if (!eyeGroup || !fixedEyes) return;
    const precise = window.matchMedia('(any-hover: hover) and (any-pointer: fine)');
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    let pointer: { x: number; y: number } | null = null;
    let frame = 0;
    let x = 0;
    let y = 0;

    const draw = () => {
      frame = 0;
      const rect = fixedEyes.getBoundingClientRect();
      const dx = pointer ? pointer.x - (rect.left + rect.width / 2) : 0;
      const dy = pointer ? pointer.y - (rect.top + rect.height / 2) : 0;
      const distance = Math.max(85, Math.hypot(dx, dy));
      const goalX = 3.1 * dx / distance;
      const goalY = 3.1 * dy / distance;
      x += (goalX - x) * 0.22;
      y += (goalY - y) * 0.22;
      const moving = Math.hypot(x - goalX, y - goalY) > 0.025;
      if (!moving) { x = goalX; y = goalY; }
      eyeGroup.setAttribute('transform', `translate(${x.toFixed(3)} ${y.toFixed(3)})`);
      if (moving) frame = requestAnimationFrame(draw);
    };

    function center() {
      pointer = null;
      if (!reduced.matches && !frame && (x || y)) frame = requestAnimationFrame(draw);
    }
    function track(event: PointerEvent) {
      if (event.pointerType !== 'mouse') { center(); return; }
      if (!precise.matches || reduced.matches) return;
      pointer = { x: event.clientX, y: event.clientY };
      if (!frame) frame = requestAnimationFrame(draw);
    }
    function leave(event: PointerEvent) {
      if (!event.relatedTarget) center();
    }
    const reset = () => {
      cancelAnimationFrame(frame);
      frame = 0;
      pointer = null;
      x = 0;
      y = 0;
      eyeGroup.setAttribute('transform', 'translate(0 0)');
    };
    window.addEventListener('pointermove', track, { passive: true });
    window.addEventListener('pointerout', leave);
    window.addEventListener('blur', center);
    precise.addEventListener('change', reset);
    reduced.addEventListener('change', reset);
    return () => {
      window.removeEventListener('pointermove', track);
      window.removeEventListener('pointerout', leave);
      window.removeEventListener('blur', center);
      precise.removeEventListener('change', reset);
      reduced.removeEventListener('change', reset);
      cancelAnimationFrame(frame);
    };
  }, []);

  return (
    <svg className="mascot-rabbit" aria-hidden="true" viewBox="0 0 136 128">
      <g stroke="#32142a" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
        <path fill="#b52e60" d="M33 60C22 49 9 12 21 7c13-5 29 17 33 35 9-4 17-5 26-3C82 17 98 2 108 9c13 9 0 40-9 50l-18 14Z" />
        <path fill="#f2a2b8" stroke="none" d="M35 45C25 33 21 16 25 16c7-1 18 15 21 28Zm53-1c3-12 11-27 16-26 5 1-2 19-7 27Z" />
        <path fill="#d95582" d="M15 78c0-23 20-40 46-41 29-2 49 15 51 39 1 13-6 22-14 27 10 13-2 22-30 22-24 0-37-5-36-19C22 101 15 91 15 78Z" />
        <path fill="#fff0d9" d="M29 75c1-15 13-25 28-24 6 0 9 4 10 7 4-6 10-9 17-7 12 3 20 14 20 27 0 15-17 24-38 24-22 0-39-10-37-27Z" />
        <path fill="none" stroke="#f9b9cb" d="M24 62c5-10 12-15 20-17" />
        <path fill="#ffda92" d="m29 103 16 5-10 12c-9-3-10-10-6-17Z" />
        <g strokeWidth="2">
          <path fill="#ffdb96" d="m77 97 18-5 25 7-6 23-22 3-20-9Z" />
          <path fill="#fff0d9" d="m75 96 17 5 5 20-21-6Z" />
          <path fill="#fff0d9" d="m92 101 7-7 21 2-8 20-15 5Z" />
          <path stroke="#b86b7a" d="m81 102 7 2m-6 4 7 2m13-9 10-1m-12 7 10-2" />
          <path key={pageTurn} className="mascot-page" fill="#fff0d9" d="m92 101 10-9 17 4-7 18-15 7Z" />
          <path fill="#fff0d9" d="M71 106c-7-6 1-13 8-8 4 3 2 9-2 11Zm44 4c1-7 8-7 10-3 2 5-3 9-7 8Z" />
        </g>
        <g ref={outlines} fill="#fff9ee" strokeWidth="1.6">
          <ellipse cx="50" cy="75" rx="8.6" ry="9" />
          <ellipse cx="81" cy="75" rx="8.6" ry="9" />
        </g>
        <g ref={eyes} className="mascot-pupils" stroke="none" transform="translate(0 0)">
          <circle cx="50" cy="75" r="4.1" fill="#32142a" />
          <circle cx="81" cy="75" r="4.1" fill="#32142a" />
          <circle cx="49" cy="73.5" r="1.25" fill="#fff9ee" />
          <circle cx="80" cy="73.5" r="1.25" fill="#fff9ee" />
        </g>
        <path fill="#a83a61" stroke="none" d="M62 84q4-3 8 0-1 3-4 4-3-1-4-4Z" />
        <path fill="none" strokeWidth="1.5" d="M61 91q5 5 10 0" />
        <g fill="#f4a3ad" stroke="none">
          <ellipse cx="40" cy="86" rx="5" ry="2.5" /><ellipse cx="91" cy="86" rx="5" ry="2.5" />
        </g>
        <path fill="#ffe5a9" strokeWidth="2" d="M105 42c-2-13 12-15 12-3 12-5 17 7 5 11 9 9-2 16-8 7-4 12-16 8-12-3-13 2-14-11 3-12Z" />
        <circle cx="112" cy="48" r="4.2" strokeWidth="1.5" fill="#e56e8f" />
      </g>
    </svg>
  );
}

export function Mascot({ route, toolbar }: { route: string; toolbar: HTMLElement | null }) {
  const [visible, setVisible] = useState(() => readPreference(VISIBILITY_KEY) !== '0');
  const [left, setLeft] = useState(() => readPreference(CORNER_KEY) === 'left');
  const [speech, setSpeech] = useState({ index: 0, announcement: '' });
  const phrase = speech.index;

  function nextPhrase(announce: boolean) {
    setSpeech((current) => {
      const index = (current.index + 1) % MASCOT_PHRASES.length;
      return { index, announcement: announce ? MASCOT_PHRASES[index] : current.announcement };
    });
  }

  function toggleVisibility() {
    remember(VISIBILITY_KEY, visible ? '0' : '1');
    setVisible(!visible);
  }

  useEffect(() => {
    if (!visible) return;
    let timer: number | undefined;
    let active = true;
    const paused = () => document.visibilityState !== 'visible' ||
      Boolean(document.activeElement?.closest('input, textarea, select, [contenteditable]')) ||
      Boolean(document.querySelector('dialog[open]'));
    const sync = () => {
      if (!active) return;
      if (paused()) {
        window.clearTimeout(timer);
        timer = undefined;
      } else if (timer === undefined) {
        timer = window.setTimeout(() => {
          if (!paused()) nextPhrase(false);
          timer = undefined;
        }, INTERVAL);
      }
    };
    const afterFocusChange = () => queueMicrotask(sync);
    const dialogs = new MutationObserver((changes) => {
      if (changes.some(({ target }) => target instanceof HTMLDialogElement)) sync();
    });
    dialogs.observe(document.body, { subtree: true, attributes: true, attributeFilter: ['open'] });
    document.addEventListener('focusin', afterFocusChange);
    document.addEventListener('focusout', afterFocusChange);
    document.addEventListener('visibilitychange', sync);
    sync();
    return () => {
      active = false;
      dialogs.disconnect();
      document.removeEventListener('focusin', afterFocusChange);
      document.removeEventListener('focusout', afterFocusChange);
      document.removeEventListener('visibilitychange', sync);
      window.clearTimeout(timer);
    };
  }, [visible, phrase]);

  return (
    <>
      {toolbar && createPortal(
        <button type="button" className="mascot-toggle"
          onClick={toggleVisibility} aria-expanded={visible} aria-controls={visible ? 'mascot-dock' : undefined}>
          <Blossom /> <span>{visible ? 'Ocultar mascota' : 'Mostrar mascota'}</span>
        </button>,
        toolbar,
      )}
      {visible && (
        <aside className={`mascot-dock${left ? ' mascot-left' : ''}`}
          id="mascot-dock" aria-label="Mascota financiera">
          <div className="mascot-card">
            <div className="mascot-copy">
              <div className="mascot-tools">
                <strong>Nela</strong>
                <button type="button" className="mascot-move"
                  aria-label={left ? 'Mover mascota a la derecha' : 'Mover mascota a la izquierda'}
                  title={left ? 'Mover mascota a la derecha' : 'Mover mascota a la izquierda'}
                  onClick={() => {
                    remember(CORNER_KEY, left ? 'right' : 'left');
                    setLeft(!left);
                  }}>
                  <svg aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor"
                    strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M3 7h14m-3-3 3 3-3 3M17 13H3m3-3-3 3 3 3" />
                  </svg>
                </button>
              </div>
              <p id="mascot-phrase" aria-live="off">{MASCOT_PHRASES[phrase]}</p>
              <span className="mascot-announcement" role="status">{speech.announcement}</span>
            </div>
            <button type="button" className="mascot-next" onClick={() => nextPhrase(true)}
              title="Siguiente frase" aria-label="Siguiente frase">
              <Rabbit pageTurn={`${route}/${phrase}`} />
            </button>
          </div>
        </aside>
      )}
    </>
  );
}
