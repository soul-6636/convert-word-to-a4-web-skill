#!/usr/bin/env node

import fs from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';


function parseArgs(argv) {
  const args = {
    selector: '[data-print="page"]',
    output: 'output/a4-check',
    tolerance: 2,
    timeout: 30000,
  };
  for (let index = 0; index < argv.length; index += 1) {
    const token = argv[index];
    if (!token.startsWith('--')) throw new Error(`Unexpected argument: ${token}`);
    const key = token.slice(2);
    if (key === 'help') {
      args.help = true;
      continue;
    }
    const value = argv[index + 1];
    if (value === undefined || value.startsWith('--')) throw new Error(`Missing value for ${token}`);
    index += 1;
    if (key === 'expected-pages') args.expectedPages = Number(value);
    else if (key === 'tolerance') args.tolerance = Number(value);
    else if (key === 'timeout') args.timeout = Number(value);
    else if (key === 'url' || key === 'selector' || key === 'output' || key === 'pdf') args[key] = value;
    else throw new Error(`Unknown argument: ${token}`);
  }
  return args;
}


function printHelp() {
  process.stdout.write(`Usage:
  node check_a4_pages.mjs --url <url> [options]

Options:
  --selector <css>          Page selector (default: [data-print="page"])
  --expected-pages <count>  Expected DOM and PDF page count
  --output <directory>      Report and screenshot directory
  --pdf <path>              PDF path (default: <output>/document.pdf)
  --tolerance <pixels>      Size/overflow tolerance (default: 2)
  --timeout <ms>            Navigation timeout (default: 30000)
`);
}


function loadChromium() {
  const requireFromCwd = createRequire(path.join(process.cwd(), 'package.json'));
  const attempts = [];
  for (const packageName of ['playwright', '@playwright/test']) {
    try {
      const module = requireFromCwd(packageName);
      if (module.chromium) return { chromium: module.chromium, requireFromCwd };
    } catch (error) {
      attempts.push(`${packageName}: ${error.message}`);
    }
  }
  throw new Error(`Playwright is not available from ${process.cwd()}. Install it in the target project.\n${attempts.join('\n')}`);
}


async function countPdfPages(pdfBuffer, requireFromCwd) {
  const modulePath = requireFromCwd.resolve('pdfjs-dist/legacy/build/pdf.mjs');
  const pdfjs = await import(pathToFileURL(modulePath).href);
  const loadingTask = pdfjs.getDocument({ data: new Uint8Array(pdfBuffer) });
  try {
    const document = await loadingTask.promise;
    const count = document.numPages;
    return count;
  } finally {
    await loadingTask.destroy();
  }
}


