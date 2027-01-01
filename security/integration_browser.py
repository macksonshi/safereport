"""Browser integration using synthetic model responses, never real testimony."""
import os
import pathlib
import sys
import threading
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"advanced"))
from server import Server

class FixtureModel:
    def infer(self,text):
        if "FAIL" in text:
            raise RuntimeError()
        findings=[]
        for value,label in [("Zuri Kito","PER"),("Monday","DATE"),("Kivu Clinic","ORG")]:
            start=text.find(value)
            if start>=0:
                findings.append(dict(start=start,end=start+len(value),label=label,score=.9))
        return {"findings":findings,"inference_ms":1}

def main():
    with Server(0,FixtureModel()) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
                context=browser.new_context(service_workers="block")
                external=[]
                def route(r):
                    if not r.request.url.startswith(server.origin+"/"):
                        external.append(r.request.url);r.abort()
                    else:r.continue_()
                context.route("**/*",route)
                page=context.new_page()
                errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                page.goto(server.origin)
                expect(page.locator("#modelStatus")).to_contain_text("available")
                for mode in ("standard","advanced","hybrid"):
                    page.locator("#engine").select_option(mode)
                    page.locator("#report").fill("Zuri Kito spoke.")
                    page.locator("#review").click()
                    expect(page.locator("#directCount")).to_have_text("0" if mode=="standard" else "1")
                    if mode!="standard":expect(page.locator("#output")).to_have_value("[NAME] spoke.")
                    # Allow decisions if baseline finds any contextual risk.
                    for select in page.locator("#context select").all():select.select_option("keep")
                    page.locator("#recheck").click()
                    expect(page.locator("#confirmExport")).to_be_enabled()
                    page.locator("#confirmExport").check()
                    expect(page.locator("#download")).to_be_enabled()
                    page.locator("#output").fill("Zuri Kito.")
                    expect(page.locator("#download")).to_be_disabled()
                    if mode!="standard":
                        page.locator("#recheck").click()
                        expect(page.locator("#exportRisk")).to_contain_text("direct identifiers: 1")
                        page.locator("#output").fill("FAIL")
                        page.locator("#recheck").click()
                        expect(page.locator("#exportRisk")).to_contain_text("Analysis failed")
                        expect(page.locator("#download")).to_be_disabled()
                page.locator("#engine").select_option("hybrid")
                page.locator("#report").fill("Kivu Clinic on Monday.")
                page.locator("#review").click()
                expect(page.locator("#contextCount")).not_to_have_text("—")
                expect(page.locator("#download")).to_be_disabled()
                assert page.locator("#context").inner_text().find("Date")>=0
                page.reload()
                expect(page.locator("#report")).to_have_value("")
                assert page.evaluate("async()=>[localStorage.length,sessionStorage.length,(await indexedDB.databases()).length,document.cookie]")==[0,0,0,""]
                assert not external,external
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown();thread.join()
    print("Browser integration passed (synthetic model; monitored application requests only).")

if __name__=="__main__":main()
