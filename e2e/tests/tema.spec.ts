import { devices, type Page } from '@playwright/test';
import { expect, goModule, openModule, test, typeInCell, useScenario } from './fixtures';

const FIRST = 'Cada cifra cuenta una historia. Empieza por leerla.';
const LAST = 'Respira, revisa y sigue. Aprender finanzas lleva práctica.';
const SECOND = 'Un presupuesto claro te ayuda a decidir con calma.';

async function freezePhraseClock(page: Page) {
  const start = Date.UTC(2026, 10, 30, 12);
  await page.clock.install({ time: start });
  await page.clock.pauseAt(start + 60_000);
}

test('la mirada sigue al puntero y el rastro respeta la navegación, el texto y las celdas', async ({ page }, info) => {
  await openModule(page, 'inicio');
  await page.screenshot({ path: info.outputPath('inicio-escritorio.png') });

  const pupils = page.locator('.mascot-pupils');
  const trail = page.locator('.petal-trail span');
  await page.mouse.move(4, 4);
  await expect(trail).toHaveCount(4);
  await expect(page.locator('.petal-trail .trail-spark')).toHaveCount(2);
  await expect(pupils).not.toHaveAttribute('transform', /translate\(0(?:\.0+)? 0(?:\.0+)?\)/);
  await expect.poll(() => pupils.getAttribute('transform').then((value) => {
    const [x, y] = value!.slice(10, -1).split(' ').map(Number);
    return Math.hypot(x, y);
  })).toBeLessThan(3.11);

  await page.dispatchEvent('body', 'pointerout', { relatedTarget: null });
  await expect(pupils).toHaveAttribute('transform', 'translate(0.000 0.000)');
  await expect(trail).toHaveCount(0);

  const heading = page.locator('h1');
  await heading.hover();
  await expect(trail).toHaveCount(0);
  const selectedText = await heading.evaluate((element) => {
    const range = document.createRange();
    range.selectNodeContents(element);
    const selection = window.getSelection()!;
    selection.addRange(range);
    return selection.toString();
  });
  expect(selectedText).toContain('Caso base Altamira');
  await page.mouse.move(4, 4);
  await expect(trail).toHaveCount(0);
  await page.evaluate(() => window.getSelection()?.removeAllRanges());

  await goModule(page, 'Estado de resultados');
  await expect(page.locator('.nav a[aria-current="page"] .nav-blossom')).toBeVisible();
  const input = page.getByLabel('Importe de Sueldos administrativos', { exact: true });
  await input.hover();
  await expect(trail).toHaveCount(0);
  await input.click();
  await input.press('ControlOrMeta+a');
  await expect.poll(() => input.evaluate((field: HTMLInputElement) => field.selectionStart)).toBe(0);
  await input.press('Tab');
  await expect(page.getByTestId('line-gop:6.1.01').getByRole('button', { name: 'ƒ' })).toBeFocused();

  const tools = page.getByRole('link', { name: 'Validación, escenarios y auditoría' });
  await tools.press('Enter');
  await expect(tools).toHaveAttribute('aria-current', 'page');
  await expect(trail).toHaveCount(0);
});

