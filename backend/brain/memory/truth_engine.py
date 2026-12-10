"""
Truth arbitration: at most one value per fact slot.

Candidates are grouped by the fact slot that answers the question (or, if
none, the memory's first fact). Within a slot, memories are walked in time
order: a newer value supersedes an older one, and an explicit negation of the
fact ("X is not Y", "X is no longer Y") invalidates it. Only the surviving
value of each slot is returned; memories without facts pass through.

Scores are not changed here; ordering is by the ranker's relevance.
"""
import json
import re
from collections import defaultdict

_NEGATED_FACT = re.compile(r"\b(?:is|are|was|were|am)\s+(?:not|no\s+longer|n't)\b|\b(?:isn't|aren't|wasn't)\b", re.I)
_NEGATED_VALUE = re.compile(r"^\s*(?:not|no\s+longer)\b", re.I)
_FILLER = {"anymore", "any", "more", "now", "longer", "the", "a", "an", "still"}


def _value_tokens(value):
    return {t for t in re.findall(r"[a-z0-9]+", str(value).lower()) if t not in _FILLER}


def _same_value(a, b):
    """Values match if one's content tokens contain the other's (e.g. 'December 12' vs 'December 12 anymore')."""
    return bool(a) and bool(b) and (a <= b or b <= a)


class TruthEngine:
    def resolve(self, ranked, as_of=None):
        """as_of (recall.as_of): {"at": ts} or {"before": value} from features.as_of.parse — per slot, keep the value
        that was true at that time instead of the newest; values stated later are left out ("later")."""
        if not ranked:
            return []
        groups = defaultdict(list)
        free = []
        for mem in ranked:
            metadata = mem.get("metadata") or {}
            if isinstance(metadata, str):
                try:
                    metadata = json.loads(metadata)
                except ValueError:
                    metadata = {}
            slots = metadata.get("slots", []) if isinstance(metadata, dict) else []
            chosen = mem.get("_query_slot") or (slots[0] if slots else None)
            if chosen and chosen.get("slot_id"):
                mem["_slot_value"] = chosen.get("value")
                groups[chosen["slot_id"]].append(mem)
            else:
                mem["truth_status"] = "verified"
                free.append(mem)

        resolved = list(free)
        when = (lambda x: float(x.get("timestamp") or 0.0))
        if as_of:
            from backend.brain.features.as_of import effective_time as when  # valid time: "since March ..."
        for slot_id, items in groups.items():
            active = None
            history = []  # every asserted (non-negation) memory of this slot, oldest first
            ordered = sorted(items, key=when)
            if as_of:
                cutoff = as_of.get("at")
                if as_of.get("before"):
                    target = _value_tokens(as_of["before"])
                    starts = [when(x) for x in ordered
                              if _same_value(_value_tokens(x.get("_slot_value", "")), target)
                              and not _NEGATED_VALUE.match(str(x.get("_slot_value", "")))]
                    cutoff = min(starts) - 1e-6 if starts else None
                elif as_of.get("previous"):  # "used to", "my previous X": just before the newest value began
                    values = [x for x in ordered if not _NEGATED_VALUE.match(str(x.get("_slot_value", "")))]
                    newest = _value_tokens(values[-1].get("_slot_value", "")) if values else set()
                    current_since = None
                    for x in reversed(values):
                        if not _same_value(_value_tokens(x.get("_slot_value", "")), newest):
                            break
                        current_since = when(x)
                    earlier = current_since is not None and any(when(x) < current_since for x in values)
                    cutoff = current_since - 1e-6 if earlier else None
                if cutoff is not None:
                    # recall.as_of.corrections: a correction said later ("correction, my manager is Chen, not Lin")
                    # may still apply to the asked time; the answer step dates it from what it corrects
                    from backend import settings
                    from backend.brain.features.as_of import is_correction
                    on = (settings.get("recall.as_of", {}) or {}).get("corrections", False)
                    said_fix = {id(x) for x in ordered if on and is_correction(x)}  # once per memory, not per pair
                    keep = lambda x: id(x) in said_fix
                    for x in ordered:
                        if when(x) > cutoff and keep(x):
                            # the earlier value it corrects ("Lin Yu-ting" in "correction, my manager is Chen Mei-hua,
                            # not Lin Yu-ting"): the correction holds from when that value began
                            words = _value_tokens(x.get("content", ""))
                            prev = [y for y in ordered if y is not x and when(y) < when(x) and not keep(y)
                                    and {t for t in _value_tokens(y.get("_slot_value", "")) if len(t) >= 3} & words]
                            if prev:
                                y = prev[-1]
                                x["_corrects"] = {"from": when(y), "content": y.get("content", "")}
                    kept = lambda x: when(x) <= cutoff or keep(x)  # unmatched: the answer step dates it from what it corrects
                    for x in ordered:
                        if not kept(x):
                            x["truth_status"] = "later"
                    ordered = [x for x in ordered if kept(x)]
            for m in ordered:
                if _NEGATED_FACT.search(str(m.get("content", ""))) or _NEGATED_VALUE.match(str(m.get("_slot_value", ""))):
                    # "X is not V" invalidates the value V only. If V is the current
                    # value, fall back to the newest earlier value that is not V.
                    negated = _value_tokens(_NEGATED_VALUE.sub("", str(m.get("_slot_value", ""))))
                    m["truth_status"] = "negation"
                    if active is not None and _same_value(_value_tokens(active.get("_slot_value", "")), negated):
                        active["truth_status"] = "invalidated"
                        alive = [h for h in history if h.get("truth_status") != "invalidated"
                                 and not _same_value(_value_tokens(h.get("_slot_value", "")), negated)]
                        active = alive[-1] if alive else None
                    continue
                history.append(m)
                if active is not None and m.get("_slot_value") != active.get("_slot_value"):
                    active["truth_status"] = "superseded"
                    active["superseded_by"] = m.get("id")
                active = m
            if active is not None:
                active["truth_status"] = "verified"
                # The surviving version stands for the fact; it inherits the fact's best relevance
                # (an older wording may have matched the question better than the update).
                active["relevance"] = max(m.get("relevance", 0.0) for m in history if m.get("truth_status") != "invalidated")
                resolved.append(active)

        resolved.sort(key=lambda x: (x.get("is_hop_result", False), x.get("relevance", 0.0)), reverse=True)
        return resolved
