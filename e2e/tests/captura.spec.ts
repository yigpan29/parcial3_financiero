import {
  cell, check, expect, goModule, kpi, openModule, pasteRange, removeAccount, test,
  typeInCell, useScenario,
} from './fixtures';

/**
 * Módulo 1 — Captura de datos (RF-03, RF-01A).
 * Cubre T03, T04, T19, T23, T24, T25, T29 y T30 desde la interfaz.
 * Todo ocurre en un escenario duplicado: el caso base no se altera.
 */

test.beforeEach(async ({ page, sandbox }) => {
  await openModule(page, 'captura');
  await useScenario(page, sandbox.name);
  await expect(kpi(page, 'kpi-cuentas')).toHaveText('50');
});

test('la balanza 2025 carga 50 cuentas y cuadra en 20,116,250', async ({ page }) => {
  await expect(kpi(page, 'kpi-debe')).toHaveText('20,116,250.00');
  await expect(kpi(page, 'kpi-haber')).toHaveText('20,116,250.00');
  await expect(kpi(page, 'kpi-diferencia')).toHaveText('0.00');
  await expect(check(page, 'balanza')).toHaveAttribute('data-status', 'ok');

  await expect(page.getByTestId('row-1.2.01')).toContainText('Terrenos');
  await expect(cell(page, 'Debe', 'Terrenos')).toHaveValue('650,000.00');
});

test('una edición válida se guarda sola, descuadra con alerta y persiste al recargar',
  async ({ page, sandbox }) => {
    await typeInCell(cell(page, 'Debe', 'Caja y bancos'), '300000');

    await expect(page.getByTestId('save-state')).toContainText('Guardado');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('(37,750.00)');
    await expect(check(page, 'balanza')).toHaveAttribute('data-status', 'error');
    await expect(page.getByText('Balanza descuadrada')).toBeVisible();

    // T30: el borrador descuadrado se guarda igual y sobrevive a la recarga.
    // Al recargar, la aplicación vuelve al caso base: se reelige el escenario.
    await page.reload();
    await useScenario(page, sandbox.name);
    await expect(cell(page, 'Debe', 'Caja y bancos'))
      .toHaveValue('300,000.00');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('(37,750.00)');

    // El descuadre se propaga a los demás módulos como resultado provisional.
    await goModule(page, 'Balance general');
    await expect(page.getByText('Resultados provisionales', { exact: true })).toBeVisible();

    await goModule(page, 'Captura de datos');
    await typeInCell(cell(page, 'Debe', 'Caja y bancos'), '337750');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('0.00');
    await expect(check(page, 'balanza')).toHaveAttribute('data-status', 'ok');
  });

test('un valor no numérico se marca junto a la celda y no se guarda',
  async ({ page, sandbox }) => {
  const celda = cell(page, 'Debe', 'Terrenos');
  await typeInCell(celda, 'mil pesos');

  await expect(page.getByText('El valor debe ser numérico. Se conserva lo escrito.'))
    .toBeVisible();
  await expect(celda).toHaveValue('mil pesos');          // se conserva para reintentar
  await expect(kpi(page, 'kpi-diferencia')).toHaveText('0.00');

  await page.reload();
  await useScenario(page, sandbox.name);
  await expect(cell(page, 'Debe', 'Terrenos')).toHaveValue('650,000.00');
});

