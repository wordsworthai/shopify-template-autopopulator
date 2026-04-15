# --- Selenium Grid + driver management --------------------------------
import json, time, urllib.request
from typing import List, Dict, Any, Optional, Tuple, Literal
from enum import Enum

from selenium import webdriver
from selenium.common.exceptions import WebDriverException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import logging
logger = logging.getLogger(__name__)
GRID_BASE = "http://localhost:4444"

class DeviceType(str, Enum):
    DESKTOP = "desktop"
    MOBILE = "mobile"
    TABLET = "tablet"

# Device-specific window sizes
DEVICE_WINDOW_SIZES = {
    DeviceType.DESKTOP: (1440, 900),
    DeviceType.MOBILE: (375, 667),  # iPhone SE size
    DeviceType.TABLET: (768, 1024)  # iPad size
}

def log(*args):
    logger.info("[media-meta]", *args)

def wait_for_grid(base: str = GRID_BASE, timeout: int = 30) -> str:
    """Poll Selenium until ready. Works for both /wd/hub/status and /status."""
    endpoints = [f"{base}/wd/hub/status", f"{base}/status"]
    start = time.time()
    while time.time() - start < timeout:
        for url in endpoints:
            try:
                with urllib.request.urlopen(url, timeout=2) as r:
                    data = json.loads(r.read().decode())
                    ready = (data.get("value") or {}).get("ready")
                    if ready is None:
                        ready = data.get("ready")
                    if ready:
                        return url
            except Exception:
                pass
        time.sleep(0.5)
    raise RuntimeError("Selenium Grid not ready")

class RemoteDriverManager:
    """Keeps a single Remote session alive; recreates if the session dies."""
    def __init__(self, base: str = GRID_BASE, device_type: DeviceType = DeviceType.DESKTOP):
        self.base = base
        self.device_type = device_type
        self.window_size = DEVICE_WINDOW_SIZES[device_type]
        self.driver: Optional[webdriver.Remote] = None

    def _new(self) -> webdriver.Remote:
        status_url = wait_for_grid(self.base)
        remote_url = status_url.rsplit("/status", 1)[0]  # works for /status and /wd/hub/status
        opts = webdriver.ChromeOptions()
        
        # Add device-specific options
        if self.device_type == DeviceType.MOBILE:
            opts.add_argument("--user-agent=Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1")
        elif self.device_type == DeviceType.TABLET:
            opts.add_argument("--user-agent=Mozilla/5.0 (iPad; CPU OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1")
        
        # opts.add_argument("--headless=new")  # enable if you don't need VNC
        d = webdriver.Remote(command_executor=remote_url, options=opts)
        d.set_page_load_timeout(60)
        d.implicitly_wait(2)
        
        # Set window size based on device type
        w, h = self.window_size
        d.set_window_size(w, h)
        
        return d

    def get(self) -> webdriver.Remote:
        if self.driver is None:
            self.driver = self._new()
            return self.driver
        try:
            self.driver.execute_script("return 1")
            return self.driver
        except WebDriverException:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = self._new()
            return self.driver

    def quit(self) -> None:
        if self.driver:
            try:
                self.driver.quit()
            finally:
                self.driver = None


