import { expect, kpi, openModule, test, useScenario } from './fixtures';

test('crea grupo, cuenta principal y subcuenta con significado y rubro explicito',
  async ({ page, request, sandbox }, testInfo) => {
    await openModule(page, 'captura');
    await useScenario(page, sandbox.name);
    await expect(kpi(page, 'kpi-cuentas')).toHaveText('50');
    await page.getByRole('button', { name: '+ Agregar cuenta', exact: true }).click();
    const picker = page.locator('.picker');
    await picker.getByRole('button', { name: 'Crear cuenta nueva', exact: true }).click();
    await picker.getByText('Crear grupo o cuenta principal', { exact: true }).click();
    const suffix = Date.now().toString(36);
    const groupName = `Grupo de prueba ${suffix}`;
    const parentName = `Principal de prueba ${suffix}`;
    const accountName = `Subcuenta de prueba ${suffix}`;
    const groupCode = (await (await request.get('/api/accounts/suggest?prefix=1')).json()).suggested_code as string;
    let parentCode = '';
    let accountCode = '';

    try {
      await picker.getByRole('combobox', { name: 'Nivel del nuevo grupo', exact: true }).selectOption('2');
      await picker.getByRole('combobox', { name: 'Padre del nuevo grupo', exact: true }).selectOption('1');
      await expect(picker.getByRole('textbox', { name: 'Código del nuevo grupo', exact: true })).toHaveValue(groupCode);
      await picker.getByRole('textbox', { name: 'Nombre y significado del grupo', exact: true }).fill(groupName);
      await picker.getByRole('button', { name: 'Crear grupo', exact: true }).click();
      await expect(picker.getByRole('combobox', { name: 'Grupo', exact: true })).toHaveValue(groupCode);

      parentCode = (await (await request.get(`/api/accounts/suggest?prefix=${groupCode}`)).json()).suggested_code as string;
      await picker.getByRole('combobox', { name: 'Nivel del nuevo grupo', exact: true }).selectOption('3');
      await picker.getByRole('combobox', { name: 'Padre del nuevo grupo', exact: true }).selectOption(groupCode);
      await expect(picker.getByRole('textbox', { name: 'Código del nuevo grupo', exact: true })).toHaveValue(parentCode);
      await picker.getByRole('textbox', { name: 'Nombre y significado del grupo', exact: true }).fill(parentName);
      await picker.getByRole('button', { name: 'Crear grupo', exact: true }).click();
      await expect(picker.getByRole('combobox', { name: 'Cuenta principal', exact: true })).toHaveValue(parentCode);

      accountCode = (await (await request.get(`/api/accounts/suggest?prefix=${parentCode}`)).json()).suggested_code as string;
      await expect(picker.getByTestId('account-code-preview')).toHaveText(accountCode);
      await picker.getByRole('textbox', { name: 'Nombre de la cuenta', exact: true }).fill(accountName);
      await expect(picker.getByTestId('bucket-choice')).toBeVisible();
      await expect(picker.getByRole('button', { name: 'Crear y agregar al período', exact: true })).toBeDisabled();
      await picker.getByTestId('bucket-choice').selectOption('activo_corriente');
      await expect(picker.getByRole('button', { name: 'Crear y agregar al período', exact: true })).toBeDisabled();
      await picker.getByRole('combobox', { name: 'Elegir flujo de la cuenta', exact: true }).selectOption('operacion');
      await expect(picker.getByRole('button', { name: 'Crear y agregar al período', exact: true })).toBeEnabled();
      // El grupo y la cuenta principal recién creados quedan elegidos en los desplegables.
      await expect(picker.getByRole('combobox', { name: 'Grupo', exact: true }).locator('option:checked')).toContainText(groupName);
      await expect(picker.getByRole('combobox', { name: 'Cuenta principal', exact: true }).locator('option:checked')).toContainText(parentName);
      await picker.locator('.account-guide').scrollIntoViewIfNeeded();
      await page.screenshot({ path: testInfo.outputPath('creacion-guiada.png'), fullPage: false });
      await picker.getByRole('button', { name: 'Crear y agregar al período', exact: true }).click();
      await expect(page.getByTestId(`row-${accountCode}`)).toContainText(accountName);
      await expect(kpi(page, 'kpi-cuentas')).toHaveText('51');
      await expect(kpi(page, 'kpi-diferencia')).toHaveText('0.00');
      const rows = (await (await request.get(`/api/accounts?query=${groupCode}`)).json()).accounts;
      const created = rows.find((a: { code: string }) => a.code === accountCode);
      expect(created.parent_code).toBe(parentCode);
      expect(created.report_bucket).toBe('activo_corriente');
      expect(created.mapping_confirmed).toBe(true);
    } finally {
      if (accountCode) {
        await request.delete(`/api/periods/${sandbox.periods[2025]}/balances/${accountCode}`);
      }
      const rows = (await (await request.get(`/api/accounts?query=${groupCode}`)).json()).accounts as {
        id: number; code: string; name: string;
      }[];
      for (const name of [accountName, parentName, groupName]) {
        const created = rows.find((a) => a.name === name);
        if (created) await request.delete(`/api/accounts/${created.id}`);
      }
    }
  });