test('pegar un rango desde Excel mapeado por código guarda el lote completo',
  async ({ page, request, sandbox }) => {
    // Saldos del período en la base de datos antes de pegar.
    const periodId = sandbox.periods[2025];
    type Row = { code: string; debit: string; credit: string };
    const balances = async (): Promise<Map<string, Row>> => {
      const body = await (await request.get(`/api/periods/${periodId}/balances`)).json();
      return new Map((body.rows as Row[]).map((row) => [row.code, row]));
    };
    const before = await balances();
    expect(Number(before.get('1.1.07')?.debit)).toBe(72000);
    expect(Number(before.get('6.1.11')?.debit)).toBe(104000);

    await pasteRange(
      cell(page, 'Debe', 'Gastos pagados por anticipado'),
      '1.1.07\t80000\t0\n6.1.11\t120000\t0',
    );

    // Persistencia real: se consulta la base de datos hasta que el lote aparece
    // guardado (espera por condición, no por tiempo). No se depende del mensaje
    // "Guardado", que es transitorio (dura 2.5 s) y puede desaparecer antes de
    // que termine el recálculo de la pantalla.
    await expect.poll(async () => {
      const rows = await balances();
      return [Number(rows.get('1.1.07')?.debit), Number(rows.get('6.1.11')?.debit)];
    }, { message: 'el lote pegado no llegó a la base de datos' }).toEqual([80000, 120000]);

    // El pegado no tocó ninguna otra cuenta ni creó o quitó filas.
    const after = await balances();
    expect([...after.keys()].sort()).toEqual([...before.keys()].sort());
    for (const [code, row] of before) {
      if (code === '1.1.07' || code === '6.1.11') continue;
      expect(after.get(code), `la cuenta ${code} cambió al pegar`).toEqual(row);
    }
    expect(Number(after.get('1.1.07')?.credit)).toBe(0);
    expect(Number(after.get('6.1.11')?.credit)).toBe(0);

    // El Debe capturado aumenta 24,000. El gasto adicional de 16,000 reduce
    // el ISR calculado en 4,000, de modo que la diferencia efectiva es 20,000.
    const comparison = await (await request.get(`/api/periods/${periodId}/balances`)).json();
    expect(comparison.totals.diferencia).toBe('24000');
    expect(comparison.effective_totals.diferencia).toBe('20000');
    await expect(cell(page, 'Debe', 'Gastos pagados por anticipado'))
      .toHaveValue('80,000.00');
    await expect(cell(page, 'Debe', 'Mantenimiento')).toHaveValue('120,000.00');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('20,000.00');

    // Los valores sobreviven a la recarga de la página.
    await page.reload();
    await useScenario(page, sandbox.name);
    await expect(cell(page, 'Debe', 'Gastos pagados por anticipado'))
      .toHaveValue('80,000.00');
    await expect(cell(page, 'Debe', 'Mantenimiento')).toHaveValue('120,000.00');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('20,000.00');
  });

test('T19 · si una fila del rango es inválida no se guarda ninguna', async ({ page }) => {
  const mensajes: string[] = [];
  page.on('dialog', (dialog) => {
    mensajes.push(dialog.message());
    void dialog.dismiss();
  });

  await pasteRange(
    cell(page, 'Debe', 'Gastos pagados por anticipado'),
    '1.1.07\t80000\t0\n6.1.11\tabc\t0',
  );

  await expect.poll(() => mensajes.length, { timeout: 10_000 }).toBeGreaterThan(0);
  expect(mensajes[0]).toContain('No se guardó ninguna fila del rango pegado');
  expect(mensajes[0]).toContain('6.1.11');

  await expect(cell(page, 'Debe', 'Gastos pagados por anticipado'))
    .toHaveValue('72,000.00');
  await expect(cell(page, 'Debe', 'Mantenimiento')).toHaveValue('104,000.00');
  await expect(kpi(page, 'kpi-diferencia')).toHaveText('0.00');
});

test('el ISR aparece como calculado y no se puede editar ni quitar', async ({ page }) => {
  const fila = page.getByTestId('row-6.4.04');
  await expect(fila).toContainText('Calculado');
  await expect(fila.getByRole('textbox')).toHaveCount(0);
  await expect(cell(page, 'Debe', 'Impuesto sobre la renta del periodo')).toHaveCount(0);
  await expect(fila).toContainText('69,500.00');
});

test('T29 · quitar una fila pide confirmación y recalcula', async ({ page }) => {
  page.once('dialog', (dialog) => {
    expect(dialog.message()).toContain('Quitar la cuenta 1.2.05');
    void dialog.dismiss();                               // primero se cancela
  });
  await page.getByTestId('row-1.2.05').getByRole('button', { name: 'Quitar' }).click();
  await expect(kpi(page, 'kpi-cuentas')).toHaveText('50');

  page.once('dialog', (dialog) => { void dialog.accept(); });
  await page.getByTestId('row-1.2.05').getByRole('button', { name: 'Quitar' }).click();

  await expect(kpi(page, 'kpi-cuentas')).toHaveText('49');
  await expect(page.getByTestId('row-1.2.05')).toHaveCount(0);
  await expect(kpi(page, 'kpi-diferencia')).toHaveText('(600,000.00)');
  await expect(check(page, 'balanza')).toHaveAttribute('data-status', 'error');
});