# --- JS helper (single-pass measurement to avoid stale nodes) ---------
JS_MEASURE_IN_SECTION = r"""
const sectionId = arguments[0];
const elementBaseId = arguments[1];
const blockType = arguments[2];  // may be null
const out = [];

const container = document.querySelector(
  `#shopify-section-template--${CSS.escape(sectionId)}`
);
if (!container) {
  return {found: false, reason: "no_container", results: out};
}

// Scroll section into view to trigger lazy load/layout.
container.scrollIntoView({block: "center", inline: "nearest"});

// Build candidates. Cover all variants used by WWAI:
// - exact id match                (#<base>-template--<section>, #<base>)
// - exact data-wwai-element-id    ([data-wwai-element-id='<base>'])
// - exact templated data-id       ([data-wwai-element-id='<base>-template--<section>'])
// - block-key data-id prefix      ([data-wwai-element-id^='<base>-'])
const q = [
  `[id='${CSS.escape(elementBaseId)}-template--${CSS.escape(sectionId)}']`,
  `[id='${CSS.escape(elementBaseId)}']`,
  `[data-wwai-element-id='${CSS.escape(elementBaseId)}']`,
  `[data-wwai-element-id='${CSS.escape(elementBaseId)}-template--${CSS.escape(sectionId)}']`,
  `[data-wwai-element-id^='${CSS.escape(elementBaseId)}-']`,
].join(", ");

let nodes = Array.from(container.querySelectorAll(q));
if (blockType) {
  nodes = nodes.filter(n => n.getAttribute("data-wwai-block-type") === blockType);
}
if (!nodes.length) {
  return {found: false, reason: "no_nodes", results: out};
}

function rect(el) {
  const r = el.getBoundingClientRect();
  return {
    x: Math.round(r.left + window.scrollX),
    y: Math.round(r.top  + window.scrollY),
    width:  Math.round(r.width),
    height: Math.round(r.height),
  };
}
function nat(el) {
  const tag = el.tagName.toLowerCase();
  if (tag === "img")   return {nw: el.naturalWidth, nh: el.naturalHeight};
  if (tag === "video") return {vw: el.videoWidth, vh: el.videoHeight};
  return null;
}

for (const node of nodes) {
  node.scrollIntoView({block:"center", inline:"nearest"});
  const nodeTag = node.tagName.toLowerCase();

  // If the node itself is media, measure it; otherwise measure all inner media.
  const mediaNodes = (nodeTag === "img" || nodeTag === "video")
    ? [node]
    : Array.from(node.querySelectorAll("img,video"));

  const media = mediaNodes.map(m => ({
    tag: m.tagName.toLowerCase(),
    rect: rect(m),
    natural: nat(m),
  }));

  out.push({
    data_element_id: node.getAttribute("data-wwai-element-id") || node.id || null,
    block_type: node.getAttribute("data-wwai-block-type"),
    block_index: node.getAttribute("data-wwai-block-index"),
    wrapper_rect: rect(node),
    wrapper_tag: nodeTag,
    media,
  });
}
return {found: true, reason: "ok", results: out};
"""

def _not_found_record(section_id: str, eid: str, block_type: Optional[str], reason: str) -> Dict[str, Any]:
    return {
        "section_id": section_id,
        "element_base_id": eid,
        "data_element_id": f"{eid}-template--{section_id}",
        "block_type": block_type or "NA",
        "block_index": "NA",
        "wrapper_rect": None,
        "media": [],
        "wrapper_tag": None,
        "not_found": True,
        "reason": reason,
    }

def _any_img_natural_zero(results_obj: Dict[str, Any]) -> bool:
    try:
        for r in results_obj.get("results", []):
            for m in r.get("media", []):
                if m.get("tag") == "img":
                    nat = m.get("natural") or {}
                    if (nat.get("nw", 0) == 0) or (nat.get("nh", 0) == 0):
                        return True
    except Exception:
        pass
    return False

def measure_wwai_elements(
    driver,
    section_id: str,
    element_base_id: str,
    block_type: Optional[str] = None,
    timeout: int = 15,
) -> List[Dict[str, Any]]:
    """
    Measure ALL nodes for (section_id, element_base_id[, block_type]).
    Returns one record per node; if none found, returns a single not_found record.
    """
    container_xpath = f"//*[@id='shopify-section-template--{section_id}']"
    try:
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.XPATH, container_xpath))
        )
    except TimeoutException:
        log(f"NO SECTION container: {section_id}")
        return [_not_found_record(section_id, element_base_id, block_type, "no_container")]

    # First pass
    try:
        res = driver.execute_script(JS_MEASURE_IN_SECTION, section_id, element_base_id, block_type)
    except WebDriverException as e:
        log(f"JS error in measure: section={section_id} base_id={element_base_id} -> {e}")
        return [_not_found_record(section_id, element_base_id, block_type, "js_error")]

    if not res or not res.get("found"):
        reason = (res or {}).get("reason", "unknown")
        log(f"NO NODES: section={section_id} base_id={element_base_id} reason={reason}")
        return [_not_found_record(section_id, element_base_id, block_type, reason)]

    # If any image natural sizes were zero (lazy), sleep briefly and retry once.
    if _any_img_natural_zero(res):
        time.sleep(0.35)
        try:
            res2 = driver.execute_script(JS_MEASURE_IN_SECTION, section_id, element_base_id, block_type)
            # only swap if we actually improved (some natural dims > 0)
            if not _any_img_natural_zero(res2):
                res = res2
        except Exception:
            pass

    results: List[Dict[str, Any]] = []
    for r in res["results"]:
        results.append({
            "section_id": section_id,
            "element_base_id": element_base_id,
            "data_element_id": r.get("data_element_id"),
            "block_type": r.get("block_type") or block_type or "NA",
            "block_index": r.get("block_index") or "NA",
            "wrapper_rect": r.get("wrapper_rect"),
            "wrapper_tag": r.get("wrapper_tag"),
            "media": r.get("media") or [],
            "not_found": False,
            "reason": "ok",
        })
    log(f"FOUND {len(results)} node(s): section={section_id} base_id={element_base_id}")
    return results


