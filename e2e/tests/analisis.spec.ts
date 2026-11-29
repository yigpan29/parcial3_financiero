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
    await expect(margen).toHaveAttribute('data-status-base', 'favorable');   // semáforo 2024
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

  await expect(page.getByText('2025: 518,000 / 214,000 = 2.42 veces')).toBeVisible();
  await expect(page.getByText('2024: 783,000 / 165,000 = 4.75 veces')).toBeVisible();

  // Porcentajes: sin "%" duplicado y diferencias en puntos porcentuales.
  const margen = page.getByTestId('ratio-margen');
  await margen.getByRole('button', { name: 'ƒ' }).click();
  await expect(page.getByText('2025: 208,500 / 9,311,000 = 2.24%', { exact: true })).toBeVisible();
  await expect(margen.locator('td').nth(5)).toHaveText('-2.26 pp');
});

test('Du Pont concilia con datos originales y su tabla no tapa los comentarios',
  async ({ page }) => {
    for (const width of [1024, 1366, 1920]) {
      await page.setViewportSize({ width, height: 900 });
      await openModule(page, 'razones');

      await expect(page.getByTestId('dupont-2025')).toHaveAttribute('data-concilia', 'true');

      const layout = await page.getByTestId('dupont-card').evaluate((card) => {
        const comment = card.nextElementSibling as HTMLElement;
        const scroll = card.querySelector('[data-testid="dupont-scroll"]') as HTMLElement;
        const c = card.getBoundingClientRect();
        const m = comment.getBoundingClientRect();
        const s = scroll.getBoundingClientRect();
        const sameRow = Math.abs(c.top - m.top) < 5;
        return {
          overlap: sameRow ? c.right > m.left + 0.5 : c.bottom > m.top + 0.5,
          scrollInsideCard: s.left >= c.left - 0.5 && s.right <= c.right + 0.5,
        };
      });
      expect(layout.overlap, `ancho ${width}`).toBe(false);
      expect(layout.scrollInsideCard, `ancho ${width}`).toBe(true);
    }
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
    await expect(page.getByText(/Base cero: la variación % es N\/D por división entre cero/))
      .toBeVisible();
    await expect(page.getByText(/base negativa/i).first()).toBeVisible();

    // Utilidades retenidas: saldo final contra saldo final, sin filas "solo en".
    const retenidas = page.getByTestId('arow-retenidas_cierre');
    await expect(retenidas.locator('td').nth(1)).toHaveText('1,976,250.00');
    await expect(retenidas.locator('td').nth(2)).toHaveText('2,101,750.00');
    await expect(retenidas.locator('td').nth(3)).toHaveText('125,500.00');
    await expect(retenidas.locator('td').nth(4)).toHaveText('6.35%');
    await expect(page.getByText(/solo en/)).toHaveCount(0);

    // UPA: el vertical no aplica.
    await expect(page.getByTestId('arow-upa').locator('td').nth(5)).toHaveText('N/A');

    // Los dos gráficos mínimos se dibujan con los mismos datos de las tablas.
    await expect(page.locator('.recharts-surface').first()).toBeVisible();
    expect(await page.locator('.recharts-surface').count()).toBeGreaterThanOrEqual(2);
  });

