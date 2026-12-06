"""百度识图网页版上传搜索 — 无需代理,国内直连可用.

Usage:
    python baidu_shitu_search.py <image_path> [outdir]

Outputs to outdir (default: ~/shitu_out/):
    result.txt   — 结果页文本(含"图中可能是动漫女孩"/相关商品/相似图片)
    imgs.txt     — 页面所有图片 URL (相似图在 mms*.baidu.com/it/u=...)
    result.png   — 全页截图

之后: 下载 imgs.txt 中的相似图, 用 vision_analyze 逐张对比确认是否同一角色.
注意: 相似图列表第一张往往是原图本身, 对比时跳过.
"""
import sys
import os
import time

from playwright.sync_api import sync_playwright

EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def main():
    if len(sys.argv) < 2:
        print("Usage: python baidu_shitu_search.py <image_path> [outdir]")
        sys.exit(1)
    img = os.path.abspath(sys.argv[1])
    outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.expanduser("~"), "shitu_out")
    os.makedirs(outdir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="msedge",
            headless=True,
            executable_path=EDGE_PATH,
        )
        ctx = browser.new_context(viewport={"width": 1400, "height": 900})
        page = ctx.new_page()
        page.goto("https://graph.baidu.com/pcpage/index?tpl_from=pc", timeout=60000, wait_until="domcontentloaded")
        time.sleep(4)

        file_input = page.query_selector('input[type="file"]')
        if not file_input:
            print("NO_FILE_INPUT")
            browser.close()
            sys.exit(1)
        file_input.set_input_files(img)
        print("UPLOADED")

        time.sleep(18)  # 等识图结果加载

        body = page.inner_text("body")
        with open(os.path.join(outdir, "result.txt"), "w", encoding="utf-8") as f:
            f.write(body)

        imgs = page.eval_on_selector_all(
            "img",
            'els => els.map(e => e.src).filter(s => s && s.startsWith("http"))',
        )
        with open(os.path.join(outdir, "imgs.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(imgs))

        page.screenshot(path=os.path.join(outdir, "result.png"), full_page=True)
        print(f"SAVED to {outdir} | imgs: {len(imgs)}")
        print(body[:2000])
        browser.close()


if __name__ == "__main__":
    main()
