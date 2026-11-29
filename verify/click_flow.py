# -*- coding: utf-8 -*-
"""点一下的验收（真浏览器）：两条都点过才修得住的坑，公式推不出来。

C1 队列最后一项：n 项队列，点 n+1 下必须把第 n 项显示出来，第 n+2 下才收起。
   （4.32.9 及以前 `next > len - 1` 直接收起，最后一项永远看不到）
C2 飞行中落地：连点 5 下起飞（3 秒窗口），过 900ms 起飞保护后点一下必须落地。
   （4.32.9 及以前 onPointerDown / onClick 的 deps 缺 flying / stopFlight，
     闭包读到旧的 false，点了不落地，只会把队列往前推）

自己起静态服务、自己收，不需要先手动 `python -m http.server`。
用法：python verify/click_flow.py        （需要 Playwright + Chromium）
"""
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent

# 把队列文案换成 ITEM-1..n（id 全保留，mergeConfig 里"按 id 补默认项"的规则就不会再插条目）
PATCH_QUEUE = """
() => {
  const key = 'xjj.cfg.v1';
  const cfg = JSON.parse(localStorage.getItem(key));
  const mk = (t) => ({ weight: 1, lines: [{ style: { fontSize: 15 }, modules: [{ type: 'text', text: t }] }] });
  const n = cfg.queue.length;
  cfg.queue = cfg.queue.map((it, i) => ({ id: it.id, title: it.title, pose: it.pose, variants: [mk('ITEM-' + (i + 1) + '/' + n)] }));
  cfg.first = { lines: [{ modules: [{ type: 'text', text: 'FIRST' }] }] };
  cfg.bubbleHoldSec = 30;   // 别让气泡在点击间隔里自己消失
  localStorage.setItem(key, JSON.stringify(cfg));
  return n;
}
"""

BUBBLE_TEXT = "() => { const el = document.querySelector('#xjj-web-root .xjj-bubble'); return el ? el.innerText.replace(/\\s+/g, ' ').trim() : null }"
HIT_CENTER = "el => { const r = el.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height * 0.45 } }"

results = []


def check(ok, label, extra=""):
    results.append((bool(ok), label, extra))
    print(("  ✅ " if ok else "  ❌ ") + label + (("  " + str(extra)) if extra else ""))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_ready(page, url):
    page.goto(url, wait_until="load")
    page.wait_for_selector("#xjj-web-root .xjj-hit", timeout=15000)


def c1_queue(page):
    n = page.evaluate(PATCH_QUEUE)
    page.reload(wait_until="load")
    page.wait_for_selector("#xjj-web-root .xjj-hit", timeout=15000)
    g = page.eval_on_selector("#xjj-web-root .xjj-hit", HIT_CENTER)
    seen = []
    # 2.6 秒一下：躲开"5 下/3 秒起飞"和"深夜连点 3 下打哈欠"两个分支，只测队列本身
    for _ in range(n + 2):
        page.mouse.click(g["x"], g["y"])
        page.wait_for_timeout(2600)
        seen.append(page.evaluate(BUBBLE_TEXT))
    want = ["FIRST"] + [f"ITEM-{i}/{n}" for i in range(1, n + 1)]
    got = [(t or "") for t in seen[: len(want)]]
    check(all(w in g0 for w, g0 in zip(want, got)), f"队列 {n} 项按顺序逐条显示（含最后一项）", got)
    tail = seen[len(want)] or ""
    check("ITEM-" not in tail, "第 n+2 下收起，不再冒队列里的条目", tail[:24])


def c2_land(page):
    g = page.eval_on_selector("#xjj-web-root .xjj-hit", HIT_CENTER)
    for _ in range(5):                     # 3 秒内 5 下 = 起飞
        page.mouse.click(g["x"], g["y"])
        page.wait_for_timeout(80)
    page.wait_for_timeout(400)
    flying = page.evaluate("() => !!document.querySelector('#xjj-web-root .xjj-stage.is-flying')")
    page.wait_for_timeout(700)             # 过 900ms 起飞保护
    at = page.eval_on_selector("#xjj-web-root .xjj-stage", HIT_CENTER)
    page.mouse.click(at["x"], at["y"])
    page.wait_for_timeout(400)
    still = page.evaluate("() => !!document.querySelector('#xjj-web-root .xjj-stage.is-flying')")
    check(flying, "连点 5 下能起飞", flying)
    check(flying and not still, "飞行中点一下能立刻落地", {"起飞": flying, "点后还在飞": still})


def main():
    port = free_port()
    url = f"http://127.0.0.1:{port}/verify/web.html"
    srv = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
        cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(1.2)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="zh-CN")
            errors = []

            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            wait_ready(page, url)
            page.wait_for_timeout(900)
            print("C1 队列最后一项：")
            c1_queue(page)

            page2 = ctx.new_page()
            page2.on("pageerror", lambda e: errors.append(str(e)))
            wait_ready(page2, url)
            page2.wait_for_timeout(900)
            print("C2 飞行中落地：")
            c2_land(page2)

            check(not errors, "页面没有 JS 报错", errors[:2])
            b.close()
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()

    bad = [r for r in results if not r[0]]
    print(json.dumps({"checks": len(results), "failed": len(bad)}, ensure_ascii=False))
    if bad:
        print("❌ " + str(len(bad)) + " 项红了")
        return 1
    print("✅ 全部通过：" + str(len(results)) + " 项（队列最后一项 / 飞行中落地）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