test('el filtro por grupo muestra solo las cuentas del grupo y los totales aparte',
  async ({ page }) => {
    await openModule(page, 'analisis');
    const balance = page.getByTestId('tabla-balance');
    const resultados = page.getByTestId('tabla-resultados');

    // Activos: secciones de activo con sus subtotales; nada de pasivos ni capital.
    await page.selectOption('#filtro-grupo', '1');
    await expect(balance.getByTestId('arow-activo_corriente')).toContainText('3,204,750.00');
    await expect(balance.getByTestId('arow-activo_fijo')).toBeVisible();
    await expect(balance.getByTestId('arow-pasivo_corriente')).toHaveCount(0);
    await expect(balance.getByTestId('arow-patrimonio')).toHaveCount(0);
    await expect(balance.getByTestId('arow-h_pasivo_corriente')).toHaveCount(0);
    // Los nombres del catálogo y de Altamira se conservan.
    await expect(balance.getByText('Cuentas por cobrar a clientes')).toBeVisible();
    await expect(balance.getByText('Cuentas por cobrar comerciales')).toBeVisible();
    // Totales generales en una sección aparte, calculados con todas las cuentas.
    const totales = page.getByTestId('tabla-balance-totales');
    await expect(totales).toContainText('Totales generales del estado');
    await expect(totales.getByTestId('atotal-activos_totales')).toContainText('7,793,750.00');
    await expect(totales.getByTestId('atotal-pasivo_patrimonio')).toContainText('7,793,750.00');
    // El estado de resultados no tiene cuentas de activo.
    await expect(page.getByTestId('tabla-resultados-sin-cuentas')).toBeVisible();

    // Capital: incluye el desglose de utilidades retenidas.
    await page.selectOption('#filtro-grupo', '3');
    await expect(balance.getByTestId('arow-retenidas_cierre')).toContainText('125,500.00');
    await expect(balance.getByTestId('arow-ret_inicial')).toBeVisible();
    await expect(balance.getByTestId('arow-patrimonio')).toContainText('3,501,750.00');

    // Ingresos: ventas, devoluciones e ingresos financieros; sin costos ni gastos.
    await page.selectOption('#filtro-grupo', '4');
    await expect(resultados.getByTestId('arow-ing:4.4.01')).toContainText('9,540,000.00');
    await expect(resultados.getByTestId('arow-ino:4.3.04')).toBeVisible();
    await expect(resultados.getByTestId('arow-cos:5.4.01')).toHaveCount(0);
    await expect(resultados.getByTestId('arow-int:6.3.01')).toHaveCount(0);
    await expect(page.getByTestId('tabla-resultados-totales').getByTestId('atotal-ventas_netas'))
      .toContainText('9,311,000.00');

    // Todas las cuentas: vuelve la tabla completa con sus totales en su lugar.
    await page.selectOption('#filtro-grupo', '');
    await expect(page.getByTestId('arow-ventas_netas')).toContainText('9,311,000.00');
    await expect(page.getByTestId('arow-pasivo_corriente')).toBeVisible();
    await expect(page.getByTestId('tabla-balance-totales')).toHaveCount(0);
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
  await expect(puente.getByText('Cuentas por cobrar a clientes')).toBeVisible();

  // 6. T18: la suma de los efectos iguala el cambio del ROE.
  const dupont = page.locator('.card', { hasText: 'Du Pont descompuesto' });
  const suma = dupont.locator('tr', { hasText: 'Suma de efectos' }).locator('td').nth(2);
  const cambio = dupont.locator('tr', { hasText: 'Cambio del ROE' }).locator('td').nth(2);
  await expect(suma).toHaveText('-7.62 pp');
  await expect(cambio).toHaveText('-7.62 pp');
  // La suma matemática y la conciliación financiera se informan por separado.
  await expect(dupont.getByText(/se cumple siempre por construcción/)).toBeVisible();
  await expect(dupont.getByText('válida', { exact: true })).toBeVisible();
  await expect(dupont.getByText(/dependen del orden de sustitución/)).toBeVisible();

  // 3. Valor en libros comparativo 2024 y 2025.
  const libros = page.getByTestId('fila-valor-libros');
  await expect(libros.locator('td').nth(1)).toHaveText('16.88');
  await expect(libros.locator('td').nth(2)).toHaveText('17.51');

  // 5. Tres grupos de capital de trabajo de 2025 (inventarios agrupados, CxC netas).
  await expect(page.getByTestId('flujo-2025')).toContainText('(285,000.00)');
  await expect(page.getByTestId('flujo-2025')).toContainText('(267,000.00)');
  await expect(page.getByTestId('flujo-2024')).toContainText('(85,000.00)');

  // 7. Costo de la política de crédito
  const credito = page.locator('.card', { hasText: 'Costo de la política de crédito' });
  await expect(credito).toContainText('131,125.00');
  await expect(credito).toContainText('Costo adicional por financiar a los clientes');
});
