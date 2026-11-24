import {
  cell, check, expect, goModule, kpi, openModule, test, typeInCell, useScenario,
} from './fixtures';

/**
 * RF-10, RF-11, RF-12 y sección 8 del PRD: escenarios aislados, bitácora de
 * auditoría, bloqueo de la validación con descuadres y restablecimiento desde
 * los seeds. Cubre T20 y T32 desde la interfaz.
 */

test('T20 · duplicar el escenario aísla los cambios y deja intacto el caso base',
  async ({ page }) => {
    const nombre = `e2e ui ${Date.now().toString(36)}`;

    await openModule(page, 'captura');
    page.once('dialog', (dialog) => {
      expect(dialog.type()).toBe('prompt');
      void dialog.accept(nombre);
    });
    await page.getByRole('button', { name: 'Duplicar escenario' }).click();

    await expect(page.getByText(`Escenario "${nombre}" creado`)).toBeVisible();
    await expect(page.locator('#escenario')).toHaveValue(/\d+/);
    await expect(kpi(page, 'kpi-cuentas')).toHaveText('50');

    // Se edita en la copia.
    await typeInCell(cell(page, 'Debe', 'Caja y bancos'), '100000');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('(237,750.00)');

    // El caso base sigue igual.
    await useScenario(page, 'Caso base Altamira (base)');
    await expect(cell(page, 'Debe', 'Caja y bancos')).toHaveValue('337,750.00');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('0.00');
    await expect(check(page, 'balanza')).toHaveAttribute('data-status', 'ok');

    // Y la copia conserva su propio dato.
    await useScenario(page, nombre);
    await expect(cell(page, 'Debe', 'Caja y bancos')).toHaveValue('100,000.00');

    // Limpieza desde la interfaz: el escenario duplicado se elimina.
    await goModule(page, 'Validación, escenarios y auditoría');
    const tarjeta = page.locator('.card', {
      has: page.getByRole('heading', { name: 'Escenarios', exact: true }),
    });
    const fila = tarjeta.locator('tr', { hasText: nombre });
    page.once('dialog', (dialog) => { void dialog.accept(); });
    await fila.getByRole('button', { name: 'Eliminar' }).click();
    await expect(page.getByText('Escenario eliminado.')).toBeVisible();
    await expect(tarjeta.locator('tr', { hasText: nombre })).toHaveCount(0);
  });

test('RF-11 · la bitácora registra el cambio con su valor anterior y nuevo',
  async ({ page, sandbox }) => {
    await openModule(page, 'captura');
    await useScenario(page, sandbox.name);
    await typeInCell(cell(page, 'Debe', 'Caja y bancos'), '300000');
    await expect(page.getByTestId('save-state')).toContainText('Guardado');

    await goModule(page, 'Validación, escenarios y auditoría');
    const bitacora = page.locator('.card', { hasText: 'Bitácora de auditoría' });
    const registro = bitacora.locator('tr', { hasText: 'edicion de celda debit en 1.1.10' })
      .first();
    await expect(registro).toContainText('balances');
    await expect(registro).toContainText('editar');
    await expect(registro).toContainText('337750.00 → 300000.00');
  });

test('RF-12 · un período descuadrado no se puede marcar como validado',
  async ({ page, request, sandbox }) => {
    await openModule(page, 'herramientas');
    await useScenario(page, sandbox.name);

    const boton = page.getByRole('button', { name: 'Marcar período como validado' });
    await expect(boton).toBeEnabled();
    await boton.click();
    await expect(page.getByText(/Período 2025 marcado como validado/)).toBeVisible();

    // Se descuadra la balanza por la API y la interfaz vuelve a bloquear.
    await request.put(`/api/periods/${sandbox.periods[2025]}/balances`, {
      data: { rows: [{ code: '1.2.01', debit: '700000', credit: '0' }] },
    });
    await page.reload();
    await useScenario(page, sandbox.name);

    await expect(check(page, 'balanza')).toHaveAttribute('data-status', 'error');
    await expect(page.getByRole('button', { name: 'Marcar período como validado' }))
      .toBeDisabled();
  });

test('T32 · restablecer los datos originales pide confirmación y recarga el caso',
  async ({ page }) => {
    await openModule(page, 'captura');
    await expect(page.locator('#escenario')).toContainText('Caso base Altamira');

    // Se ensucia el caso base a propósito.
    await typeInCell(cell(page, 'Debe', 'Terrenos'), '700000');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('50,000.00');

    // Primero se cancela: no debe cambiar nada.
    page.once('dialog', (dialog) => {
      expect(dialog.message()).toContain('Restablecer los datos originales');
      void dialog.dismiss();
    });
    await page.getByRole('button', { name: 'Restablecer datos originales' }).click();
    await expect(cell(page, 'Debe', 'Terrenos')).toHaveValue('700,000.00');

    // Ahora se confirma.
    page.once('dialog', (dialog) => { void dialog.accept(); });
    await page.getByRole('button', { name: 'Restablecer datos originales' }).click();

    await expect(page.getByText('Caso base restablecido desde los seeds originales.'))
      .toBeVisible();
    await expect(cell(page, 'Debe', 'Terrenos')).toHaveValue('650,000.00');
    await expect(kpi(page, 'kpi-debe')).toHaveText('20,116,250.00');
    await expect(kpi(page, 'kpi-diferencia')).toHaveText('0.00');
    await expect(check(page, 'balanza')).toHaveAttribute('data-status', 'ok');
  });

test('el catálogo completo está disponible y marca el mapeo pendiente', async ({ page }) => {
  await openModule(page, 'catalogo');

  await page.getByPlaceholder('Buscar por código o nombre').fill('1.1.05');
  await expect(page.getByText('Inventario de equipos informáticos')).toBeVisible();

  // Las cuentas del Excel original que el caso no usa quedan señaladas.
  const fila = page.locator('tr', { hasText: 'Inventario de equipos informáticos' });
  await expect(fila).toContainText('Excel original');
  await expect(fila).toContainText('Mapeo pendiente');

  // Un encabezado de grupo no es imputable y no se puede editar como cuenta.
  const grupo = page.locator('tr', { hasText: 'Inventarios y suministros tecnológicos' });
  await expect(grupo).toContainText('No imputable');
  await expect(grupo.getByRole('button', { name: 'Editar' })).toHaveCount(0);
});
