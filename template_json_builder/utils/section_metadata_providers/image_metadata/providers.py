from typing import Dict, Any, Optional, Mapping

class ImageDimensionsProvider:
    """
    Wraps a nested dim_map that looks like:
      dim_map[device][section_id][element_id][block_type] = {
          "by_index": { "<idx>": {"width": int, "height": int, "source": str}, ... },
          "default_index": "<idx>" | None
      }

    Call get_target_dimensions(...) with an optional `device` to get a single device's
    dims, or omit `device` to get a {device: dims|None} mapping.
    """

    def __init__(self,
                 dim_map: Mapping[str, Mapping[str, Mapping[str, Mapping[str, Dict[str, Any]]]]]):
        # shallow copy so external mutations don't surprise us
        self._dim_map: Dict[str, Dict[str, Dict[str, Dict[str, Dict[str, Any]]]]] = {
            dev: dict(secs) for dev, secs in dim_map.items()
        }

    # --- convenience ---
    def devices(self) -> list[str]:
        return list(self._dim_map.keys())

    # --- core lookup ---
    def _get_for_device(
        self,
        device: str,
        section_id: str,
        element_id: str,
        block_type: str,
        block_index: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        device_map = self._dim_map.get(device)
        if not device_map:
            return None

        sec = device_map.get(section_id)
        if not sec:
            return None

        ele = sec.get(element_id)
        if not ele:
            return None

        bt = ele.get(block_type)
        if not bt:
            return None

        by_idx = bt.get("by_index") or {}
        if not by_idx:
            return None

        idx = block_index if block_index is not None else bt.get("default_index")
        if idx is None:
            return None

        return by_idx.get(str(idx))

    def get_target_dimensions(
        self,
        section_id: str,
        element_id: str,
        block_type: str = "wwai_base_settings",
        block_index: Optional[str] = None,
        device: Optional[str] = None,
    ) -> Optional[Dict[str, Any]] | Dict[str, Optional[Dict[str, Any]]]:
        """
        If `device` is provided -> returns a single dict: {'width', 'height', 'source} or None.
        If `device` is None     -> returns {device: dims|None} for all devices.
        """
        if device is not None:
            return self._get_for_device(device, section_id, element_id, block_type, block_index)

        # all devices
        out: Dict[str, Optional[Dict[str, Any]]] = {}
        for dev in self.devices():
            out[dev] = self._get_for_device(dev, section_id, element_id, block_type, block_index)
        return out
