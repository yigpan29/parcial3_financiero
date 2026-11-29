import {
  cell, expect, goModule, kpi, openModule, test, typeInCell, useScenario,
} from './fixtures';

/**
 * Módulos 2, 3 y 4 — estado de resultados, balance general y flujo de efectivo
 * (RF-04, RF-05, RF-06). Cubre T09, T10, T11, T12, T13, T26 y T27 desde la
 * interfaz, incluida la edición directa de partidas.
 */

function importe(page: import('@playwright/test').Page, key: string) {
  return page.getByTestId(`line-${key}`).getByTestId('line-amount');
}

test.describe('lectura sobre el caso base', () => {
  test('un balance cerrado sin nominales indica que no hay resultados', async ({ page }) => {
    await openModule(page, 'resultados');
    await page.locator('#periodo').selectOption('2023');
    await expect(page.getByText('El período solo contiene un balance cerrado. No hay datos de resultados.'))
      .toBeVisible();
    await expect(page.getByTestId('kpi-utilidad-neta')).toHaveCount(0);
    await expect(page.getByRole('link', { name: 'Exportar PDF' })).toHaveAttribute('href', /target=2023/);
  });

  test('una respuesta tardía no reemplaza el estado del período activo', async ({ page }) => {
    await openModule(page, 'resultados');
    await expect(kpi(page, 'kpi-utilidad-neta')).toHaveText('208,500.00');
    let release!: () => void;
    let markHeld!: () => void;
    const gate = new Promise<void>((resolve) => { release = resolve; });
    const held = new Promise<void>((resolve) => { markHeld = resolve; });
    await page.route(/\/api\/analysis\/\d+\?target=2024/, async (route) => {
      const response = await route.fetch();
      markHeld();
      await gate;
      await route.fulfill({ response });
    }, { times: 1 });
    try {
      await page.locator('#periodo').selectOption('2024');
      await held;
      await expect(page.getByTestId('kpi-utilidad-neta')).toHaveCount(0);
      const current = page.waitForResponse((response) => response.url().includes('target=2025'));
      await page.locator('#periodo').selectOption('2025');
      await current;
      const delayed = page.waitForResponse((response) => response.url().includes('target=2024'));
      release();
      await (await delayed).finished();
      await page.evaluate(() => new Promise<void>((resolve) =>
        requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
      await expect(kpi(page, 'kpi-utilidad-neta')).toHaveText('208,500.00');
      await expect(page.getByRole('link', { name: 'Exportar XLSX' })).toHaveAttribute('href', /target=2025/);
    } finally {
      release();
    }
  });

  test('el estado de resultados encadena de ventas netas a la UPA', async ({ page }) => {
    await openModule(page, 'resultados');

    await expect(importe(page, 'ventas_netas')).toHaveText('9,311,000.00');
    await expect(importe(page, 'costo_ventas')).toHaveText('6,271,000.00');
    await expect(importe(page, 'utilidad_bruta')).toHaveText('3,040,000.00');
    await expect(importe(page, 'gastos_operativos')).toHaveText('2,522,000.00');
    await expect(importe(page, 'uaii')).toHaveText('518,000.00');
    await expect(importe(page, 'uai')).toHaveText('278,000.00');
    await expect(importe(page, 'isr')).toHaveText('69,500.00');
    await expect(importe(page, 'utilidad_neta')).toHaveText('208,500.00');
    await expect(importe(page, 'upa')).toHaveText('1.04');
    await expect(page.getByTestId('line-ventas_netas').locator('td')).toHaveCount(3);
    await page.getByTestId('line-upa').getByRole('button', { name: 'ƒ' }).click();
    await expect(page.getByTestId('trace')).toContainText('1.0425');

    // La columna comparativa trae 2024 calculado, no escrito a mano.
    await page.getByLabel('Mostrar comparativo').check();
    const ventas2024 = page.getByTestId('line-ventas_netas').locator('td').nth(1);
    await expect(ventas2024).toHaveText('8,575,000.00');
    await expect(page.getByTestId('line-upa').locator('td').nth(1)).toHaveText('2.29');

    // Sin subtotales que repiten una sola cuenta; las cuentas reales sí se muestran.
    for (const key of ['ventas_brutas', 'devoluciones', 'ingresos_no_operativos', 'intereses',
      'otros_no_operativos']) {
      await expect(page.getByTestId(`line-${key}`)).toHaveCount(0);
    }
    await expect(importe(page, 'ing:4.4.01').locator('input')).toHaveValue('9,540,000.00');
    await expect(importe(page, 'int:6.3.01').locator('input')).toHaveValue('214,000.00');
    await expect(importe(page, 'ono:6.7.01').locator('input')).toHaveValue('38,000.00');
  });

  test('cada resultado muestra su fórmula y sus cuentas fuente', async ({ page }) => {
    await openModule(page, 'resultados');
    await page.getByTestId('line-uaii').getByRole('button', { name: 'ƒ' }).click();

    const traza = page.getByTestId('trace');
    await expect(traza).toContainText('UAII');
    await expect(traza).toContainText('Fórmula: utilidad bruta - gastos de operación');
    // Formato legible: separador de miles, signo menos y resultado.
    await expect(traza).toContainText('Sustitución: 3,040,000 − 2,522,000 = 518,000');
    await expect(traza).toContainText('Resultado derivado: solo lectura.');

    // Una partida de detalle declara su cuenta fuente y que es editable.
    await page.getByTestId('line-gop:6.1.01').getByRole('button', { name: 'ƒ' }).click();
    await expect(traza).toContainText('Cuentas fuente: 6.1.01');
    await expect(traza).toContainText('se guarda en el registro de captura');
  });

  test('sin comparativo oculta el año anterior en la tabla y la exportación de resultados', async ({ page }) => {
    await openModule(page, 'resultados');
    await page.getByLabel('Mostrar comparativo').check();
    await expect(page.getByRole('link', { name: 'Exportar PDF' }))
      .toHaveAttribute('href', /comparative=true/);
    await page.getByLabel('Mostrar comparativo').uncheck();
    await expect(page.getByTestId('line-ventas_netas').locator('td')).toHaveCount(3);
    await expect(page.getByRole('link', { name: 'Exportar PDF' }))
      .toHaveAttribute('href', /comparative=false/);
  });

  test('T27 · el ISR es calculado, coincide con la referencia y no es editable',
    async ({ page }) => {
      await openModule(page, 'resultados');

      await expect(kpi(page, 'kpi-isr')).toHaveText('69,500.00');
      await expect(page.getByTestId('line-isr').getByRole('textbox')).toHaveCount(0);
      await page.getByTestId('line-isr').getByRole('button', { name: 'ƒ' }).click();
      await expect(page.getByTestId('trace'))
        .toContainText('Calculado automáticamente; no editable.');
      await page.getByText('Detalle del impuesto sobre la renta', { exact: true }).click();
      await expect(page.getByText('Referencia original 69,500.00')).toBeVisible();
      await expect(page.getByText('diferencia 0.00')).toBeVisible();
    });

  test('T11 · el balance cuadra y calcula las utilidades retenidas de cierre',
    async ({ page }) => {
      await openModule(page, 'balance');

      await expect(importe(page, 'activos_totales')).toHaveText('7,793,750.00');
      await expect(importe(page, 'patrimonio')).toHaveText('3,501,750.00');
      await expect(importe(page, 'retenidas_cierre')).toHaveText('2,101,750.00');
      await expect(importe(page, 'pasivo_patrimonio')).toHaveText('7,793,750.00');
      await expect(page.getByText('Activos igualan pasivos más capital.')).toBeVisible();
      await expect(page.getByRole('article', { name: 'Balance general', exact: true }))
        .toContainText('comparativo con 2024');
      const estadoRetenido = page.getByRole('article', { name: 'Estado de utilidades retenidas' });
      await expect(estadoRetenido.getByLabel('Importe de Saldo inicial de utilidades retenidas'))
        .toHaveValue('1,976,250.00');
      await expect(estadoRetenido.getByTestId('line-utilidad_neta_cierre')).toContainText('208,500.00');
      await expect(estadoRetenido.getByTestId('line-dividendos_cierre')).toContainText('83,000.00');
      await expect(estadoRetenido.getByTestId('line-ret_final')).toContainText('2,101,750.00');

      // La conciliación de retenidas compara contra el cierre del año anterior.
      const retenidas = page.locator('.alert', { hasText: 'Conciliación de utilidades retenidas' });
      await expect(retenidas).toContainText('Esperado 1,976,250.00');
      await expect(retenidas).toContainText('registrado 1,976,250.00');
      await expect(retenidas).toContainText('diferencia 0.00');

      // Fórmula desplegable con separador de miles y resultado.
      await page.getByTestId('line-activos_totales').getByRole('button', { name: 'ƒ' }).click();
      await expect(page.getByTestId('trace')).toContainText(
        'Sustitución: 3,204,750 + 4,123,000 + 466,000 = 7,793,750');
    });

  test('T13 · el flujo de efectivo concilia con Caja y bancos y muestra el FCL',
    async ({ page }) => {
      await openModule(page, 'flujo');

      await expect(importe(page, 'flujo_operacion')).toHaveText('194,500.00');
      await expect(importe(page, 'caja_final_registrada')).toHaveText('337,750.00');
      await expect(importe(page, 'fcl')).toHaveText('(669,500.00)');
      await expect(importe(page, 'cambio_caja')).toHaveText('(99,500.00)');
      await expect(importe(page, 'conciliacion')).toHaveText('0.00');
      await expect(page.getByText('El flujo concilia exactamente con Caja y bancos.'))
        .toBeVisible();

      // Fórmulas desplegables: miles, signos negativos y resultado.
      await page.getByTestId('line-flujo_operacion').getByRole('button', { name: 'ƒ' }).click();
      await expect(page.getByTestId('trace')).toContainText(
        'Sustitución: 208,500 + 426,000 + −440,000 = 194,500');
      await page.getByTestId('line-op_wc:1.1.10').getByRole('button', { name: 'ƒ' }).click();
      await expect(page.getByTestId('trace')).toContainText(
        'Sustitución: −(−40,000 − −32,000) = 8,000');
      const row = page.getByTestId('line-flujo_operacion');
      await expect(row.locator('td')).toHaveCount(3);
      await page.getByLabel('Mostrar comparativo').check();
      await expect(row.locator('td').nth(1)).toHaveText('734,250.00');
      await expect(importe(page, 'flujo_operacion')).toHaveText('194,500.00');
      const taxChange = page.getByTestId('line-op_wc:2.1.03.01');
      await expect(taxChange).toContainText('Variación de Impuesto sobre la renta por pagar');
      await expect(taxChange.locator('td').nth(1)).toHaveText('15,000.00');
      await expect(importe(page, 'op_wc:2.1.03.01')).toHaveText('(22,000.00)');
      await page.getByLabel('Mostrar comparativo').uncheck();
      await expect(importe(page, 'caja_inicial')).toHaveText('437,250.00');
    });

  test('T12 · el flujo de 2024 reproduce las cifras del enunciado', async ({ page }) => {
    await openModule(page, 'flujo');
    await page.selectOption('#periodo', '2024');

    await expect(importe(page, 'flujo_operacion')).toHaveText('734,250.00');
    await expect(importe(page, 'caja_final_registrada')).toHaveText('437,250.00');
    await expect(importe(page, 'fcl')).toHaveText('227,250.00');
    await expect(importe(page, 'conciliacion')).toHaveText('0.00');
  });
});

test.describe('edición directa de partidas', () => {
  test('la captura registra una operación sin efectivo y recalcula el flujo', async ({ page, sandbox }) => {
    await openModule(page, 'captura');
    await useScenario(page, sandbox.name);
    const movements = page.locator('.card', { has: page.getByRole('heading', {
      name: 'Movimientos complementarios de flujo de efectivo',
    }) });
    await movements.getByPlaceholder('Código de cuenta').fill('1.2.13');
    await movements.getByPlaceholder('Importe con signo de efectivo').fill('-630000');
    await movements.getByLabel('Sin efectivo').check();
    await movements.getByRole('button', { name: 'Registrar', exact: true }).click();
    await expect(movements.getByRole('cell', { name: 'compra · Sin efectivo' })).toBeVisible();
    await goModule(page, 'Flujo de efectivo');
    await expect(importe(page, 'flujo_inversion')).toHaveText('(145,000.00)');
    await expect(importe(page, 'conciliacion')).toHaveText('630,000.00');
    await expect(page.getByText('Resultados provisionales', { exact: true }).first()).toBeVisible();
  });

  test('T26 · editar una partida del estado de resultados actualiza la captura',
    async ({ page, sandbox }) => {
      await openModule(page, 'resultados');
      await useScenario(page, sandbox.name);
      await expect(importe(page, 'uaii')).toHaveText('518,000.00');

      const partida = page.getByLabel('Importe de Sueldos administrativos', { exact: true });
      await expect(partida).toHaveValue('566,000.00');
      await typeInCell(partida, '600000');

      await expect(page.getByTestId('save-state')).toContainText('Guardado');
      await expect(importe(page, 'uaii')).toHaveText('484,000.00');   // 518,000 - 34,000
      await expect(importe(page, 'uai')).toHaveText('244,000.00');
      await expect(importe(page, 'isr')).toHaveText('61,000.00');
      await expect(importe(page, 'utilidad_neta')).toHaveText('183,000.00');

      // El mismo dato aparece en la captura: no se duplica el registro.
      await goModule(page, 'Captura de datos');
      await expect(cell(page, 'Debe', 'Sueldos administrativos')).toHaveValue('600,000.00');

      // Y sobrevive a la recarga del navegador (que vuelve al caso base).
      await page.reload();
      await useScenario(page, sandbox.name);
      await goModule(page, 'Captura de datos');
      await expect(cell(page, 'Debe', 'Sueldos administrativos')).toHaveValue('600,000.00');
    });

  test('editar una partida del balance recalcula el patrimonio de cierre',
    async ({ page, sandbox }) => {
      await openModule(page, 'balance');
      await useScenario(page, sandbox.name);
      await expect(importe(page, 'activos_totales')).toHaveText('7,793,750.00');

      const terrenos = page.getByLabel('Importe de Terrenos', { exact: true });
      await expect(terrenos).toHaveValue('650,000.00');
      await typeInCell(terrenos, '700000');

      await expect(importe(page, 'activos_totales')).toHaveText('7,843,750.00');
      await expect(page.getByText('Descuadre: los resultados se muestran como provisionales.'))
        .toBeVisible();
      await expect(importe(page, 'retenidas_cierre')).toHaveText('2,101,750.00');
    });
});
