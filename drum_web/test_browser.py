from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import threading
server=ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'],timeout=10000)
 page=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,accept_downloads=True)
 page.set_default_timeout(8000)
 page.goto(f'http://127.0.0.1:{server.server_port}')
 page.locator('#files').set_input_files('fixtures/44100.wav')
 page.wait_for_function("document.querySelector('#zones').options.length===1")
 page.locator('#undo').click();page.wait_for_function("document.querySelector('#zones').options.length===0")
 page.locator('#redo').click();page.wait_for_function("document.querySelector('#zones').options.length===1")
 with page.expect_download() as d: page.locator('#export').click()
 print('PASS Chromium mobile viewport: import, undo, redo, export',d.value.suggested_filename)
 b.close()
server.shutdown()
