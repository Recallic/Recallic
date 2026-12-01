"""
Recall modes: one choice of how readily recall answers, instead of separate switches.

  balanced  the default: the answer check as configured, nothing extra.
  cautious  read with Recallic's own reader (Recallic/recallic-reader, recall.answer_check.cautious) at a stricter
            cut-off. Declines far more trick questions (questions about things never said), and refuses more real
            ones. Since 2026-12-01 it also runs the update classifier (memory/update_classifier.py), which
            recognises updates said without a change word: on 240 independent Gemini update scenarios, wrong
            answers 26 -> 11 and right answers 162 -> 165 (eval/results/update_classifier). Its reader is still a
            little more likely than balanced to answer with another person's value.
  cautious_lite
            cautious, plus one retry when it declines: the candidates are re-ranked with the cross-encoder
            (recall.rerank) and the answer check reads the new top 10 (recall.adaptive.cautious_lite). LoCoMo test
            (held out, run once): real questions wrongly declined 170 -> 103 of 778, trick questions declined
            142 -> 112 of 209 (cautious 68% -> 54%; balanced 32%); recall@10 0.603 -> 0.664
            (eval/results/bench_locomo/adaptive_conv44). Between cautious and balanced.
  helpful   also rescue declined counting / ordering / time-between questions whose every presupposed event
            the memories support (features/aggregation_check.py, mode "rescue"), and accept a slightly less
            confident reader answer (recall.helpful_threshold_offset). Fewer refusals; more trick questions answered.

Measured trade-offs (eval/results/answer_verify, eval/results/cautious_reader, eval/results/aggregation_check/rescue):
  cautious  with the original reader + verifier: LoCoMo test (held out) trick questions declined 66 -> 122 of 209,
            real questions wrongly declined 70 -> 224 of 772; LongMemEval_S 16 -> 20 of 30 and 78 -> 115 of 470.
            Since 2026-11-29, Recallic's reader at cut-off 0 without the verifier (eval/results/cautious_reader):
            LoCoMo dev trick questions declined 61.2% (balanced 32.5%), real wrongly declined 22.2% (balanced 7.9%).
            Unseen update batch gemini_upd5 (30): balanced 18 correct / 4 wrong, cautious 17 / 5 (Recallic's
            reader with the verifier, cautious mode until then: 17 / 7).
  helpful   LongMemEval_S: real questions wrongly declined 78 -> 55 of 470, unanswerable declined 16 -> 17 of 30.
            LoCoMo dev: 60 -> 56 of 760, traps unchanged. The threshold offset (0.8) on top, development data
            (eval/results/helpful_threshold): LoCoMo dev 56 -> 45 of 760 wrongly declined, trick questions
            declined 77 -> 68 of 237.

Set in config.yaml (recall.mode) or per request (mode in /memory/recall; recall(..., mode=...) in the SDKs). The
underlying switches (recall.answer_check.verify, recall.aggregation_check) still work on their own; a mode only
turns its own feature on, never off. Deep recall and keep_on_decline stay per request in every mode: they change
coverage and speed, not the answer-or-decline decision.
"""
import contextvars

from backend import settings

MODES = ("cautious", "cautious_lite", "balanced", "helpful")
CAUTIOUS = ("cautious", "cautious_lite")  # read with the cautious reader
_current = contextvars.ContextVar("recall_mode", default=None)


def resolve(mode=None):
    """The mode for this recall: the request's, else config recall.mode, else balanced. Unknown values -> balanced."""
    m = mode if mode is not None else settings.get("recall.mode", "balanced")
    m = str(m or "balanced").strip().lower()
    return m if m in MODES else "balanced"


def current():
    """The mode of the recall being served (balanced outside one)."""
    return _current.get() or resolve()


def cautious():
    """The recall being served reads like cautious mode (cautious or cautious_lite)."""
    return current() in CAUTIOUS


def use(mode):
    """Make `mode` current for this recall; returns a token for `reset`."""
    return _current.set(resolve(mode))


def reset(token):
    _current.reset(token)
