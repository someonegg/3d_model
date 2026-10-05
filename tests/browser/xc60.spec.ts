import { test, expect } from "@playwright/test";

test("XC60 装配状态、打印排版与参考说明", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/?model=volvo-xc60-2022");
  await expect(page.locator("#variants")).toHaveValue("closed");
  await expect(page.locator("#metrics")).toContainText("展示");
  await expect(page.locator("#metrics")).toContainText(" m");
  await expect(page.locator("#status")).toBeEmpty();
  await expect(page.locator("canvas")).toBeVisible();
  const closed = await page.locator("canvas").screenshot();
  await page.selectOption("#variants", "open");
  await expect(page.locator("#status")).toBeEmpty();
  await expect(
    page.getByRole("link", { name: "下载当前模型" }),
  ).toHaveAttribute("href", /doors-open\.glb/);
  const opened = await page.locator("canvas").screenshot();
  expect(opened.equals(closed)).toBeFalsy();

  await page.goto("/?model=volvo-xc60-2022&variant=fit-coupon");
  await expect(page.locator("#status")).toBeEmpty();
  await expect(page.locator("#variants")).toHaveValue("fit-coupon");
  await expect(page.locator("#metrics")).toContainText("3D 打印");
  await expect(page.locator("#metrics")).toContainText(" mm");
  await page.selectOption("#variants", "plate-white-1");
  await expect(page.locator("#status")).toBeEmpty();
  const report = await page.request.get(
    "/models/volvo-xc60-2022/detail-validation.json",
  );
  expect(report.ok()).toBeFalsy();

  const notes = await page.request.get("/models/volvo-xc60-2022/references.md");
  expect(notes.ok()).toBeTruthy();
  expect(await notes.text()).toContain("Volvo");
  expect(errors).toEqual([]);
});
