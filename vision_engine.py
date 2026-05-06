"""Phi-3.5-vision ONNX inference for the Next Best Action retail demo.

Uses ``onnxruntime-genai`` with the DirectML execution provider so the model
runs on the NPU/GPU on Copilot+ PCs (Surface, Snapdragon X, Ryzen AI 300,
Intel Core Ultra). All inference is fully on-device — uploaded shelf images
never leave the Surface.

Public API: ``VisionEngine.analyze(baseline_path, current_path) -> str``.
"""

from __future__ import annotations

import os
import time
from typing import Optional

# onnxruntime-genai is imported lazily so the rest of the app keeps working
# if the package isn't installed yet.


# Phi-3.5-vision chat template. Two image slots are used so the model can
# compare the baseline planogram to the current shelf photo side-by-side.
_PROMPT_TEMPLATE = (
    "<|user|>\n"
    "<|image_1|>\n"
    "<|image_2|>\n"
    "{instruction}<|end|>\n"
    "<|assistant|>\n"
)


_DEFAULT_INSTRUCTION = (
    "Image 1 is the ideal shelf layout (planogram). Image 2 is the "
    "shelf right now. Each shelf has a CATEGORY label on its left edge "
    "(WATER, SODA, JUICE, ENERGY, CHIPS, CANDY, COOKIES, CEREAL, MILK, "
    "YOGURT, CHEESE, BUTTER, etc.). Each product has a BRAND on the "
    "top strip and a VARIANT in the middle. Empty positions show "
    "'empty'. Fallen items are rotated 90°.\n\n"
    "You are a retail associate's assistant. Compare the two images "
    "carefully and produce a thorough action plan a clerk can follow "
    "end-to-end in about 10 minutes. Use the real brand and variant "
    "names you see in image 2. Every bullet must be a real, observed "
    "issue — never duplicate, never pad.\n\n"
    "Before writing, mentally scan image 2 for FOUR kinds of problems "
    "and include each one you find:\n"
    "  (a) **Out-of-stock / empty facings** — a row that is completely "
    "or mostly empty in image 2 vs. full in image 1.\n"
    "  (b) **Fallen, leaning, or knocked-over items** — bags or "
    "bottles lying on their side, tumbled flat, or visibly tipped. "
    "These often look like a pile of crinkled product on the shelf "
    "deck instead of standing upright.\n"
    "  (c) **Misplaced items** — a product visibly on a shelf that "
    "doesn't match its category (e.g. a chip bag on the drinks row).\n"
    "  (d) **Mis-faced / out-of-order** — products present but turned "
    "the wrong way, jumbled across facings, or in the wrong order.\n\n"
    "Treat (b) as just as important as (a). Do NOT mark a row as "
    "'empty' if its products are visible but lying down — call those "
    "out as straighten/stand-up tasks.\n\n"
    "Write the plan in this exact structure. The first line MUST be "
    "the header. Replace every part in ALL-CAPS-WITH-DASHES with real "
    "text from the image — do NOT keep the all-caps placeholders in "
    "your answer.\n\n"
    "**Found N issues · est. M minutes**\n\n"
    "_Priorities: 🔴 high (out-of-stock or hazard) · 🟡 medium (low "
    "stock, fallen item) · 🟢 low (facing/cleanup)_\n\n"
    "### 1. ACTION-VERB BRAND VARIANT — CATEGORY shelf PRIORITY-EMOJI\n"
    "- **What's wrong:** one sentence describing what you see in image 2\n"
    "- **Fix:** 1–2 short steps to restore the planogram\n"
    "- **Source:** where to pull stock from (back room / nearby case)\n"
    "- ⏱ X min\n\n"
    "### 2. ACTION-VERB BRAND VARIANT — CATEGORY shelf PRIORITY-EMOJI\n"
    "- **What's wrong:** ...\n"
    "- **Fix:** ...\n"
    "- **Source:** ...\n"
    "- ⏱ X min\n\n"
    "...continue for every real issue (typically 3–6 total)...\n\n"
    "### 💡 Notes\n"
    "Write 1–2 short observations here in your own words. Things like: "
    "which shelves looked fully stocked, any cross-merchandising tip, "
    "or anything to flag for the manager. Do NOT copy this instruction "
    "text into the output.\n\n"
    "✅ Shelf restored to baseline.\n\n"
    "Concrete examples of good bullets (do NOT copy these brand "
    "names; they are illustrative only — use what you actually see):\n\n"
    "### 1. Restock Acme Cola Zero — SODA shelf 🔴\n"
    "- **What's wrong:** Two facings of the 12 oz Acme Cola Zero are empty.\n"
    "- **Fix:** Pull a 12-pack from back stock and front-face the cans.\n"
    "- **Source:** Soda back room, aisle B.\n"
    "- ⏱ 2 min\n\n"
    "### 2. Stand up fallen Sample Chips — CHIPS shelf 🟡\n"
    "- **What's wrong:** Several bags of Sample Chips are tipped over and lying flat across the shelf.\n"
    "- **Fix:** Stand each bag upright with the front label facing forward and re-clip the row.\n"
    "- **Source:** No new stock needed — items are on the shelf.\n"
    "- ⏱ 2 min\n\n"
    "Rules:\n"
    "- Start the response with the **Found N issues** header — never "
    "skip it.\n"
    "- N and M in the header must equal the actual issue count and "
    "total minutes (e.g. 'Found 4 issues · est. 8 minutes').\n"
    "- Aim for 3 to 6 bullets total. Stop after you've covered every "
    "real issue. Do NOT pad the list with duplicates or near-duplicates "
    "(e.g. don't write the same brand twice).\n"
    "- The heading line for each issue must read like the example: "
    "real verb, real brand, real variant, real category, one priority "
    "emoji. Never write the words ACTION-VERB, BRAND, VARIANT, "
    "CATEGORY, or PRIORITY-EMOJI in the output.\n"
    "- Use ONLY brands and variants visible in image 2.\n"
    "- Each task: 1–3 min. Never weeks or hours.\n"
    "- 🔴 if a facing is fully empty, 🟡 if low stock or fallen, 🟢 for "
    "facing/cleanup.\n"
    "- Always finish with the '### 💡 Notes' section and the "
    "'✅ Shelf restored to baseline.' line.\n"
    "- If shelves look identical, write only: 'No action needed — "
    "shelf already matches baseline.'"
)