async function main() {
  let args;
  try {
    args = parseArgs(process.argv.slice(2));
  } catch (error) {
    process.stderr.write(`${error.message}\n`);
    printHelp();
    return 2;
  }
  if (args.help) {
    printHelp();
    return 0;
  }
  if (!args.url) {
    process.stderr.write('--url is required\n');
    printHelp();
    return 2;
  }
  if (args.expectedPages !== undefined && (!Number.isInteger(args.expectedPages) || args.expectedPages < 1)) {
    process.stderr.write('--expected-pages must be a positive integer\n');
    return 2;
  }
  const outputDir = path.resolve(args.output);
  const pdfPath = path.resolve(args.pdf || path.join(outputDir, 'document.pdf'));
  await fs.mkdir(outputDir, { recursive: true });

  let browser;
  try {
    const { chromium, requireFromCwd } = loadChromium();
    browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({ viewport: { width: 1440, height: 1200 }, deviceScaleFactor: 1 });
    const page = await context.newPage();
    const browserErrors = [];
    page.on('console', (message) => {
      if (message.type() === 'error') browserErrors.push(`console: ${message.text()}`);
    });
    page.on('pageerror', (error) => browserErrors.push(`pageerror: ${error.message}`));
    await page.goto(args.url, { waitUntil: 'networkidle', timeout: args.timeout });
    await page.evaluate(async () => {
      if (document.fonts?.ready) await document.fonts.ready;
    });
    const locator = page.locator(args.selector);
    const domPageCount = await locator.count();
    const pages = [];
    const issues = [];
    const pxPerMm = 96 / 25.4;

    if (domPageCount === 0) issues.push(`No pages matched ${args.selector}`);
    if (args.expectedPages !== undefined && domPageCount !== args.expectedPages) {
      issues.push(`DOM page count ${domPageCount} does not match expected ${args.expectedPages}`);
    }

    for (let index = 0; index < domPageCount; index += 1) {
      const item = locator.nth(index);
      const metrics = await item.evaluate((element) => {
        const style = getComputedStyle(element);
        const rect = element.getBoundingClientRect();
        return {
          dataPage: element.getAttribute('data-page') || element.getAttribute('data-page-number'),
          className: element.className,
          rect: { width: rect.width, height: rect.height, top: rect.top, left: rect.left },
          css: {
            width: style.width,
            height: style.height,
            minHeight: style.minHeight,
            paddingTop: style.paddingTop,
            paddingRight: style.paddingRight,
            paddingBottom: style.paddingBottom,
            paddingLeft: style.paddingLeft,
            overflowX: style.overflowX,
            overflowY: style.overflowY,
          },
          client: { width: element.clientWidth, height: element.clientHeight },
          scroll: { width: element.scrollWidth, height: element.scrollHeight },
        };
      });
      const cssWidth = Number.parseFloat(metrics.css.width) || metrics.client.width;
      const cssHeight = Number.parseFloat(metrics.css.height) || metrics.client.height;
      const orientation = cssWidth > cssHeight ? 'landscape' : 'portrait';
      const expectedWidth = (orientation === 'landscape' ? 297 : 210) * pxPerMm;
      const expectedHeight = (orientation === 'landscape' ? 210 : 297) * pxPerMm;
      const overflowX = metrics.scroll.width - metrics.client.width;
      const overflowY = metrics.scroll.height - metrics.client.height;
      const pageIssues = [];
      if (Math.abs(cssWidth - expectedWidth) > args.tolerance) {
        pageIssues.push(`width ${cssWidth.toFixed(2)}px is not A4 ${expectedWidth.toFixed(2)}px`);
      }
      if (Math.abs(cssHeight - expectedHeight) > args.tolerance) {
        pageIssues.push(`height ${cssHeight.toFixed(2)}px is not A4 ${expectedHeight.toFixed(2)}px`);
      }
      if (overflowX > args.tolerance) pageIssues.push(`horizontal overflow ${overflowX}px`);
      if (overflowY > args.tolerance) pageIssues.push(`vertical overflow ${overflowY}px`);
      const screenshot = path.join(outputDir, `page-${String(index + 1).padStart(3, '0')}.png`);
      await item.screenshot({ path: screenshot });
      pages.push({
        index: index + 1,
        orientation,
        screenshot,
        metrics,
        overflow: { x: overflowX, y: overflowY },
        issues: pageIssues,
      });
      for (const issue of pageIssues) issues.push(`Page ${index + 1}: ${issue}`);
    }

    await page.emulateMedia({ media: 'print' });
    const pdfBuffer = await page.pdf({
      path: pdfPath,
      printBackground: true,
      preferCSSPageSize: true,
      format: 'A4',
      margin: { top: 0, right: 0, bottom: 0, left: 0 },
    });
    let pdfPageCount = null;
    try {
      pdfPageCount = await countPdfPages(pdfBuffer, requireFromCwd);
    } catch (error) {
      issues.push(`Unable to count PDF pages with pdfjs-dist: ${error.message}`);
    }
    if (args.expectedPages !== undefined && pdfPageCount !== null && pdfPageCount !== args.expectedPages) {
      issues.push(`PDF page count ${pdfPageCount} does not match expected ${args.expectedPages}`);
    }
    if (pdfPageCount !== null && domPageCount !== pdfPageCount) {
      issues.push(`DOM page count ${domPageCount} does not match PDF page count ${pdfPageCount}`);
    }
    issues.push(...browserErrors);
    const report = {
      url: args.url,
      selector: args.selector,
      generatedAt: new Date().toISOString(),
      domPageCount,
      pdfPageCount,
      pdfPath,
      expectedPages: args.expectedPages ?? null,
      pages,
      browserErrors,
      ok: issues.length === 0,
      issues,
    };
    const reportPath = path.join(outputDir, 'report.json');
    await fs.writeFile(reportPath, `${JSON.stringify(report, null, 2)}\n`, 'utf8');
    process.stdout.write(`${report.ok ? 'PASS' : 'FAIL'} ${domPageCount} DOM pages`);
    if (pdfPageCount !== null) process.stdout.write(`, ${pdfPageCount} PDF pages`);
    process.stdout.write(`\nReport: ${reportPath}\nPDF: ${pdfPath}\n`);
    if (issues.length) process.stdout.write(`${issues.map((issue) => `- ${issue}`).join('\n')}\n`);
    return report.ok ? 0 : 1;
  } catch (error) {
    process.stderr.write(`${error.stack || error.message}\n`);
    return 1;
  } finally {
    if (browser) await browser.close();
  }
}


process.exitCode = await main();
