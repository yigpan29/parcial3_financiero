import { expect, kpi, openModule, test } from './fixtures';

/**
 * Módulos 5, 6 y 7 — razones financieras, análisis horizontal y vertical, e
 * indicadores complementarios (RF-07, RF-08, RF-09).
 * Cubre T14, T15, T16, T17 y T18 desde la interfaz. Solo lectura: trabaja
 * sobre el caso base sin modificarlo.
 */

test('T14 · las 13 razones salen de ambos años con industria, semáforo y tendencia',
  async ({ page }) => {
    await openModule(page, 'razones');

    await expect(page.locator('[data-testid^="ratio-"]')).toHaveCount(13);

    const margen = page.getByTestId('ratio-margen');
    await expect(margen.locator('td').nth(1)).toHaveText('5.34%');   // 2024
    await expect(margen.locator('td').nth(2)).toHaveText('2.24%');   // 2025
    await expect(margen.locator('td').nth(3)).toHaveText('4.50%');   // industria
    await expect(margen).toHaveAttribute('data-status', 'desfavorable');
    await expect(margen).toContainText('deterioro');

    // Menor es favorable para el período promedio de cobro.
    const ppc = page.getByTestId('ratio-ppc');
    await expect(ppc.locator('td').nth(2)).toHaveText('50.07');
    await expect(ppc.locator('td').nth(3)).toHaveText('45.00');
    await expect(ppc).toContainText('menor es favorable');

    // Rotación de activos fijos: desviación menor al 10%, semáforo amarillo.
    await expect(page.getByTestId('ratio-rotacion_fijos'))
      .toHaveAttribute('data-status', 'aceptable');

    // Las cuatro categorías tienen comentario automático.
    const comentarios = page.locator('.card', { hasText: 'Comentario automático por categoría' });
    for (const categoria of ['Rentabilidad', 'Utilización de activos', 'Liquidez',
      'Utilización de deudas']) {
      await expect(comentarios.getByText(categoria, { exact: true })).toBeVisible();
    }
  });

test('cada razón muestra su fórmula y su sustitución con números', async ({ page }) => {
  await openModule(page, 'razones');

  const interes = page.getByTestId('ratio-interes_ganado');
  await expect(interes).toContainText('UAII / gastos por intereses');
  await expect(interes.locator('td').nth(2)).toHaveText('2.42');
  await interes.getByRole('button', { name: 'ƒ' }).click();

  await expect(page.getByText('2025: 518000.00 / 214000.00 = 2.42 veces')).toBeVisible();
  await expect(page.getByText('2024: 783000.00 / 165000.00 = 4.75 veces')).toBeVisible();
});

test('Du Pont reconstruye el ROE de los dos años', async ({ page }) => {
  await openModule(page, 'razones');

  const dupont = page.locator('.card', { hasText: 'Análisis Du Pont' });
  const base = dupont.locator('tbody tr', { hasText: '2024' });
  const objetivo = dupont.locator('tbody tr', { hasText: '2025' });

  await expect(base.locator('td').nth(5)).toHaveText('13.57%');
  await expect(objetivo.locator('td').nth(1)).toHaveText('2.24%');    // margen
  await expect(objetivo.locator('td').nth(2)).toHaveText('1.19');     // rotación
  await expect(objetivo.locator('td').nth(3)).toHaveText('2.23');     // multiplicador
  await expect(objetivo.locator('td').nth(4)).toHaveText('2.68%');    // ROA
  await expect(objetivo.locator('td').nth(5)).toHaveText('5.95%');    // ROE
});

test('T15 · el análisis horizontal y vertical calcula ambas variaciones',
  async ({ page }) => {
    await openModule(page, 'analisis');

    const ventas = page.getByTestId('arow-ventas_netas');
    await expect(ventas.locator('td').nth(1)).toHaveText('8,575,000.00');
    await expect(ventas.locator('td').nth(2)).toHaveText('9,311,000.00');
    await expect(ventas.locator('td').nth(3)).toHaveText('736,000.00');
    await expect(ventas.locator('td').nth(4)).toHaveText('8.58%');
    await expect(ventas.locator('td').nth(6)).toHaveText('100.00%');   // vertical 2025

    const activos = page.getByTestId('arow-activos_totales');
    await expect(activos.locator('td').nth(2)).toHaveText('7,793,750.00');
    await expect(activos.locator('td').nth(6)).toHaveText('100.00%');

    // La leyenda deja explícitas las convenciones de base cero y base negativa.
    await expect(page.getByText('Base cero: relativa N/D por division entre cero'))
      .toBeVisible();
    await expect(page.getByText(/base negativa/i).first()).toBeVisible();

    // Los dos gráficos mínimos se dibujan con los mismos datos de las tablas.
    await expect(page.locator('.recharts-surface').first()).toBeVisible();
    expect(await page.locator('.recharts-surface').count()).toBeGreaterThanOrEqual(2);
  });

test('T16, T17 y T18 · los siete indicadores complementarios', async ({ page }) => {
  await openModule(page, 'indicadores');

  // 1. Escudo fiscal
  await expect(kpi(page, 'kpi-escudo-fiscal')).toHaveText('106,500.00');
  await expect(page.getByText('Sin esos gastos')).toBeVisible();

  // 2. Costo después de impuestos
  const costos = page.locator('.card', { hasText: 'Costo después de impuestos' });
  await expect(costos.locator('tr', { hasText: 'Intereses' })).toContainText('160,500.00');
  await expect(costos.locator('tr', { hasText: 'Arrendamientos' })).toContainText('117,000.00');

  // 3. T16: sin precio de mercado, P/U queda en N/D y no se usa el valor nominal.
  await expect(kpi(page, 'kpi-pu')).toHaveText('N/D');
  await expect(page.getByText('El valor nominal no se usa como precio de mercado'))
    .toBeVisible();

  // 4. T17: ventas por producto suman 9,540,000 sin diferencia.
  const productos = page.locator('.card', { hasText: 'Ventas por producto' });
  await expect(productos.locator('tr', { hasText: 'Total de productos' }))
    .toContainText('9,540,000.00');
  await expect(productos.locator('tr', { hasText: 'Diferencia' })).toContainText('0.00');
  await expect(productos.locator('tr', { hasText: 'Diferencia' })).toContainText('Conciliado');

  // 5. Utilidad neta frente al flujo de operación
  const puente = page.locator('.card', { hasText: 'Utilidad neta frente al flujo' });
  await expect(puente.locator('tr', { hasText: '2025' })).toContainText('(14,000.00)');
  await expect(puente.getByText('Cuentas por cobrar comerciales')).toBeVisible();

  // 6. T18: la suma de los efectos iguala el cambio del ROE.
  const dupont = page.locator('.card', { hasText: 'Du Pont descompuesto' });
  const suma = dupont.locator('tr', { hasText: 'Suma de efectos' }).locator('td').nth(2);
  const cambio = dupont.locator('tr', { hasText: 'Cambio del ROE' }).locator('td').nth(2);
  await expect(suma).toHaveText('-7.62 pp');
  await expect(cambio).toHaveText('-7.62 pp');
  await expect(dupont.getByText('La suma de los efectos iguala exactamente el cambio del ROE.'))
    .toBeVisible();

  // 7. Costo de la política de crédito
  const credito = page.locator('.card', { hasText: 'Costo de la política de crédito' });
  await expect(credito).toContainText('131,125.00');
  await expect(credito).toContainText('Costo adicional por financiar a los clientes');
});
