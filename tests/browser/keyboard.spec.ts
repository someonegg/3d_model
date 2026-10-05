import { test, expect } from "@playwright/test";

for (const model of ["keyboard-fidget-fdm", "fidget-button-fdm"])
  test(`${model} 四件下载与五步装配`, async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.goto(`/?model=${model}`);
    await expect(page.locator("#status")).toBeEmpty();
    await expect(page.locator("#variants option")).toHaveCount(5);
    await expect(page.locator("#variants")).toContainText("弹片");
    for (const part of ["shell", "base", "keycap", "cartridge"]) {
      const response = await page.request.get(`/models/${model}/${part}.stl`);
      expect(response.ok(), part).toBeTruthy();
      expect((await response.body()).length).toBeGreaterThan(100);
    }
    await page.goto(`/?model=${model}&mode=assembly`);
    await expect(page.locator("#assembly-panel")).toBeVisible();
    for (const title of [
      "放入按帽",
      "弹片落座",
      "插入底盖",
      "旋转锁定",
      "检查回弹",
    ]) {
      await expect(page.locator("#assembly-title")).toContainText(title);
      if (title !== "检查回弹") await page.locator("#assembly-next").click();
    }
    await page.locator("#assembly-play").click();
    await expect(page.locator("#assembly-play")).toHaveText("暂停");
    expect(errors).toEqual([]);
  });