# --- Orchestration over your parsed code deps -------------------------
def get_media_metadata(
    page_html_url: str, 
    code_deps, 
    timeout: int = 20
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Navigates to page_html_url, then for each parsed section + element
    of type image/video, collects measurements for ALL block instances
    across both desktop and mobile viewports.
    Never raises on missing elements; emits a 'not_found' record.
    
    Args:
        page_html_url: URL of the page to analyze
        code_deps: Parsed code dependencies containing section/element info
        timeout: Timeout for element detection
        
    Returns:
        Dict with keys 'desktop' and 'mobile', each containing list of metadata records
    """
    results = {}
    
    # Run analysis for both desktop and mobile
    for device_type in [DeviceType.DESKTOP, DeviceType.MOBILE]:
        log(f"Starting {device_type.value} analysis...")
        dm = RemoteDriverManager(device_type=device_type)
        driver = dm.get()
        out: List[Dict[str, Any]] = []
        
        try:
            log(f"Navigating to {page_html_url} (device: {device_type.value})")
            driver.get(page_html_url)

            # Ensure page ready before scanning
            WebDriverWait(driver, 20).until(
                lambda d: d.execute_script("return document.readyState") in ("interactive", "complete")
            )

            for ps in code_deps.parsed_sections:
                sid = ps.id.split("template--", 1)[-1] if ps.id.startswith("template--") else ps.id
                log(f"→ Section {sid} ({device_type.value})")

                for el in ps.elements:
                    if getattr(el.codegen, "is_control_variable", False):
                        continue
                    etype = el.codegen.element_data.element_info.element_type
                    if etype not in ("video", "image"):
                        continue

                    eid = el.codegen.element_data.element_id
                    btype = el.codegen.element_data.block_type or "wwai_base_settings"

                    try:
                        measurements = measure_wwai_elements(
                            driver,
                            section_id=sid,
                            element_base_id=eid,
                            block_type=btype,
                            timeout=timeout,
                        )
                        out.extend(measurements)
                        log(f"  {eid} ({etype}) → {len(measurements)} record(s)")
                    except Exception as e:
                        log(f"  ERROR measuring {eid} in section {sid}: {e}")
                        out.append({
                            "section_id": sid,
                            "element_base_id": eid,
                            "data_element_id": f"{eid}-template--{sid}",
                            "block_type": btype,
                            "block_index": "NA",
                            "wrapper_rect": None,
                            "wrapper_tag": None,
                            "media": [],
                            "not_found": True,
                            "reason": "exception",
                        })
            
            results[device_type.value] = out
            log(f"{device_type.value.capitalize()} analysis done. Total records: {len(out)}")
            
        finally:
            dm.quit()
    
    log(f"Complete analysis finished. Desktop: {len(results['desktop'])} records, Mobile: {len(results['mobile'])} records")
    return results

# Backward-compatible alias
def get_image_metadata(
    page_html_url: str, 
    code_deps, 
    timeout: int = 20
) -> Dict[str, List[Dict[str, Any]]]:
    return get_media_metadata(page_html_url, code_deps, timeout=timeout)