test('la mascota cambia sus 30 frases con teclado, conserva la esquina y recuerda si está oculta', async ({ page }) => {
  await freezePhraseClock(page);
  await openModule(page, 'inicio');
  const card = page.locator('.mascot-card');
  const phrase = page.locator('#mascot-phrase');
  const next = page.getByRole('button', { name: 'Siguiente frase' });
  const bubble = (await page.locator('.mascot-copy').boundingBox())!;
  const avatar = (await next.boundingBox())!;
  expect(bubble.y + bubble.height).toBeLessThan(avatar.y);
  await page.locator('main').evaluate((main) => { main.scrollTop = main.scrollHeight; });
  await expect.poll(() => page.locator('main').evaluate((main) => main.scrollTop)).toBeGreaterThan(0);
  expect(await next.boundingBox()).toEqual(avatar);
  await next.focus();

  const seen = new Set<string>();
  for (let index = 0; index < 30; index++) {
    seen.add((await phrase.innerText()).trim());
    if (index === 29) await expect(phrase).toHaveText(LAST);
    await next.press('Space');
  }
  expect(seen.size).toBe(30);
  await expect(phrase).toHaveText(FIRST);

  const right = (await card.boundingBox())!.x;
  await page.getByRole('button', { name: 'Mover mascota a la izquierda' }).press('Enter');
  expect((await card.boundingBox())!.x).toBeLessThan(right);

  await page.getByRole('button', { name: 'Ocultar mascota' }).press('Enter');
  await expect(page.getByRole('complementary', { name: 'Mascota financiera' })).toHaveCount(0);
  await page.reload();
  const show = page.getByRole('button', { name: 'Mostrar mascota' });
  await expect(show).toHaveAttribute('aria-expanded', 'false');
  await show.press('Enter');
  await expect(page.getByRole('button', { name: 'Mover mascota a la derecha' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Ocultar mascota' })).toBeFocused();
});

test('el globo avanza cada siete segundos, reinicia con el teclado y se pausa al escribir o al abrir un diálogo', async ({ page }) => {
  await freezePhraseClock(page);
  await openModule(page, 'resultados');
  const phrase = page.locator('#mascot-phrase');
  const input = page.getByLabel('Importe de Sueldos administrativos', { exact: true });
  await expect(phrase).toHaveAttribute('aria-live', 'off');
  await page.clock.fastForward(6_999);
  await expect(phrase).toHaveText(FIRST);
  await page.clock.fastForward(1);
  await expect(phrase).toHaveText(SECOND);
  await expect(page.locator('.mascot-announcement')).toBeEmpty();

  await page.clock.fastForward(6_500);
  await page.getByRole('button', { name: 'Siguiente frase' }).press('Enter');
  const third = 'Registrar a tiempo es un hábito que rinde.';
  await expect(phrase).toHaveText(third);
  await page.clock.fastForward(6_999);
  await expect(phrase).toHaveText(third);
  await input.focus();
  await page.clock.fastForward(7_000);
  await expect(phrase).toHaveText(third);
  await input.blur();

  await page.evaluate(() => {
    const dialog = document.createElement('dialog');
    dialog.id = 'dialogo-prueba';
    document.querySelector('main')!.append(dialog);
    dialog.showModal();
  });
  await page.clock.fastForward(7_000);
  await expect(phrase).toHaveText(third);
  await page.evaluate(() => document.querySelector<HTMLDialogElement>('#dialogo-prueba')!.close());

  await page.evaluate(() => {
    Object.defineProperty(document, 'visibilityState', { configurable: true, value: 'hidden' });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await page.clock.fastForward(14_000);
  await expect(phrase).toHaveText(third);
  await page.evaluate(() => {
    Object.defineProperty(document, 'visibilityState', { configurable: true, value: 'visible' });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await page.clock.fastForward(7_000);
  await expect(phrase).toHaveText('Una conciliación a la vez también es progreso.');
  await expect(page.locator('.mascot-announcement')).toHaveText(third);
});

test('el martillo rosa golpea en el punto del clic y deja funcionar el botón', async ({ page }, info) => {
  await openModule(page, 'resultados');
  const formula = page.getByTestId('line-ventas_netas').getByRole('button', { name: 'ƒ' });
  const impact = page.locator('.click-impact');
  const hold = await page.addStyleTag({ content: `
    .click-hammer { animation-delay: -160ms; animation-play-state: paused; }
    .click-spark { animation-delay: -45ms; animation-play-state: paused; }
  ` });
  const expectStrikeAt = async (x: number, y: number) => {
    const face = impact.last().locator('.hammer-face');
    const hit = await face.evaluate((element) => {
      const svg = element as SVGRectElement;
      const box = svg.getBBox();
      return new DOMPoint(box.x + box.width / 2, box.y + box.height + 1)
        .matrixTransform(svg.getScreenCTM()!).toJSON();
    });
    expect(Math.abs(hit.x - x)).toBeLessThan(1);
    expect(Math.abs(hit.y - y)).toBeLessThan(1);
  };
  await formula.scrollIntoViewIfNeeded();
  const point = (await formula.boundingBox())!;
  const x = point.x + point.width / 2;
  const y = point.y + point.height / 2;
  await page.mouse.click(x, y);
  await expect(page.getByTestId('trace')).toBeVisible();
  await expect(impact.locator('.click-hammer')).toHaveCSS('animation-name', 'hammer-swing');
  await expect(impact.locator('.click-spark')).toHaveCount(7);
  await expectStrikeAt(x, y);
  await page.screenshot({ path: info.outputPath('martillo-rosa.png') });

  const right = page.viewportSize()!.width - 6;
  await page.mouse.click(right, 6);
  await expect(impact.last()).toHaveClass(/impact-flip-x.*impact-flip-y/);
  await expectStrikeAt(right, 6);
  await hold.evaluate((style) => style.remove());
  await expect(impact).toHaveCount(0);
  await formula.press('Enter');
  await expect(page.getByTestId('trace')).toHaveCount(0);
  await expect(impact).toHaveCount(0);
  await page.mouse.click(x, y, { button: 'right' });
  await expect(impact).toHaveCount(0);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await formula.click();
  await expect(page.getByTestId('trace')).toBeVisible();
  await expect(impact).toHaveCount(0);
});

test('el pétalo de guardado se muestra con la confirmación y se omite en movimiento reducido', async ({ page, sandbox }) => {
  await openModule(page, 'resultados');
  await useScenario(page, sandbox.name);
  const input = page.getByLabel('Importe de Sueldos administrativos', { exact: true });
  await expect(input).toHaveValue('566,000.00');
  await typeInCell(input, '600000');
  const confirmation = page.getByTestId('save-state');
  await expect(confirmation).toContainText('Guardado');
  await expect(confirmation.locator('.save-petal')).toHaveCSS('animation-name', 'saved-petal');
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await expect(confirmation.locator('.save-petal')).toBeHidden();
  await expect(page.locator('.mascot-page')).toBeHidden();
  await expect(page.locator('.nav-blossom')).toHaveCSS('animation-name', 'none');
  await page.mouse.move(4, 4);
  await expect(page.locator('.petal-trail span')).toHaveCount(0);
  await expect(page.locator('.mascot-pupils')).toHaveAttribute('transform', 'translate(0 0)');
});

test.describe('interfaz táctil', () => {
  const { defaultBrowserType: _browser, ...mobile } = devices['iPhone 13'];
  test.use(mobile);

  test('el comparativo se lee y se desplaza sin que la mascota tape controles ni diálogos', async ({ page }, info) => {
    await freezePhraseClock(page);
    await openModule(page, 'balance');
    const dock = page.getByRole('complementary', { name: 'Mascota financiera' });
    const main = page.locator('main');
    const table = page.getByRole('article', { name: 'Balance general', exact: true });
    await expect(page.locator('#periodo')).toHaveValue('2025');
    await expect(page.locator('#comparativo')).toHaveValue('2024');
    await expect(table.getByTestId('line-activos_totales').locator('.num')).toHaveText([
      '6,985,250.00', '7,793,750.00',
    ]);
    expect(await table.locator('.statement-table').evaluate((element) =>
      element.scrollWidth <= element.clientWidth + 1)).toBe(true);
    await expect(dock).toHaveCSS('position', 'fixed');
    await expect(dock).toHaveCSS('background-color', 'rgba(0, 0, 0, 0)');
    const avatar = page.getByRole('button', { name: 'Siguiente frase' });
    const avatarPosition = await avatar.boundingBox();
    const bubble = page.locator('.mascot-copy');
    const bubblePosition = (await bubble.boundingBox())!;
    expect(bubblePosition.x + bubblePosition.width).toBeLessThan(avatarPosition!.x);
    expect(await bubble.evaluate((element) => {
      const box = element.getBoundingClientRect();
      return !document.elementFromPoint(box.left + 16, box.top + box.height / 2)?.closest('.mascot-dock');
    })).toBe(true);
    await page.evaluate(({ x, y }) => {
      const button = document.createElement('button');
      button.id = 'control-debajo-del-globo';
      button.style.cssText = `position:fixed;left:${x - 9}px;top:${y - 9}px;width:18px;height:18px`;
      button.addEventListener('click', () => {
        button.dataset.clicked = String(Number(button.dataset.clicked ?? 0) + 1);
      });
      document.querySelector('main')!.append(button);
    }, { x: bubblePosition.x + 16, y: bubblePosition.y + bubblePosition.height / 2 });
    const underneath = page.locator('#control-debajo-del-globo');
    await underneath.tap();
    await expect(underneath).toHaveAttribute('data-clicked', '1');
    await underneath.evaluate((element) => element.remove());
    await page.screenshot({ path: info.outputPath('balance-movil.png') });

    await avatar.tap();
    await expect(page.locator('#mascot-phrase')).toContainText('Un presupuesto claro');
    await expect(page.locator('.mascot-pupils')).toHaveAttribute('transform', 'translate(0 0)');
    await expect(page.locator('.petal-trail span')).toHaveCount(0);
    await expect(page.locator('.click-impact')).toHaveCount(0);

    const retained = page.getByRole('article', { name: 'Estado de utilidades retenidas' });
    await retained.scrollIntoViewIfNeeded();
    await expect.poll(() => main.evaluate((element) => element.scrollTop)).toBeGreaterThan(0);
    expect(await avatar.boundingBox()).toEqual(avatarPosition);
    await retained.getByTestId('line-ret_final').getByRole('button', { name: 'ƒ' }).tap();
    await expect(retained.getByTestId('trace')).toContainText('2,101,750.00');

    await goModule(page, 'Catálogo de cuentas');
    await page.clock.fastForward(250);
    await page.getByRole('button', { name: 'Editar', exact: true }).first().tap();
    const dialog = page.getByRole('dialog');
    await expect(dialog).toBeVisible();
    await expect(dock).toBeHidden();
    await dialog.getByRole('button', { name: 'Cerrar', exact: true }).tap();
    await expect(dialog).toHaveCount(0);
  });

  test('un importe largo y negativo conserva sus dígitos y el desplazamiento queda dentro de la tabla', async ({ page }) => {
    await page.route(/\/api\/analysis\/\d+\?target=2025/, async (route) => {
      const response = await route.fetch();
      const result = await response.json();
      const total = result.statements.balance.find((line: { key: string }) => line.key === 'activos_totales');
      total.amount = '-1234567890123456.78';
      await route.fulfill({ response, json: result });
    });
    await openModule(page, 'balance');
    const table = page.getByRole('article', { name: 'Balance general', exact: true });
    const scroll = table.locator('.statement-table');
    const row = table.getByTestId('line-activos_totales');
    const amount = row.getByTestId('line-amount');
    await expect(amount).toHaveText('(1,234,567,890,123,456.78)');
    expect(await amount.evaluate((element) => {
      const range = document.createRange();
      range.selectNodeContents(element);
      const textBounds = range.getBoundingClientRect();
      const cellBounds = element.getBoundingClientRect();
      return textBounds.left >= cellBounds.left && textBounds.right <= cellBounds.right;
    })).toBe(true);
    expect(await page.locator('main').evaluate((element) => element.scrollWidth - element.clientWidth))
      .toBeLessThanOrEqual(1);
    await row.getByRole('button', { name: 'ƒ' }).tap();
    await expect.poll(() => scroll.evaluate((element) => element.scrollLeft)).toBeGreaterThan(0);
    await expect(table.getByTestId('trace')).toBeVisible();
  });
});
