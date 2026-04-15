from autopopulation.data_providers.image_metadata import selenium_utils

from typing import List, Dict, Any, Optional, Tuple

# ---------- helpers to pick the best dimensions from a single measurement record ----------

def _area(w: int, h: int) -> int:
    return max(0, int(w)) * max(0, int(h))

def _first_nonzero_rect(*rects: Optional[Dict[str, int]]) -> Optional[Dict[str, int]]:
    for r in rects:
        if not r:
            continue
        if r.get("width", 0) > 0 and r.get("height", 0) > 0:
            return {"width": int(r["width"]), "height": int(r["height"])}
    return None

def _best_dims_from_record(rec: Dict[str, Any]) -> Tuple[Optional[Dict[str, int]], str]:
    """
    Preference order:
      1) IMG rect
      2) IMG natural
      3) VIDEO rect (sometimes poster is 0x0)
      4) WRAPPER rect
    Returns (dims or None, source_tag)
    """
    # collect media rects/naturals
    img_rect = None
    img_nat  = None
    vid_rect = None

    for m in rec.get("media", []):
        tag = (m.get("tag") or "").lower()
        r   = m.get("rect") or {}
        nat = m.get("natural") or {}
        if tag == "img":
            # prefer largest img rect in case multiple
            cand = _first_nonzero_rect(r)
            if cand and (_area(cand["width"], cand["height"]) > _area(*(img_rect or {"width":0,"height":0}).values())):
                img_rect = cand
            # natural
            if nat.get("nw", 0) > 0 and nat.get("nh", 0) > 0:
                candn = {"width": int(nat["nw"]), "height": int(nat["nh"])}
                if not img_nat or _area(candn["width"], candn["height"]) > _area(img_nat["width"], img_nat["height"]):
                    img_nat = candn
        elif tag == "video":
            candv = _first_nonzero_rect(r)
            if candv and (_area(candv["width"], candv["height"]) > _area(*(vid_rect or {"width":0,"height":0}).values())):
                vid_rect = candv

    wrapper_rect = rec.get("wrapper_rect") or {}

    # choose by priority
    if img_rect:  return img_rect,  "img_rect"
    if img_nat:   return img_nat,   "img_natural"
    if vid_rect:  return vid_rect,  "video_rect"
    # wrapper last
    if wrapper_rect and wrapper_rect.get("width",0) > 0 and wrapper_rect.get("height",0) > 0:
        return {"width": int(wrapper_rect["width"]), "height": int(wrapper_rect["height"])}, "wrapper_rect"
    return None, "none"

# ---------- build simplified mapping ----------

def build_media_dimension_map(measurements: List[Dict[str, Any]]) -> Dict[str, Dict[str, Dict[str, Dict[str, Any]]]]:
    """
    Input: list of measurement records (your current output).
    Output (nested dict):
      dims[section_id][element_id][block_type] = {
          "by_index": {
             block_index: {"width": W, "height": H, "source": "..."}
          },
          "default_index": "<index we consider best (prefers -1 then largest area)>"
      }
    """
    dims: Dict[str, Dict[str, Dict[str, Dict[str, Any]]]] = {}

    # temp holder to dedupe and pick best per (eid, btype, bindex)
    best_per_idx: Dict[Tuple[str,str,str,str], Tuple[Dict[str,int], str]] = {}

    for rec in measurements:
        if rec.get("not_found"):
            # Keep an empty placeholder so callers know it's missing if needed; skip for size.
            continue

        eid   = rec["element_base_id"]
        btype = rec.get("block_type") or "wwai_base_settings"
        bidx  = str(rec.get("block_index") if rec.get("block_index") is not None else "NA")

        dims_candidate, source = _best_dims_from_record(rec)
        if not dims_candidate:
            # nothing to use; skip this record
            continue

        key = (eid, btype, bidx)
        prev = best_per_idx.get(key)
        if not prev:
            best_per_idx[key] = (dims_candidate, source)
        else:
            # keep the larger area (more conservative for fetch) or prefer img over others
            prev_dims, prev_source = prev
            keep_new = False
            prio = {"img_rect":3, "img_natural":2, "video_rect":1, "wrapper_rect":0, "none":-1}
            if prio.get(source, -1) > prio.get(prev_source, -1):
                keep_new = True
            elif _area(dims_candidate["width"], dims_candidate["height"]) > _area(prev_dims["width"], prev_dims["height"]):
                keep_new = True
            if keep_new:
                best_per_idx[key] = (dims_candidate, source)

    # fold into the nested structure & choose defaults
    for (eid, btype, bidx), (dxy, source) in best_per_idx.items():
        dims.setdefault(eid, {}).setdefault(btype, {}).setdefault("by_index", {})
        dims[eid][btype]["by_index"][bidx] = {"width": dxy["width"], "height": dxy["height"], "source": source}

    # pick default_index per (eid, btype)
    for eid, btype_map in dims.items():
        for btype, obj in btype_map.items():
            by_idx = obj.get("by_index", {})
            if not by_idx:
                obj["default_index"] = None
                continue
            # preference: '-1' (section settings), else largest area
            if "-1" in by_idx:
                obj["default_index"] = "-1"
            else:
                obj["default_index"] = max(
                    by_idx.keys(),
                    key=lambda idx: _area(int(by_idx[idx]["width"]), int(by_idx[idx]["height"]))
                )

    return dims