"""NPU inference engine for the Next Best Action retail demo.

Supports two modes:
  1. NPU mode  — phi-4-mini via Foundry Local on NPU
  2. Demo mode — pre-written analysis for the bundled sample images (fallback)
"""

import os
import time
import threading

# ---------------------------------------------------------------------------
# Pre-written demo responses for each sample-image pair
# ---------------------------------------------------------------------------

_DEMO_RESPONSES = {
    "beverages_aisle": """## Shelf Analysis Complete

**Issues Detected:** 8  ·  **Estimated Restocking Time:** 14 minutes

---

### Step 1 — Restock Missing Water Bottles *(Priority: HIGH)*
> Shelf 1, Positions 2, 5, and 8 are empty.
- Retrieve 3× Water bottles from the backroom
- Place one bottle in each vacant slot, labels facing forward
- ⏱ Est. 3 minutes

### Step 2 — Remove Misplaced Juice from Soda Shelf *(Priority: HIGH)*
> Shelf 2, Position 3 currently holds a Juice carton instead of Cola.
- Remove the Juice carton and set it aside
- Replace with a Cola can from backstock, label forward
- ⏱ Est. 2 minutes

### Step 3 — Restock Empty Cola Slot *(Priority: HIGH)*
> Shelf 2, Position 7 is empty.
- Retrieve 1× Cola can from backroom
- Place in Position 7, label facing forward
- ⏱ Est. 1 minute

### Step 4 — Stand Up Fallen Juice Carton *(Priority: MEDIUM)*
> Shelf 3, Position 4 — a Juice carton is lying on its side.
- Stand the carton upright with the label facing the aisle
- ⏱ Est. 30 seconds

### Step 5 — Restock Missing Juice Slot *(Priority: MEDIUM)*
> Shelf 3, Position 6 is empty (likely the carton now misplaced on Shelf 2).
- Take the Juice carton removed in Step 2 and place it here
- ⏱ Est. 30 seconds

### Step 6 — Pull Forward Pushed-Back Energy Drink *(Priority: MEDIUM)*
> Shelf 4, Position 2 — product is pushed to the back of the shelf.
- Pull the Energy Drink forward to align with adjacent products
- ⏱ Est. 30 seconds

### Step 7 — Restock Missing Energy Drinks *(Priority: HIGH)*
> Shelf 4, Positions 5 and 9 are empty.
- Retrieve 2× Energy Drink cans from backroom
- Place in the vacant positions, labels forward
- ⏱ Est. 2 minutes

### Step 8 — Final Alignment & Face Check *(Priority: LOW)*
> Walk the full aisle and ensure every product is pulled to the shelf edge with labels facing outward.
- ⏱ Est. 2 minutes

---
✅ **All steps complete — shelf restored to planogram baseline.**
""",

    "snacks_aisle": """## Shelf Analysis Complete

**Issues Detected:** 8  ·  **Estimated Restocking Time:** 15 minutes

---

### Step 1 — Remove Misplaced Candy from Chips Shelf *(Priority: HIGH)*
> Shelf 1, Position 7 has a Candy bag instead of Chips.
- Remove the Candy bag and set aside for return to Shelf 4
- ⏱ Est. 30 seconds

### Step 2 — Restock Empty Chips Slots *(Priority: HIGH)*
> Shelf 1, Positions 1 and 4 are empty.
- Retrieve 2× Chips bags from backroom
- Fill both positions, labels outward
- ⏱ Est. 2 minutes

### Step 3 — Replace Chips Slot with Correct Product *(Priority: HIGH)*
> Shelf 1, Position 7 (now cleared) needs a Chips bag.
- Retrieve 1× Chips bag from backroom and place in Position 7
- ⏱ Est. 1 minute

### Step 4 — Stand Up Fallen Crackers *(Priority: MEDIUM)*
> Shelf 2, Positions 3 and 6 — Cracker boxes are lying on their sides.
- Stand both boxes upright with labels facing the aisle
- ⏱ Est. 1 minute

### Step 5 — Remove Misplaced Chips from Cookies Shelf *(Priority: HIGH)*
> Shelf 3, Position 8 has a Chips bag instead of Cookies.
- Remove the Chips bag (can be used for Shelf 1 restocking)
- ⏱ Est. 30 seconds

### Step 6 — Restock Empty Cookies Slot *(Priority: HIGH)*
> Shelf 3, Position 2 is empty.
- Retrieve 1× Cookies package from backroom and place in Position 2
- Place a Cookies package in Position 8 (cleared in Step 5)
- ⏱ Est. 2 minutes

### Step 7 — Return Candy to Correct Shelf *(Priority: HIGH)*
> Shelf 4, Positions 3, 5, and 7 are empty.
- Take the Candy bag set aside in Step 1 and place in one empty slot
- Retrieve 2× additional Candy bags from backroom
- Fill all three positions, labels facing outward
- ⏱ Est. 3 minutes

### Step 8 — Final Walk & Alignment *(Priority: LOW)*
> Verify all products are label-forward, evenly spaced, and pulled to the shelf edge.
- ⏱ Est. 2 minutes

---
✅ **All steps complete — shelf restored to planogram baseline.**
""",

    "cereal_aisle": """## Shelf Analysis Complete

**Issues Detected:** 9  ·  **Estimated Restocking Time:** 16 minutes

---

### Step 1 — Stand Up Fallen Corn Flakes Box *(Priority: MEDIUM)*
> Shelf 1, Position 5 — a Corn Flakes box has fallen on its side.
- Stand it upright, label facing aisle
- ⏱ Est. 30 seconds

### Step 2 — Restock Missing Corn Flakes *(Priority: HIGH)*
> Shelf 1, Position 2 is empty.
- Retrieve 1× Corn Flakes box from backroom
- Place in the empty slot, label forward
- ⏱ Est. 1 minute

### Step 3 — Remove Misplaced Granola from Kids Cereal Shelf *(Priority: HIGH)*
> Shelf 3, Position 3 currently holds a Granola box instead of Kids Cereal.
- Remove the Granola box and set aside for Shelf 2
- ⏱ Est. 30 seconds

### Step 4 — Restock Missing Granola Slots *(Priority: HIGH)*
> Shelf 2, Positions 1, 4, and 7 are empty.
- Take the Granola box from Step 3 and place in one vacant slot
- Retrieve 2× additional Granola boxes from backroom
- Fill all three positions, labels outward
- ⏱ Est. 3 minutes

### Step 5 — Restock Missing Kids Cereal *(Priority: HIGH)*
> Shelf 3, Positions 3 (now cleared), 6, and 8 are empty.
- Retrieve 3× Kids Cereal boxes from backroom
- Fill Positions 3, 6, and 8
- ⏱ Est. 3 minutes

### Step 6 — Stand Up Fallen Oatmeal *(Priority: MEDIUM)*
> Shelf 4, Position 5 — Oatmeal box is on its side.
- Stand the box upright, label facing the aisle
- ⏱ Est. 30 seconds

### Step 7 — Pull Forward Pushed-Back Oatmeal *(Priority: MEDIUM)*
> Shelf 4, Position 8 — product is pushed to the back of the shelf.
- Pull the Oatmeal box flush with the shelf edge
- ⏱ Est. 30 seconds

### Step 8 — Restock Missing Oatmeal *(Priority: HIGH)*
> Shelf 4, Position 9 is empty.
- Retrieve 1× Oatmeal box from backroom
- Place in Position 9, label forward
- ⏱ Est. 1 minute

### Step 9 — Final Alignment & Face Check *(Priority: LOW)*
> Walk the full aisle, ensure consistent spacing and all labels face outward.
- ⏱ Est. 2 minutes

---
✅ **All steps complete — shelf restored to planogram baseline.**
""",

    "dairy_aisle": """## Refrigerated Case Analysis Complete

**Issues Detected:** 10  ·  **Estimated Restocking Time:** 18 minutes

⚠️ **Temperature Note:** Case is at 38°F — within safe range. Complete restocking promptly to minimize open-door time.

---

### Step 1 — Remove Misplaced Yogurt from Milk Shelf *(Priority: HIGH)*
> Shelf 1, Position 8 has a Strawberry Yogurt cup instead of Almond Milk.
- Remove the yogurt cup and set aside for return to Shelf 2
- ⏱ Est. 30 seconds

### Step 2 — Restock Missing Milk *(Priority: HIGH)*
> Shelf 1, Positions 1 and 4 are empty.
- Retrieve 1× Whole Milk and 1× 2% Milk from the walk-in cooler
- Place in the vacant positions, labels facing outward
- ⏱ Est. 2 minutes

### Step 3 — Replace Misplaced Yogurt with Almond Milk *(Priority: HIGH)*
> Shelf 1, Position 8 (now cleared) needs Almond Milk.
- Retrieve 1× Almond Milk from cooler and place in Position 8
- ⏱ Est. 1 minute

### Step 4 — Pull Forward Pushed-Back Oat Milk *(Priority: MEDIUM)*
> Shelf 1, Position 10 — product is pushed to the back of the case.
- Pull the Oat Milk carton flush with the shelf edge
- ⏱ Est. 30 seconds

### Step 5 — Stand Up Fallen Yogurt *(Priority: MEDIUM)*
> Shelf 2, Position 2 — a Vanilla Yogurt cup has fallen on its side.
- Stand the cup upright, label facing outward
- ⏱ Est. 30 seconds

### Step 6 — Restock Missing Yogurt *(Priority: HIGH)*
> Shelf 2, Positions 5 and 9 are empty.
- Take the Strawberry Yogurt set aside in Step 1 and place in one slot
- Retrieve 1× additional yogurt cup from cooler for the other slot
- ⏱ Est. 2 minutes

### Step 7 — Remove Misplaced Milk from Cheese Shelf *(Priority: HIGH)*
> Shelf 3, Position 9 has a 2% Milk carton instead of Swiss Cheese.
- Remove the milk carton — can be used for Shelf 1 restocking or return to cooler
- ⏱ Est. 30 seconds

### Step 8 — Restock Missing Cheese *(Priority: HIGH)*
> Shelf 3, Positions 3 and 6 are empty, Position 9 now cleared.
- Retrieve 1× Swiss Cheese, 1× Swiss Cheese, 1× Swiss Cheese from cooler
- Fill Positions 3, 6, and 9, labels facing outward
- ⏱ Est. 3 minutes

### Step 9 — Restore Butter Shelf *(Priority: HIGH)*
> Shelf 4: Position 1 pushed back, Position 4 fallen, Positions 7 and 8 empty.
- Pull Position 1 (Salted Butter) flush with shelf edge
- Stand up fallen Unsalted Butter at Position 4
- Retrieve 1× Salted Butter and 1× Unsalted Butter from cooler
- Fill Positions 7 and 8
- ⏱ Est. 3 minutes

### Step 10 — Final Temperature & Alignment Check *(Priority: LOW)*
> Walk the full refrigerated case, verify all products are cold, labels face outward, and spacing is consistent.
- Check case thermometer reads ≤40°F
- ⏱ Est. 2 minutes

---
✅ **All steps complete — refrigerated case restored to planogram baseline.**
""",
}


