import { expect, openModule, test, useScenario } from './fixtures';

test.beforeEach(async ({ page, sandbox }) => {
  await openModule(page, 'captura');
  await useScenario(page, sandbox.name);
  await page.getByRole('button', { name: '+ Agregar cuenta', exact: true }).click();
  await page.getByRole('button', { name: 'Crear cuenta nueva', exact: true }).click();
});

test('el formulario limita etiquetas y flujo al elegir depreciacion', async ({ page }) => {
  const picker = page.locator('.picker');
  await picker.getByRole('combobox', { name: 'Tipo de cuenta', exact: true }).selectOption('6');
  await picker.getByRole('combobox', { name: 'Grupo', exact: true }).selectOption('6.1');
  await picker.getByRole('combobox', { name: 'Cuenta principal', exact: true }).selectOption('6.1.01');
  await expect(picker.getByTestId('account-code-preview')).toHaveText(/^6\.1\.01\.\d{2}$/);
  await picker.locator('summary').filter({ hasText: 'Ajustar' }).click();
  const tags = picker.getByRole('listbox', { name: 'Etiquetas financieras' });
  await expect(tags).toBeEnabled();
  await expect(tags.locator('option[value="inventario"]')).toHaveCount(0);
  await expect(tags.locator('option[value="caja"]')).toHaveCount(0);
  await tags.selectOption(['depreciacion_amortizacion']);
  const flow = picker.getByRole('combobox', { name: 'Tratamiento de flujo', exact: true });
  await expect(flow).toHaveValue('ajuste_no_monetario');
  await expect(flow.locator('option[value="financiamiento"]')).toHaveCount(0);
  // Los tratamientos que contradicen la etiqueta siguen visibles, pero deshabilitados.
  await expect(flow.locator('option[value="utilidad_neta"]')).toHaveAttribute('disabled', '');
});

test('se puede escribir el codigo completo de la cuenta directamente', async ({ page }) => {
  const picker = page.locator('.picker');
  const direct = picker.getByRole('textbox', { name: 'Código completo de la cuenta', exact: true });
  await direct.fill('6.1.01.7');
  await direct.blur();
  await expect(direct).toHaveValue('6.1.01.07');
  await expect(picker.getByTestId('account-code-preview')).toHaveText('6.1.01.07');
  await expect(picker.getByRole('combobox', { name: 'Cuenta principal', exact: true })).toHaveValue('6.1.01');
  // El tipo solo admite 1–6: un 7 inicial se ignora y se conserva el código anterior.
  await direct.fill('7.9');
  await expect(direct).toHaveValue('6.1.01.07');
});

test('un codigo historico reservado queda bloqueado en formulario y PostgreSQL',
  async ({ page, request, sandbox }, testInfo) => {
    const picker = page.locator('.picker');
    await picker.getByRole('combobox', { name: 'Tipo de cuenta', exact: true }).selectOption('1');
    await picker.getByRole('combobox', { name: 'Grupo', exact: true }).selectOption('1.2');
    await picker.getByRole('combobox', { name: 'Cuenta principal', exact: true }).selectOption('1.2.11');
    await expect(picker.getByTestId('account-code-preview')).toHaveText(/^1\.2\.11\.\d{2}$/);
    await picker.getByRole('textbox', { name: 'Segmento 4: Subcuenta nueva', exact: true }).fill('06');
    await picker.getByRole('textbox', { name: 'Nombre de la cuenta', exact: true }).fill('Codigo reservado');
    await expect(picker.getByText('Codigo reservado', { exact: true })).toBeVisible();
    await expect(picker.getByRole('button', { name: /Crear y agregar/ })).toBeDisabled();
    const balances = `/api/periods/${sandbox.periods[2025]}/balances`;
    const before = (await (await request.get(balances)).json()).rows;
    const rejected = await request.post('/api/accounts', { data: {
      code: '1.2.11.06', name: 'Codigo reservado', add_to_period_id: sandbox.periods[2025],
    } });
    expect(rejected.status()).toBe(422);
    expect(await rejected.text()).toContain('reservado');
    expect((await (await request.get(balances)).json()).rows).toEqual(before);
    await picker.screenshot({ path: testInfo.outputPath('codigo-reservado.png') });
  });

test('PostgreSQL conserva fichas y saldos al rechazar etiquetas incompatibles',
  async ({ request, sandbox }) => {
    const endpoint = '/api/accounts?query=2.1.01&include_inactive=true';
    const before = (await (await request.get(endpoint)).json()).accounts;
    const parent = before.find((a: { code: string }) => a.code === '2.1.01');
    const balances = `/api/periods/${sandbox.periods[2025]}/balances`;
    const rowsBefore = (await (await request.get(balances)).json()).rows;
    const rejected = await request.post('/api/accounts', { data: {
      code: '2.1.01.98', name: 'Etiqueta incorrecta', tags: ['inventario'],
      cashflow_bucket: 'operacion', convert_parent_to_general: true,
      add_to_period_id: sandbox.periods[2025],
    } });
    expect(rejected.status()).toBe(422);
    const edit = await request.patch(`/api/accounts/${parent.id}`, { data: { tags: ['inventario'] } });
    expect(edit.status()).toBe(422);
    expect((await (await request.get(endpoint)).json()).accounts).toEqual(before);
    expect((await (await request.get(balances)).json()).rows).toEqual(rowsBefore);
  });

test('una respuesta tardia de metadatos conserva el escenario elegido', async ({ page, sandbox }) => {
  let release!: () => void;
  const ready = new Promise<void>((resolve) => { release = resolve; });
  await page.route('**/api/meta', async (route) => {
    const response = await route.fetch();
    await ready;
    await route.fulfill({ response });
  });
  try {
    await page.reload();
    await expect(page.locator('#escenario option').filter({ hasText: sandbox.name })).toHaveCount(1);
    await useScenario(page, sandbox.name);
    const metadata = page.waitForResponse('**/api/meta');
    release();
    await metadata;
    await page.evaluate(() => new Promise<void>((resolve) => {
      requestAnimationFrame(() => requestAnimationFrame(() => resolve()));
    }));
    await expect(page.getByTestId('row-1.1.01.03')).toBeVisible();
    await expect(page.locator('#escenario')).toHaveValue(String(sandbox.id));
  } finally {
    release();
    await page.unroute('**/api/meta');
  }
});
