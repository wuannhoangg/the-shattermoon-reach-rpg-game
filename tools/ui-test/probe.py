"""Thử nhanh: python tools/ui-test/probe.py <profile> <WxH> <css-file|-> <out.png> [js-to-run-before-shot]"""
import sys, importlib.util, pathlib
here = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("run", here / "run.py"); run = importlib.util.module_from_spec(spec); spec.loader.exec_module(run)
from playwright.sync_api import sync_playwright
profile, size, cssf, out = sys.argv[1:5]
w, h = map(int, size.split("x"))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=run.chromium_executable(p))
    opts = {"viewport": {"width": w, "height": h}}
    if profile.startswith("phone"): opts.update({"has_touch": True, "is_mobile": True})
    ctx = b.new_context(**opts); pg = ctx.new_page()
    pg.goto("http://localhost:8100/", wait_until="domcontentloaded", timeout=90000)
    run.click_new_and_enter_world(pg)
    pg.wait_for_function("() => { const c=document.querySelector('#world'); if(!c) return false; const x=c.getContext('2d'); const d=x.getImageData(0,0,Math.min(c.width,200),Math.min(c.height,200)).data; const s=new Set(); for(let i=0;i<d.length;i+=40) s.add(d[i]>>4); return s.size>8 }", timeout=60000)
    pg.evaluate("() => { const o=document.querySelector('#overlay.open,#overlay.show,#overlay[style*=flex]'); const b=[...document.querySelectorAll('#overlay button')].find(x=>/^Không$/.test(x.textContent.trim())); if(b) b.click(); }")
    pg.wait_for_timeout(800)
    if cssf != "-": pg.add_style_tag(content=open(cssf, encoding="utf8").read())
    if len(sys.argv) > 5: pg.evaluate(sys.argv[5])
    pg.wait_for_timeout(1500)
    pg.screenshot(path=out)
    print(pg.evaluate("""() => ['#nav','#nav-extra','#location','#hero-hud','#party-hud','aside','aside>section'].flatMap(s=>[...document.querySelectorAll(s)].map(e=>{const r=e.getBoundingClientRect();return s+' '+[r.x,r.y,r.width,r.height].map(Math.round).join(',')+' '+(e.id||e.className||'')})).join('\\n')"""))
    b.close()
