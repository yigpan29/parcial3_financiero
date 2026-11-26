import type { ReactNode } from 'react';

/** Iconos del menú lateral, en SVG propio: la aplicación no depende de internet. */
const ICONS: Record<string, ReactNode> = {
  inicio: <path d="M3 11l9-8 9 8M5 10v10h14V10M10 20v-6h4v6" />,
  catalogo: <path d="M4 4h12a3 3 0 0 1 3 3v13H7a3 3 0 0 1-3-3V4zM4 17a3 3 0 0 1 3-3h12" />,
  captura: <path d="M4 20h4L18 10l-4-4L4 16v4zM13 7l4 4" />,
  resultados: <path d="M4 19V5M4 19h16M8 15l3-4 3 2 4-6" />,
  balance: <path d="M12 4v16M5 20h14M5 8h14M5 8l-2 6a3 3 0 0 0 4 0L5 8zM19 8l-2 6a3 3 0 0 0 4 0l-2-6z" />,
  flujo: <path d="M4 8h14l-3-3M20 16H6l3 3" />,
  razones: (
    <>
      <path d="M5 19L19 5" />
      <circle cx="7" cy="7.5" r="2" />
      <circle cx="17" cy="16.5" r="2" />
    </>
  ),
  analisis: <path d="M5 20V10M12 20V4M19 20v-7" />,
  indicadores: (
    <>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="5" />
      <circle cx="12" cy="12" r="1" />
    </>
  ),
  herramientas: <path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6l8-3zM9 12l2 2 4-4" />,
  cerrar: <path d="M15 6l-6 6 6 6" />,
  abrir: <path d="M9 6l6 6-6 6" />,
};

export function NavIcon({ name }: { name: string }) {
  return (
    <svg
      className="nav-icon"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {ICONS[name] ?? ICONS.inicio}
    </svg>
  );
}