class VisionEngine:
    """Wraps Phi-3.5-vision-instruct ONNX inference."""

    def __init__(self, model_dir: str, max_length: int = 5800, provider: str | None = None):
        import onnxruntime_genai as og  # type: ignore

        self._og = og
        self.model_dir = model_dir
        self.max_length = max_length

        # Force a specific execution provider unless the caller picked one.
        # Order: env override > caller arg > "dml" (DirectML routes to NPU/GPU
        # on Surface Copilot+ PCs).
        env_provider = os.environ.get("NBA_VISION_PROVIDER")
        chosen_provider = (env_provider or provider or "dml").strip().lower() or None

        load_start = time.perf_counter()
        if chosen_provider:
            try:
                config = og.Config(model_dir)
                config.clear_providers()
                config.append_provider(chosen_provider)
                self.model = og.Model(config)
                self.execution_provider = chosen_provider.upper()
            except Exception as exc:
                # Fall back to whatever the model config defaults to.
                print(f"[VisionEngine] Could not force provider '{chosen_provider}' "
                      f"({exc}) — using config default")
                self.model = og.Model(model_dir)
                self.execution_provider = self._detect_provider()
        else:
            self.model = og.Model(model_dir)
            self.execution_provider = self._detect_provider()

        self.processor = self.model.create_multimodal_processor()
        self.tokenizer_stream = self.processor.create_stream()
        self.load_time = time.perf_counter() - load_start

    # ------------------------------------------------------------------
    def _detect_provider(self) -> str:
        try:
            import json
            cfg_path = os.path.join(self.model_dir, "genai_config.json")
            with open(cfg_path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            providers = (
                cfg.get("model", {})
                .get("decoder", {})
                .get("session_options", {})
                .get("provider_options", [])
            )
            if providers:
                # provider_options is a list like [{"dml": {...}}] or [{"cuda": {...}}]
                first = providers[0]
                if isinstance(first, dict) and first:
                    return next(iter(first.keys())).upper()
        except Exception:
            pass
        return "DirectML"

    # ------------------------------------------------------------------
    def analyze(
        self,
        baseline_path: str,
        current_path: str,
        instruction: Optional[str] = None,
    ) -> str:
        """Run vision inference comparing two images, return markdown plan."""
        og = self._og
        instruction = instruction or _DEFAULT_INSTRUCTION
        prompt = _PROMPT_TEMPLATE.format(instruction=instruction)

        images = og.Images.open(baseline_path, current_path)
        inputs = self.processor(prompt, images=images)

        params = og.GeneratorParams(self.model)
        params.set_search_options(max_length=self.max_length)

        generator = og.Generator(self.model, params)
        generator.set_inputs(inputs)

        chunks = []
        import time as _t
        n_tok = 0
        t0 = _t.time()
        verbose = os.environ.get("NBA_VISION_VERBOSE") == "1"
        try:
            while not generator.is_done():
                generator.generate_next_token()
                new_token = generator.get_next_tokens()[0]
                text = self.tokenizer_stream.decode(new_token)
                if text:
                    chunks.append(text)
                n_tok += 1
                if verbose and n_tok % 50 == 0:
                    dt = _t.time() - t0
                    print(f"[Engine] vision: {n_tok} tokens in {dt:.1f}s "
                          f"({n_tok/dt:.1f} tok/s)", flush=True)
        finally:
            del generator

        return "".join(chunks).strip()


# ----------------------------------------------------------------------
# Discovery helper
# ----------------------------------------------------------------------

def find_vision_model_dir(app_dir: str) -> Optional[str]:
    """Return the local path to a Phi-3.5-vision ONNX model dir, or None."""
    candidates = [
        os.path.join(app_dir, "model", "gpu", "gpu-int4-rtn-block-32"),
        os.path.join(app_dir, "model", "directml", "directml-int4-awq-block-128"),
        os.path.join(app_dir, "model", "cpu_and_mobile", "cpu-int4-rtn-block-32-acc-level-4"),
        # Allow a flat layout too.
        os.path.join(app_dir, "model"),
    ]
    for cand in candidates:
        if os.path.isdir(cand) and os.path.exists(os.path.join(cand, "genai_config.json")):
            return cand
    return None
