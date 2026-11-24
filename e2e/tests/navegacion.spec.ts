import { expect, kpi, openModule, test } from './fixtures';

/**
 * T33 (parcial) y sección 3.1 del PRD: acceso directo sin inicio de sesión,
 * modo oscuro exclusivo y menú con los siete módulos obligatorios más el
 * catálogo y el inicio.
 */

const MODULOS: { ruta: string; enlace: string; titulo: RegExp }[] = [
  { ruta: 'inicio', enlace: 'Inicio', titulo: /^Inicio/ },
  { ruta: 'catalogo', enlace: 'Catálogo de cuentas', titulo: /^Catálogo de cuentas$/ },
  { ruta: 'captura', enlace: 'Captura de datos', titulo: /^Captura de datos · \d{4}$/ },
  { ruta: 'resultados', enlace: 'Estado de resultados', titulo: /^Estado de resultados$/ },
  { ruta: 'balance', enlace: 'Balance general', titulo: /^Balance general$/ },
  { ruta: 'flujo', enlace: 'Flujo de efectivo', titulo: /^Flujo de efectivo/ },
  { ruta: 'razones', enlace: 'Razones financieras', titulo: /^Las 13 razones financieras$/ },
  {
    ruta: 'analisis',
    enlace: 'Análisis horizontal y vertical',
    titulo: /^Análisis horizontal y vertical$/,
  },
  {
    ruta: 'indicadores',
    enlace: 'Indicadores complementarios',
    titulo: /^Indicadores complementarios$/,
  },
];

test('abre sin inicio de sesión y solo en modo oscuro', async ({ page }) => {
  await page.goto('/');

  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('input[type="password"]')).toHaveCount(0);
  await expect(page.getByText(/iniciar sesión|contraseña|usuario y clave/i)).toHaveCount(0);
  await expect(page.getByRole('button', { name: /tema|modo claro|modo oscuro/i })).toHaveCount(0);

  // El fondo es oscuro de verdad, no solo por el atributo.
  const fondo = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  const [r, g, b] = fondo.match(/\d+/g)!.map(Number);
  expect(r + g + b, `el fondo ${fondo} debería ser oscuro`).toBeLessThan(150);

  await expect(page.getByText('Industrias Plásticas Altamira').first()).toBeVisible();
});

test('el menú lateral llega a los nueve módulos', async ({ page }) => {
  await page.goto('/');
  for (const modulo of MODULOS) {
    await page.getByRole('link', { name: modulo.enlace, exact: true }).click();
    await expect(page.locator('h1')).toHaveText(modulo.titulo);
    await expect(page).toHaveURL(new RegExp(`#/${modulo.ruta}$`));
  }
});

test('el inicio muestra los indicadores del caso y las conciliaciones en verde',
  async ({ page }) => {
    await openModule(page, 'inicio');

    await expect(kpi(page, 'kpi-ventas-netas')).toHaveText('9,311,000.00');
    await expect(kpi(page, 'kpi-utilidad-neta')).toHaveText('208,500.00');
    await expect(kpi(page, 'kpi-activos-totales')).toHaveText('7,793,750.00');
    await expect(kpi(page, 'kpi-flujo-operacion')).toHaveText('194,500.00');

    // Semáforo de las 13 razones visible en el inicio.
    await expect(page.getByRole('heading', { name: 'Semáforo de las 13 razones' }))
      .toBeVisible();

    // Panel de conciliaciones sin errores en el caso base.
    await expect(page.getByTestId('check-balanza')).toHaveAttribute('data-status', 'ok');
    await expect(page.getByTestId('check-balance')).toHaveAttribute('data-status', 'ok');
    await expect(page.getByTestId('check-caja')).toHaveAttribute('data-status', 'ok');
    await expect(page.getByTestId('check-isr')).toHaveAttribute('data-status', 'ok');
    await expect(page.getByText('Resultados provisionales', { exact: true })).toHaveCount(0);
  });

test('el selector de período y el comparativo cambian el análisis', async ({ page }) => {
  await openModule(page, 'inicio');
  await expect(kpi(page, 'kpi-utilidad-neta')).toHaveText('208,500.00');

  await page.selectOption('#periodo', '2024');
  await expect(kpi(page, 'kpi-utilidad-neta')).toHaveText('458,250.00');
  await expect(kpi(page, 'kpi-ventas-netas')).toHaveText('8,575,000.00');
  // Al cambiar de período el comparativo se mueve solo al año anterior.
  await expect(page.locator('#comparativo')).toHaveValue('2023');

  await page.selectOption('#periodo', '2025');
  await expect(kpi(page, 'kpi-utilidad-neta')).toHaveText('208,500.00');
});
