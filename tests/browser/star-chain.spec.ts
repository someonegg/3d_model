import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { repoRoot } from "../../tools/runtime.mjs";

test("星链伸缩杖展示状态、打印文件与下载", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/?model=star-chain-fdm&variant=closed");
  await expect(page.locator("#status")).toBeEmpty({ timeout: 60000 });
  await expect(page.locator("canvas")).toBeVisible();
  await expect(page.locator("#variants")).toHaveValue("closed");
  await page.selectOption("#variants", "straight");
  await expect(page.locator("#status")).toBeEmpty({ timeout: 60000 });
  await page.selectOption("#variants", "extended");
  await expect(page.locator("#status")).toBeEmpty({ timeout: 60000 });
  await page.selectOption("#variants", "all-parts");
  await expect(page.locator("#status")).toBeEmpty({ timeout: 60000 });
  const href = await page
    .getByRole("link", { name: "下载当前模型" })
    .getAttribute("href");
  const response = await page.request.get(href!);
  expect(response.ok()).toBeTruthy();
  expect(
    (await response.body()).equals(
      await readFile(
        path.join(repoRoot, "build/models/star-chain-fdm/all-parts.stl"),
      ),
    ),
  ).toBeTruthy();
  await page.goto("/view.html?model=star-chain-fdm");
  await expect(page.locator("#markdown")).toContainText("双轴底座");
  await expect(page.locator("#markdown")).toContainText("双槽滑板");
  await expect(page.locator("#markdown")).toContainText("双弹臂圆帽");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  expect(errors).toEqual([]);
});
