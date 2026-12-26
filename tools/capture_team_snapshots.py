"""采集各成员负责板块的最终网站快照。

运行前先启动完整版：python -m backend.app
首次使用需安装 playwright 和可用的 Edge/Chrome。
"""

from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "团队分工" / "网站快照"
EDGE = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:4173")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    with sync_playwright() as playwright:
        executable = str(EDGE) if EDGE.exists() else None
        browser = playwright.chromium.launch(executable_path=executable, headless=True, args=["--disable-gpu"])
        context = browser.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        page = context.new_page()
        page.set_default_timeout(20000)
        page.on("pageerror", lambda error: errors.append(str(error)))

        page.goto(f"{base}/#diagnosis", wait_until="networkidle")
        page.wait_for_function("document.querySelector('#network-status')?.textContent.includes('已连接')")
        page.screenshot(path=str(OUT_DIR / "01_智能诊断工作台.png"))

        page.locator("[data-suggest]").first.click()
        page.wait_for_selector(".diagnosis-answer")
        page.wait_for_timeout(250)
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=str(OUT_DIR / "02_主机故障诊断结果.png"), full_page=True)

        page.locator(".diagnosis-toolbar [data-action='new-conversation']").click()
        page.wait_for_selector("#welcome-card:not(.hidden)")
        page.locator(".diagnosis-toolbar [data-action='history-conversations']").click()
        page.wait_for_selector(".history-list")
        page.screenshot(path=str(OUT_DIR / "03_历史对话管理.png"))

        page.goto(f"{base}/#knowledge", wait_until="networkidle")
        page.wait_for_selector(".knowledge-table tbody tr")
        page.screenshot(path=str(OUT_DIR / "04_故障知识库.png"))

        page.goto(f"{base}/#graph", wait_until="networkidle")
        page.wait_for_selector(".graph-svg-wrap svg")
        page.screenshot(path=str(OUT_DIR / "05_知识图谱_主机滑油.png"))
        page.select_option("#graph-entry-select", "KB-200010")
        page.wait_for_function("document.querySelector('.graph-panel-head strong')?.textContent.includes('发电机定子绕组绝缘降低')")
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT_DIR / "06_知识图谱_电气绝缘.png"))

        page.goto(f"{base}/#monitoring", wait_until="networkidle")
        page.wait_for_selector(".equipment-card")
        page.screenshot(path=str(OUT_DIR / "07_设备监测.png"))

        page.goto(f"{base}/#reports", wait_until="networkidle")
        page.wait_for_selector(".report-status-select")
        page.screenshot(path=str(OUT_DIR / "08_诊断报告.png"))

        page.goto(f"{base}/#sources", wait_until="networkidle")
        page.wait_for_selector(".source-table")
        page.screenshot(path=str(OUT_DIR / "09_数据源管理.png"))

        page.goto(f"{base}/#settings", wait_until="networkidle")
        page.wait_for_selector("#retriever-select")
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT_DIR / "10_系统设置.png"))
        browser.close()
    if errors:
        raise RuntimeError("页面脚本错误: " + "; ".join(errors))
    for path in sorted(OUT_DIR.glob("*.png")):
        print(f"{path.name}\t{path.stat().st_size}")


if __name__ == "__main__":
    main()