# ---------------------------------------------------------------------------
# Known shelf layouts — describes what's in our generated sample images
# (simulates what a vision model would detect)
# ---------------------------------------------------------------------------

_SHELF_LAYOUTS = {
    "beverages_aisle": {
        "name": "Beverages · Aisle 3",
        "baseline": (
            "4 shelves with 10 positions each, all fully stocked, labels facing forward:\n"
            "- Shelf 1: Water bottles (positions 1-10)\n"
            "- Shelf 2: Cola cans (positions 1-10)\n"
            "- Shelf 3: Juice cartons (positions 1-10)\n"
            "- Shelf 4: Energy drink cans (positions 1-10)"
        ),
        "current": (
            "Same 4-shelf layout, but these issues are visible:\n"
            "- Shelf 1: Positions 2, 5, and 8 are EMPTY (missing water bottles)\n"
            "- Shelf 2: Position 3 has a JUICE CARTON instead of Cola (misplaced); Position 7 is EMPTY\n"
            "- Shelf 3: Position 4 has a juice carton LYING ON ITS SIDE; Position 6 is EMPTY\n"
            "- Shelf 4: Position 2 product is PUSHED TO BACK of shelf; Positions 5 and 9 are EMPTY"
        ),
    },
    "snacks_aisle": {
        "name": "Snacks & Chips · Aisle 5",
        "baseline": (
            "4 shelves with 10 positions each, all fully stocked:\n"
            "- Shelf 1: Chips bags (positions 1-10)\n"
            "- Shelf 2: Cracker boxes (positions 1-10)\n"
            "- Shelf 3: Cookies packages (positions 1-10)\n"
            "- Shelf 4: Candy bags (positions 1-10)"
        ),
        "current": (
            "Same 4-shelf layout with these issues:\n"
            "- Shelf 1: Position 7 has a CANDY BAG instead of Chips (misplaced); Positions 1 and 4 are EMPTY\n"
            "- Shelf 2: Positions 3 and 6 have cracker boxes LYING ON THEIR SIDES (fallen)\n"
            "- Shelf 3: Position 8 has a CHIPS BAG instead of Cookies (misplaced); Position 2 is EMPTY\n"
            "- Shelf 4: Positions 3, 5, and 7 are EMPTY (missing candy bags)"
        ),
    },
    "cereal_aisle": {
        "name": "Breakfast & Cereal · Aisle 7",
        "baseline": (
            "4 shelves with 10 positions each, all fully stocked:\n"
            "- Shelf 1: Corn Flakes boxes (positions 1-10)\n"
            "- Shelf 2: Granola boxes (positions 1-10)\n"
            "- Shelf 3: Kids Cereal boxes (positions 1-10)\n"
            "- Shelf 4: Oatmeal boxes (positions 1-10)"
        ),
        "current": (
            "Same 4-shelf layout with these issues:\n"
            "- Shelf 1: Position 5 has a Corn Flakes box FALLEN ON ITS SIDE; Position 2 is EMPTY\n"
            "- Shelf 2: Positions 1, 4, and 7 are EMPTY (missing granola)\n"
            "- Shelf 3: Position 3 has a GRANOLA BOX instead of Kids Cereal (misplaced); Positions 6 and 8 are EMPTY\n"
            "- Shelf 4: Position 5 has oatmeal box ON ITS SIDE; Position 8 product PUSHED TO BACK; Position 9 is EMPTY"
        ),
    },
    "dairy_aisle": {
        "name": "Dairy & Refrigerated · Aisle 9",
        "baseline": (
            "Refrigerated case at 38°F, 4 shelves with 10 positions each:\n"
            "- Shelf 1: Milk (Whole, 2%, Almond, Oat) alternating across positions 1-10\n"
            "- Shelf 2: Yogurt cups (Strawberry, Vanilla, Blueberry, Greek) in positions 1-10\n"
            "- Shelf 3: Cheese blocks (Cheddar, Mozzarella, Swiss) in positions 1-10\n"
            "- Shelf 4: Butter sticks (Salted, Unsalted) alternating in positions 1-10"
        ),
        "current": (
            "Same refrigerated case with these issues:\n"
            "- Shelf 1: Position 8 has a STRAWBERRY YOGURT CUP instead of Almond Milk (misplaced); "
            "Positions 1 and 4 are EMPTY; Position 10 Oat Milk PUSHED TO BACK\n"
            "- Shelf 2: Position 2 Vanilla Yogurt FALLEN ON ITS SIDE; Positions 5 and 9 are EMPTY\n"
            "- Shelf 3: Position 9 has a 2% MILK CARTON instead of Swiss Cheese (misplaced); "
            "Positions 3 and 6 are EMPTY\n"
            "- Shelf 4: Position 1 butter PUSHED TO BACK; Position 4 butter FALLEN; Positions 7 and 8 are EMPTY"
        ),
    },
}