test('T23 y T25 · agregar una cuenta del catálogo, sin duplicar ni inventar saldo',
  async ({ page }) => {
    await page.getByRole('button', { name: '+ Agregar cuenta' }).click();
    const buscador = page.locator('.picker');
    await buscador.getByPlaceholder('Buscar por código, nombre original o nombre de Altamira').fill('1.1.01.01');

    const resultado = buscador.locator('.result-row', { hasText: '1.1.01.01' });
    await expect(resultado).toContainText('Caja general');
    // Es una cuenta del Excel original que el caso no usa, pero el mapeo v3 ya
    // define su rubro y su tratamiento de flujo: no se vuelve a pedir.
    await expect(resultado).toContainText('Disponible');
    await resultado.getByRole('checkbox').check();
    await buscador.getByRole('button', { name: /Agregar 1 al período/ }).click();

    await expect(kpi(page, 'kpi-cuentas')).toHaveText('51');
    await expect(cell(page, 'Debe', 'Caja general')).toHaveValue('0.00');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('0.00');

    // T25: la misma cuenta ya no se puede volver a agregar.
    await buscador.getByPlaceholder('Buscar por código, nombre original o nombre de Altamira').fill('1.1.01.01');
    const repetida = buscador.locator('.result-row', { hasText: '1.1.01.01' });
    await expect(repetida).toContainText('Ya agregada');
    await expect(repetida.getByRole('checkbox')).toBeDisabled();
  });

test('T24 - crear una cuenta guiada con cuatro segmentos y nombre',
  async ({ page, request, sandbox }) => {
    await page.getByRole('button', { name: '+ Agregar cuenta' }).click();
    const picker = page.locator('.picker');
    await picker.getByRole('button', { name: 'Crear cuenta nueva' }).click();

    await picker.getByRole('combobox', { name: 'Tipo de cuenta', exact: true }).selectOption('6');
    await picker.getByRole('combobox', { name: 'Grupo', exact: true }).selectOption('6.1');
    await picker.getByRole('combobox', { name: 'Cuenta principal', exact: true }).selectOption('6.1.01');
    const suggested = await request.get('/api/accounts/suggest?prefix=6.1.01');
    const nuevoCodigo = (await suggested.json()).suggested_code as string;
    await expect(picker.getByTestId('account-code-preview')).toHaveText(nuevoCodigo);
    // A la vista solo el número de la subcuenta; el código completo se escribe
    // en su propio campo, que refleja el que se está armando.
    await expect(picker.getByRole('textbox', { name: /^Segmento/ })).toHaveCount(1);
    await expect(picker.getByRole('textbox', { name: 'Código completo de la cuenta', exact: true })).toHaveValue(nuevoCodigo);
    await expect(picker.getByText('Ubicación automática')).toBeVisible();
    await expect(picker.locator('.account-breadcrumb')).toContainText('Gastos administrativos');
    await picker.getByRole('checkbox', { name: /Permitir subcuentas en 6.1.01/ }).check();

    await picker.getByPlaceholder('Nombre de la cuenta').fill('Capacitación del personal');
    await picker.getByRole('button', { name: 'Crear y agregar al período' }).click();

    await expect(kpi(page, 'kpi-cuentas')).toHaveText('51');
    const fila = page.getByTestId(`row-${nuevoCodigo}`);
    await expect(fila).toContainText('Capacitación del personal');
    await expect(fila).toContainText('Gastos de operación');
    await expect(fila).toContainText('Válida');

    // La cuenta nueva participa en los cálculos: es un gasto de operación.
    await typeInCell(cell(page, 'Debe', 'Capacitación del personal'), '40000');
    await goModule(page, 'Estado de resultados');
    await expect(kpi(page, 'kpi-uaii')).toHaveText('478,000.00');  // 518,000 - 40,000

    await removeAccount(request, sandbox.periods[2025], nuevoCodigo);
    const parentRows = await request.get('/api/accounts?query=6.1.01');
    const parent = (await parentRows.json()).accounts.find((a: { code: string }) => a.code === '6.1.01');
    await request.patch(`/api/accounts/${parent.id}`, {
      data: { allows_children: false, balance_scope: null },
    });
  });
