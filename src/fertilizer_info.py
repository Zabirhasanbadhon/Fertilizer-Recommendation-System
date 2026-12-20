"""Local fertilizer reference.

What is (and is not) stored here
--------------------------------
* ``composition`` comes from the fertilizer's standard grade (e.g. 14-35-14 =
  14% N, 35% P2O5, 14% K2O) or the standard composition of urea / DAP.
* Crop-specific rates, application timing and dosages are deliberately NOT
  stored - they depend on soil tests, crop, season and local rules.  The app
  directs users to the sources below instead.
* Information here is general reference text and is separate from the machine
  learning prediction.

Please review the entries against the listed organisations' current
publications before relying on them (page-level citations are not embedded).
"""
from __future__ import annotations

import re

REFERENCES = [
    "FAO - https://www.fao.org/",
    "Bangladesh Agricultural Research Council (BARC), Fertilizer Recommendation Guide - https://barc.gov.bd/",
    "Bangladesh Agricultural Research Institute (BARI) - https://www.bari.gov.bd/",
    "Department of Agricultural Extension, Bangladesh - https://dae.gov.bd/",
]

GENERAL_CONSIDERATIONS = (
    "Rates and timing depend on soil-test results, the crop, season and local "
    "guidance. Follow the product label and a local recommendation guide "
    "(e.g. the BARC Fertilizer Recommendation Guide) - no dose is provided here."
)
SAFETY = (
    "General precautions: wear gloves, avoid breathing dust, wash hands after "
    "use, store dry and away from children, food and animal feed, and avoid "
    "spreading near open water."
)
CROP_NOTE = ("Crop-specific requirements are not stored in this application; "
             "consult the references for your crop and region.")

_KNOWN = {
    "urea": {
        "name": "Urea",
        "composition": "About 46% nitrogen (N); no phosphorus or potassium.",
        "use": "Widely used as a concentrated nitrogen source.",
    },
    "dap": {
        "name": "DAP (Diammonium phosphate)",
        "composition": "Grade 18-46-0: about 18% N and 46% P2O5; no potassium.",
        "use": "Commonly used as a source of phosphorus together with some nitrogen.",
    },
}


def _grade_info(name: str) -> dict | None:
    """Describe NPK-grade names such as '14-35-14', '28-28' or '17-17-17'."""
    parts = re.fullmatch(r"\s*(\d+(?:\.\d+)?)(?:\s*-\s*(\d+(?:\.\d+)?)){1,2}\s*", name)
    if not parts:
        return None
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", name)]
    if len(nums) == 3:
        comp = (f"Compound grade {name}: {nums[0]:g}% N, {nums[1]:g}% P2O5, "
                f"{nums[2]:g}% K2O (N-P2O5-K2O).")
    else:
        comp = (f"Compound grade {name}: {nums[0]:g}% N and {nums[1]:g}% of the second "
                "nutrient. The dataset lists only two numbers; this is usually N-P2O5 with "
                "no potassium - confirm on the product label.")
    return {
        "name": name,
        "composition": comp,
        "use": "Multi-nutrient compound fertilizer; nutrient ratio follows its grade.",
    }


def get_fertilizer_info(fertilizer: str) -> dict:
    """Return reference information for a fertilizer class name."""
    key = fertilizer.strip().lower()
    base = _KNOWN.get(key) or _grade_info(fertilizer)
    if base is None:
        return {
            "name": fertilizer,
            "composition": "Not available in the local reference.",
            "use": "Not available in the local reference.",
            "crop_info": CROP_NOTE,
            "considerations": GENERAL_CONSIDERATIONS,
            "safety": SAFETY,
            "references": REFERENCES,
            "verified": False,
        }
    return {**base, "crop_info": CROP_NOTE, "considerations": GENERAL_CONSIDERATIONS,
            "safety": SAFETY, "references": REFERENCES, "verified": True}