# ---------------------------------------------------------------------------
# Inference engine
# ---------------------------------------------------------------------------

class NextBestActionEngine:
    """Picks the best inference path for image analysis.

    Priority:
      1. **Vision (ONNX)** — Phi-3.5-vision running on NPU/GPU via DirectML.
         Real, tailored analysis of the uploaded baseline + current images.
      2. **Foundry Local (text-only)** — phi-4-mini. Used only for KNOWN
         sample images where we have a hand-written shelf layout description
         to feed the model. Cannot analyze arbitrary uploaded images.
      3. **Demo** — pre-written analysis for the bundled samples; generic
         checklist for everything else. Used when neither AI path is available.
    """

    MODEL_ALIAS = "phi-4-mini"

    def __init__(self):
        # Foundry Local (text) state
        self.client = None
        self.model_id = None
        self.endpoint = None
        self.foundry_status = "unknown"
        self.foundry_detail = None

        # Vision state
        self.vision = None
        self.vision_model_dir = None
        self.vision_status = "unknown"  # ready / not-installed / sdk-missing / load-failed
        self.vision_detail = None

        # Effective device exposed to the UI: vision-npu / npu / demo
        self.device = "demo"

        self._init_vision()
        self._init_foundry()

        if self.vision is not None:
            self.device = "vision-npu"
        elif self.client is not None:
            self.device = "npu"

    # ------------------------------------------------------------------
    def _init_vision(self):
        """Try to load the Phi-3.5-vision ONNX model for real image analysis."""
        if os.environ.get("NBA_NO_VISION"):
            print("[Engine] NBA_NO_VISION set — skipping vision model load")
            self.vision_status = "disabled"
            return

        try:
            from vision_engine import VisionEngine, find_vision_model_dir
        except ImportError as exc:
            print(f"[Engine] vision_engine import failed ({exc})")
            self.vision_status = "load-failed"
            self.vision_detail = str(exc)
            return

        app_dir = os.path.dirname(os.path.abspath(__file__))
        model_dir = find_vision_model_dir(app_dir)
        if model_dir is None:
            print("[Engine] No Phi-3.5-vision ONNX model found in ./model/")
            self.vision_status = "not-installed"
            return

        try:
            print(f"[Engine] Loading Phi-3.5-vision from {model_dir} …")
            self.vision = VisionEngine(model_dir)
            self.vision_model_dir = model_dir
            self.vision_status = "ready"
            print(f"[Engine] Vision model loaded in {self.vision.load_time:.1f}s "
                  f"(execution provider: {self.vision.execution_provider})")
        except ImportError as exc:
            print(f"[Engine] onnxruntime-genai not installed ({exc})")
            self.vision_status = "sdk-missing"
            self.vision_detail = str(exc)
        except Exception as exc:
            print(f"[Engine] Vision model load failed ({exc})")
            self.vision_status = "load-failed"
            self.vision_detail = str(exc)

    # ------------------------------------------------------------------
    def _init_foundry(self):
        """Try to connect to Foundry Local and load the text model on NPU.

        Bootstrap can hang if the Foundry Local service is not installed or
        unresponsive. To keep the UI snappy for stakeholder demos, we run the
        connect+bootstrap in a worker thread with a short timeout (configurable
        via ``NBA_FOUNDRY_TIMEOUT``, default 30s). Set ``NBA_NO_FOUNDRY=1`` to
        skip the attempt entirely and start without Foundry Local.

        Note: the text-only Foundry Local path is now a *fallback* used only
        for known sample images. The vision model is the primary path for
        analyzing arbitrary uploaded images.
        """
        if os.environ.get("NBA_NO_FOUNDRY"):
            print("[Engine] NBA_NO_FOUNDRY set — skipping Foundry Local")
            self.foundry_status = "disabled"
            return

        timeout_s = float(os.environ.get("NBA_FOUNDRY_TIMEOUT", "30"))
        result = {}

        def _connect():
            try:
                try:
                    from foundry_local_sdk import FoundryLocalManager
                except ImportError:
                    from foundry_local import FoundryLocalManager

                manager = FoundryLocalManager(self.MODEL_ALIAS, bootstrap=True)
                info = manager.get_model_info(self.MODEL_ALIAS)

                from openai import OpenAI
                client = OpenAI(
                    base_url=manager.endpoint,
                    api_key=manager.api_key,
                )
                result["manager"] = manager
                result["client"] = client
                result["model_id"] = info.id if info else self.MODEL_ALIAS
            except Exception as exc:
                result["error"] = exc

        print(f"[Engine] Connecting to Foundry Local (timeout {timeout_s:.0f}s) …")
        worker = threading.Thread(target=_connect, daemon=True)
        worker.start()
        worker.join(timeout=timeout_s)

        if worker.is_alive():
            print("[Engine] Foundry Local did not respond in time")
            self.foundry_status = "timeout"
            self.foundry_detail = f"bootstrap exceeded {timeout_s:.0f}s"
            return

        if "error" in result:
            exc = result["error"]
            if isinstance(exc, ImportError):
                self.foundry_status = "sdk-missing"
                kind = "SDK not installed"
            else:
                self.foundry_status = "service-missing"
                kind = "Could not start Foundry Local"
            self.foundry_detail = str(exc)
            print(f"[Engine] {kind} ({exc})")
            return

        self.client = result["client"]
        self.endpoint = result["manager"].endpoint
        self.model_id = result["model_id"]
        self.foundry_status = "connected"
        print(f"[Engine] Foundry Local model loaded: {self.model_id}")
        print(f"[Engine] Endpoint: {self.endpoint}")

    # ------------------------------------------------------------------
    def analyze(self, baseline_path: str, current_path: str) -> tuple[str, str, float]:
        """Compare a baseline image to a current image.

        Returns (analysis_text, device_used, elapsed_seconds).

        ``device_used`` is one of:
          - ``vision-npu``: real image analysis via Phi-3.5-vision on NPU/DirectML
          - ``npu``: text-only analysis via phi-4-mini on Foundry Local
          - ``demo``: pre-written or generic fallback
        """
        start = time.perf_counter()

        # Path 1: real vision analysis of the actual uploaded images.
        if self.vision is not None:
            try:
                text = self.vision.analyze(baseline_path, current_path)
                return text, "vision-npu", time.perf_counter() - start
            except Exception as exc:
                print(f"[Engine] Vision inference failed ({exc}) — falling back")

        # Path 2: text-only Foundry Local with hand-written layouts (samples only).
        if self.client is not None:
            return self._npu_analyze(baseline_path, current_path), "npu", time.perf_counter() - start

        # Path 3: demo fallback.
        text = self._demo_analyze(baseline_path, current_path)
        return text, "demo", time.perf_counter() - start

    # ------------------------------------------------------------------
    def _npu_analyze(self, baseline_path: str, current_path: str) -> str:
        """Generate analysis using phi-4-mini on NPU via Foundry Local."""

        # Determine shelf layout from filename (for known samples)
        layout = self._match_layout(baseline_path, current_path)

        if layout:
            user_prompt = (
                f"Aisle: {layout['name']}\n\n"
                f"BASELINE:\n{layout['baseline']}\n\n"
                f"CURRENT STATE:\n{layout['current']}\n\n"
                "Give a numbered step-by-step action plan to restore the shelf. "
                "For each step: state the action, shelf/position, priority "
                "(HIGH/MEDIUM/LOW), and time estimate. Use markdown. "
                "Start with total issues count and total time."
            )
        else:
            user_prompt = (
                "A store associate needs to compare a baseline shelf planogram "
                "to its current state. Provide a general checklist covering: "
                "identify gaps, find misplaced items, stand fallen products, "
                "pull forward pushed-back items, and final alignment. "
                "Use numbered steps with priorities and time estimates."
            )

        try:
            response = self.client.chat.completions.create(
                model=self.model_id,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a retail shelf management expert AI. Provide "
                            "a concise, numbered action plan. Each step must address "
                            "a DIFFERENT issue — never repeat the same action."
                        ),
                    },
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,
                max_tokens=1024,
            )
            return response.choices[0].message.content
        except Exception as exc:
            print(f"[Engine] NPU inference failed ({exc}) — falling back to demo mode")
            return self._demo_analyze(baseline_path, current_path)

    # ------------------------------------------------------------------
    @staticmethod
    def _match_layout(baseline_path: str, current_path: str) -> dict | None:
        """Match file paths against known shelf layouts."""
        base_name = os.path.splitext(os.path.basename(baseline_path))[0]
        curr_name = os.path.splitext(os.path.basename(current_path))[0]
        for key, layout in _SHELF_LAYOUTS.items():
            if key in base_name or key in curr_name:
                return layout
        return None

    # ------------------------------------------------------------------
    def _demo_analyze(self, baseline_path: str, current_path: str) -> str:
        """Return a pre-written response matched by filename."""
        base_name = os.path.splitext(os.path.basename(baseline_path))[0]
        curr_name = os.path.splitext(os.path.basename(current_path))[0]

        # Try to match either file name against known sample pairs
        for key in _DEMO_RESPONSES:
            if key in base_name or key in curr_name:
                return _DEMO_RESPONSES[key]

        # Generic fallback for user-uploaded images
        return self._generic_demo_response()

    # ------------------------------------------------------------------
    def _generic_demo_response(self) -> str:
        # Header line + footer note adapt to why we're in demo mode.
        if self.foundry_status == "connected":
            mode_line = "**Mode:** Sample fallback — uploaded image didn't match a known sample, so a generic checklist is shown. The NPU model is connected and will be used the moment the engine is wired to live image input."
            footer = ""
        elif self.foundry_status == "sdk-missing":
            mode_line = "**Mode:** Demo — Foundry Local Python SDK not installed."
            footer = "\n\n> *Install the SDK with `pip install foundry-local-sdk openai` to enable on-device NPU analysis.*"
        elif self.foundry_status == "service-missing":
            mode_line = "**Mode:** Demo — Foundry Local service not reachable."
            footer = "\n\n> *Install with `winget install Microsoft.FoundryLocal`, then run `foundry model run phi-4-mini`.*"
        elif self.foundry_status == "timeout":
            mode_line = "**Mode:** Demo — Foundry Local didn't finish bootstrapping in time."
            footer = "\n\n> *Try restarting with a longer timeout: `set NBA_FOUNDRY_TIMEOUT=60` (or run `foundry service start` first).*"
        elif self.foundry_status == "disabled":
            mode_line = "**Mode:** Demo — Foundry Local intentionally disabled (`NBA_NO_FOUNDRY=1`)."
            footer = "\n\n> *Unset the env var and restart to enable on-device NPU analysis.*"
        else:
            mode_line = "**Mode:** Demo — running pre-written analysis."
            footer = ""

        return f"""## Shelf Analysis Complete

{mode_line}

---

### Step 1 — Identify Gaps *(Priority: HIGH)*
> Scan the shelf for empty positions visible in the current image but stocked in the baseline.
- Count the number of missing facings
- Note the shelf number and position of each gap
- ⏱ Est. 2 minutes

### Step 2 — Locate Misplaced Products *(Priority: HIGH)*
> Compare product types at each position — look for items on the wrong shelf.
- Remove any misplaced products and set aside
- ⏱ Est. 2 minutes

### Step 3 — Stand Up Fallen Products *(Priority: MEDIUM)*
> Look for products lying on their sides or leaning.
- Stand each product upright with the label facing the aisle
- ⏱ Est. 1 minute

### Step 4 — Pull Forward Pushed-Back Items *(Priority: MEDIUM)*
> Check for products that have been pushed to the rear of the shelf.
- Pull them flush with the shelf edge
- ⏱ Est. 1 minute

### Step 5 — Restock from Backroom *(Priority: HIGH)*
> Retrieve missing products and fill all empty slots.
- ⏱ Est. 5 minutes

### Step 6 — Return Misplaced Products *(Priority: MEDIUM)*
> Place each misplaced product back in its correct planogram location.
- ⏱ Est. 2 minutes

### Step 7 — Final Alignment *(Priority: LOW)*
> Walk the aisle end-to-end, ensuring all labels face outward and spacing is even.
- ⏱ Est. 2 minutes

---
✅ **Action plan generated — follow the steps above to restore the shelf.**{footer}
"""
