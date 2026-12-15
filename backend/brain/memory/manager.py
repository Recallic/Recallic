import json
import threading
import time

from backend import settings
from .recall_engine import RecallEngine
from .short_term.sensory import SensoryMemory
from .working.working_memory import WorkingMemory
from .episodic.episodic_memory import EpisodicMemory
from .semantic.semantic_memory import SemanticMemory
from .long_term.long_term_memory import LongTermMemory
from .reflective.reflective_memory import ReflectiveMemory
from .archive.archive_store import ArchiveStore
from ..prediction.predictive_recall import PredictiveRecall
from ..world_model.state_inference import StateInference
from ..world_model.timeline_engine import TimelineEngine
from ..world_model.prediction_engine import PredictionEngine
from ..world_model.planning_engine import PlanningEngine
from ..memory_ranking.importance_ranker import ImportanceRanker, content_terms
from ..features.facts import extract_triads, resolve_definite, to_slots, with_learned
from ..features.learned_facts import LearnedExtractor
from ..features import dates as date_resolution
from ..features.schemas import SchemaClassifier
from ..features import decisions
from ..features.rules_version import derived_by
from . import index_key
from ..features.implicit import ImplicitInference, rules_config as implicit_config

MEMORY_TYPES = ("private", "shared")


class MemoryManager:
    def __init__(self):
        self.sensory = SensoryMemory()
        self.working = WorkingMemory()
        self.episodic = EpisodicMemory()
        self.semantic = SemanticMemory()
        self.long_term = LongTermMemory()
        self.reflective = ReflectiveMemory()
        self.archive = ArchiveStore()
        self.schema_classifier = SchemaClassifier(self.semantic.embed, self.semantic.model_name)

        self.predictive = PredictiveRecall(self)
        self.state_inference = StateInference()
        self.timeline = TimelineEngine()
        self.prediction_engine = PredictionEngine()
        self.planning_engine = PlanningEngine(self)

        self.recall_engine = RecallEngine(self.episodic, self.semantic)
        from .audit import AuditLog
        self.audit = AuditLog()
        from .corrections import Corrections
        self.corrections = Corrections(self.episodic.db_path)
        self._store_lock = threading.Lock()  # serialises dedupe-check + insert

    # ------------------------------------------------------------------
    # Store
    # ------------------------------------------------------------------
    def store(self, user_id, message, agent_id="default_agent", memory_type="private", client_metadata=None,
              timestamp=None, **_ignored):
        """
        Deterministic store pipeline (no LLM). Extra keyword arguments from
        older clients (skip_llm, sync_index) are accepted and ignored: writes
        are searchable immediately because the engine scans pending vectors.

        `timestamp` (seconds) records when the message was originally said; it defaults
        to now. Replay passes the original value so re-processing history reproduces
        every derived field (slot versions, truth order) exactly.
        """
        ts = time.time() if timestamp is None else float(timestamp)
        if memory_type not in MEMORY_TYPES:
            raise ValueError(f"memory_type must be one of {MEMORY_TYPES}")
        logs = []
        t0 = time.time()

        def log(system, stage, detail, started):
            logs.append({"system": system, "stage": stage, "detail": detail,
                         "duration_ms": round((time.time() - started) * 1000, 1)})

        # a decision (features/decisions.py) is keyed by its subject and never skipped as a duplicate: going back
        # to an earlier choice ("MySQL", "PostgreSQL", then "MySQL" again) is a new decision with the same text
        if client_metadata and client_metadata.get("decision_rule"):  # picked up from an earlier text: read again
            client_metadata = {k: v for k, v in client_metadata.items()
                               if k not in ("kind", "decision", "decision_rule")} or None
        decision = decisions.of({"metadata": {"client": client_metadata}}) if client_metadata else None
        recorded = decision is not None  # recorded through the decision API, not picked up from text
        if decision is None and (settings.get("recall.decisions", {}) or {}).get("from_text", False):
            got = decisions.from_text(message)
            if got:
                fields, rule = got
                client_metadata = {**(client_metadata or {}), "kind": decisions.KIND, "decision": fields,
                                   "decision_rule": rule}
                decision = decisions.normalise(fields)
        s = time.time()
        duplicate_of = None if recorded else self.episodic.find_duplicate(user_id, message, agent_id)
        if duplicate_of is not None:
            log("python", "Deduplication", f"Identical to memory {duplicate_of}", s)
            return {"status": "skipped_duplicate", "memory_id": duplicate_of, "importance": None,
                    "schemas": [], "promoted": False, "total_ms": round((time.time() - t0) * 1000, 1),
                    "processing_log": logs}

        s = time.time()
        self.sensory.add(user_id, message)
        self.working.update(user_id, message)
        log("python", "Sensory & Working Memory", "Updated sliding windows", s)

        s = time.time()
        metadata_slots = resolve_definite(
            to_slots(with_learned(message, extract_triads(message), LearnedExtractor.from_config()), timestamp=ts),
            lambda rel: self.episodic.latest_entity_for_relation(user_id, rel, agent_id, ts))
        log("python", "Fact Extraction", f"Slots: {[m['slot_id'] for m in metadata_slots]}", s)

        resolved_dates = date_resolution.resolve(message, ts) if date_resolution.enabled() else []
        if resolved_dates:
            log("python", "Date Resolution", ", ".join(f"{d['text']} = {d['value']}" for d in resolved_dates), time.time())

        s = time.time()
        # memory.index_key: what the message is embedded under (the message itself unless configured)
        key = index_key.build(message, (client_metadata or {}).get("speaker"), metadata_slots, resolved_dates) \
            if index_key.enabled() else message
        vector = self.semantic.embed(key)
        log("embedding", "Embedding", ("OK" if vector is not None else "Unavailable (lexical only)")
            + (" (expanded key)" if key != message else ""), s)

        conflicts = self._conflicts(user_id, agent_id, metadata_slots, ts)
        if conflicts:
            log("python", "Conflict Check", f"{len(conflicts)} fact(s) differ from what was said before", time.time())

        implied = []
        inference = ImplicitInference.from_config()
        if inference is not None:
            s = time.time()
            cfg = implicit_config()
            implied = inference.infer(message, (client_metadata or {}).get("speaker"),
                                      min_entailment=cfg["store_min_entailment"],
                                      min_similarity=cfg["store_pattern_similarity"])
            log("python", "Implicit Facts", f"{len(implied)} verified implications", s)

        s = time.time()
        schema_tags = self.schema_classifier.classify(message, vector)
        log("python", "Schema Classification", f"Schemas: {schema_tags}", s)

        s = time.time()
        max_sim = self.semantic.nearest_similarity(user_id, vector)
        total_docs, doc_freqs = self.episodic.term_stats(content_terms(message))
        importance, features = ImportanceRanker.calculate(message, max_sim, doc_freqs, total_docs)
        log("python", "Importance Scoring",
            f"Score: {importance:.1f}/10 | " + ", ".join(f"{k}={v:.2f}" for k, v in features.items()), s)

        event = {
            "user_id": user_id,
            "agent_id": agent_id,
            "memory_type": memory_type,
            "content": message,
            "timestamp": ts,
            "importance": importance,
            "embedding": vector,
            "embedding_model": self.semantic.model_name,
            # kept so fit_importance.py can learn weights from real recall usage
            "metadata": {"schema_tags": schema_tags, "slots": metadata_slots, "derived_by": derived_by(),
                         **({"implied": implied} if implied else {}),
                         **({"dates": resolved_dates} if resolved_dates else {}),
                         "importance_features": {k: round(v, 4) for k, v in features.items()},
                         **({"client": client_metadata} if client_metadata else {})},
        }
        if decision:
            event["entity_id"], event["relation_type"] = decision["subject_key"], decisions.RELATION

        s = time.time()
        with self._store_lock:
            duplicate_of = None if recorded else self.episodic.find_duplicate(user_id, message, agent_id)
            if duplicate_of is not None:  # a concurrent request stored it meanwhile
                return {"status": "skipped_duplicate", "memory_id": duplicate_of, "importance": None,
                        "schemas": [], "promoted": False, "total_ms": round((time.time() - t0) * 1000, 1),
                        "processing_log": logs}
            memory_id = self.episodic.store(event)
        event["id"] = memory_id
        self.timeline.append_event(user_id, message, memory_id=memory_id, timestamp=event["timestamp"])
        log("python", "Episodic Storage", f"Stored in SQLite id={memory_id}", s)

        s = time.time()
        indexed = self.semantic.index(user_id, memory_id, vector)
        log("cpp", "Vector Engine", "Indexed" if indexed else "Not indexed (no embedding / engine unavailable)", s)

        promoted = importance >= float(settings.get("memory.long_term_min_importance", 8.0))
        if promoted:
            s = time.time()
            self.long_term.promote(user_id, event)
            log("python", "Long-Term Promotion", f"importance {importance:.1f}", s)

        return {"status": "stored", "memory_id": memory_id, "importance": importance, "schemas": schema_tags,
                "promoted": promoted, "indexed": indexed, "conflicts": conflicts,
                "total_ms": round((time.time() - t0) * 1000, 1), "processing_log": logs}

    # ------------------------------------------------------------------
    # Decisions (features/decisions.py)
    # ------------------------------------------------------------------
    def decide(self, user_id, fields, agent_id="default_agent", memory_type="private", client_metadata=None,
               timestamp=None):
        """
        Records a decision {subject, choice, reasons?, alternatives?, sources?} as a memory written from its fields.
        Returns store()'s result plus the subject, whether it is now the current decision on that subject, and the
        decision it replaces (the one just before it in time, if any). Raises ValueError without subject or choice.
        """
        d, meta = decisions.client_metadata(fields, client_metadata)
        out = self.store(user_id, decisions.render(d), agent_id=agent_id, memory_type=memory_type,
                         client_metadata=meta, timestamp=timestamp)
        history = self.episodic.by_relation([user_id], decisions.RELATION, d["subject_key"],
                                            agent_id if memory_type == "private" else None)
        ids = [m["id"] for m in history]
        mid = out.get("memory_id")
        at = ids.index(mid) if mid in ids else -1
        out.update({"subject": d["subject"], "current": at == len(ids) - 1,
                    "replaces": ids[at - 1] if at > 0 else None})
        return out

    def decisions(self, user_ids, subject=None, agent_id=None):
        """
        Decisions in these partitions, grouped by (partition, subject), each group oldest first:
        [{"partition", "subject", "subject_key", "current": decision, "history": [decision, ...]}], groups with the
        latest decision first. Each decision: {"memory_id", "subject", "choice", "reasons", "alternatives",
        "sources", "decided_by", "decided_at", "replaced_by"}; the last of a group is current (replaced_by None).
        agent_id applies the visibility rule (None: unscoped, e.g. inside a space).
        """
        key = decisions.subject_key(subject) if subject is not None else None
        if subject is not None and not key:
            return []
        rows = self.episodic.by_relation(list(user_ids), decisions.RELATION, key, agent_id)
        groups = {}
        for m in rows:
            d = decisions.of(m)
            if d is None:
                continue
            groups.setdefault((m["user_id"], d["subject_key"]), []).append({
                "memory_id": m["id"], "subject": d["subject"], "choice": d["choice"], "reasons": d["reasons"],
                "alternatives": d["alternatives"], "sources": d["sources"], "decided_by": m["agent_id"],
                "decided_at": m["timestamp"], "replaced_by": None})
        out = []
        for (part, k), hist in groups.items():
            for a, b in zip(hist, hist[1:]):
                a["replaced_by"] = b["memory_id"]
            out.append({"partition": part, "subject": hist[-1]["subject"], "subject_key": k,
                        "current": hist[-1], "history": hist})
        out.sort(key=lambda g: -g["current"]["decided_at"])
        return out

    _BATCH_EMBED = 256

    def store_many(self, user_id, items, agent_id="default_agent", memory_type="private"):
        """
        Stores several messages: [{"content", "timestamp"?, "metadata"?, "memory_type"?, "agent_id"?}].
        Each goes through store() in time order (stable for equal or missing timestamps), so facts, versions and
        duplicates come out exactly as if stored one by one; the only difference is that the embeddings of each
        chunk are computed in one model call. Returns store()'s result for each item, in the input order.
        """
        order = sorted(range(len(items)), key=lambda i: (items[i].get("timestamp") is None,
                                                         items[i].get("timestamp") or 0, i))
        results = [None] * len(items)
        for start in range(0, len(order), self._BATCH_EMBED):
            chunk = order[start:start + self._BATCH_EMBED]
            if not index_key.enabled():  # expanded keys are built inside store(); nothing to batch ahead
                self.semantic.embed_many([items[i]["content"] for i in chunk])
            for i in chunk:
                it = items[i]
                mt = it.get("memory_type") if it.get("memory_type") in MEMORY_TYPES else memory_type
                results[i] = self.store(user_id, it["content"], agent_id=it.get("agent_id") or agent_id,
                                        memory_type=mt, client_metadata=it.get("metadata"),
                                        timestamp=it.get("timestamp"))
        return results

    _NO_CONFLICT = ("alias_of",)  # relations where a second value is an addition, not a contradiction

    def _conflicts(self, user_id, agent_id, slots, ts):
        """
        Facts in the new message whose value differs from the latest earlier value this agent can see:
        [{"fact", "previous_value", "previous_memory_id", "previous_said_at", "new_value"}]. The newest
        value still wins (TruthEngine); this tells the caller so it can confirm with the user.
        """
        candidates = [s for s in slots if s.get("relation") not in self._NO_CONFLICT]
        previous = self.episodic.latest_fact_values(user_id, [s["slot_id"] for s in candidates], agent_id, ts)
        norm = lambda v: " ".join(str(v or "").lower().split())  # noqa: E731
        out = []
        for s in candidates:
            prev = previous.get(s["slot_id"])
            if prev and norm(prev[0]) != norm(s["value"]):
                out.append({"fact": s["slot_id"], "previous_value": prev[0], "previous_memory_id": prev[1],
                            "previous_said_at": prev[2], "new_value": s["value"]})
        return out

    # ------------------------------------------------------------------
    # Recall
    # ------------------------------------------------------------------
    def proactive(self, user_id, message, agent_id="default_agent", limit=5):
        """Memories worth keeping in mind for `message`, with the reason (see memory/proactive.py)."""
        from .proactive import relevant
        return relevant(self.episodic, user_id, message, agent_id, limit)

    def retrieve(self, user_id, query, agent_id="default_agent", limit=5, return_candidates=False, deep=None,
                 keep_on_decline=None, mode=None, adaptive=None, partitions=None):
        """partitions: recall across these memory partitions together (Recallic Spaces); None = user_id alone."""
        out = self._decision_answer(user_id, query, agent_id, partitions, limit)
        if out is not None:
            out["timezone"] = settings.tz_name()
            self._note_corrections(partitions or [user_id], out)
            return out
        out = self.recall_engine.multi_stage_recall(user_id, query, agent_id=agent_id, top_k=limit,
                                                    return_candidates=return_candidates, deep=deep,
                                                    keep_on_decline=keep_on_decline, mode=mode, adaptive=adaptive,
                                                    partitions=partitions)
        if isinstance(out, dict):
            out["timezone"] = settings.tz_name()  # the zone dates were read in; clients show memory dates in it
            self._note_corrections(partitions or [user_id], out)
        return out

    def _note_corrections(self, users, out):
        """Each memory's receipt: when Recallic recorded it, and the withdrawn versions it corrected (ids, time and
        reason; never their text, so a model reading the results cannot take a withdrawn statement for a memory)."""
        mems = [m for m in out.get("memories") or [] if isinstance(m.get("receipt"), dict)]
        at = self.corrections.recorded_at([m["id"] for m in mems])
        for m in mems:
            m["receipt"]["recorded_at"] = at.get(m["id"])
            owner = m.get("user_id") or users[0]
            m["receipt"]["corrected"] = [{"memory_id": w["memory_id"], "withdrawn_at": w["withdrawn_at"],
                                          "reason": w["reason"]}
                                         for w in self.corrections.history(owner, m["id"])]

    def _decision_answer(self, user_id, query, agent_id, partitions, limit):
        """
        A question about a recorded decision ("why did we pick X?", "are we still on Y?", "what did we use before
        Z?") answered from the decision and its history (features/decisions.py), or None: not a decision question,
        or no recorded decision names its subject or choice, and ordinary recall answers as before.
        Setting: recall.decisions.enabled (default on).
        """
        if not (settings.get("recall.decisions", {}) or {}).get("enabled", True):
            return None
        cfg = settings.get("recall.decisions", {}) or {}
        loose = bool(cfg.get("loose", False))
        kind = decisions.question_kind(query)
        if kind is None and loose:
            kind = decisions.loose_kind(query)
        if kind is None:
            return None
        t0 = time.time()
        parts = list(partitions) if partitions else [user_id]
        groups = self.decisions(parts, agent_id=None if partitions else agent_id)
        found = decisions.match(query, groups) if decisions.question_kind(query) else []
        if loose:
            lfound = decisions.match_loose(query, groups)
            if not found:
                found = lfound
            elif len(found) == 1 and found[0][1] is None and lfound and lfound[0][0] is found[0][0]:
                found = lfound  # same subject; the loose tier also sees which (earlier) choice the question names
        if not found:
            return None
        if kind == "still" and decisions.negated(query):
            return None  # "are we still not ...?": a Yes/No would answer the opposite question
        if kind == "still" and len(found) == 1 and found[0][1] is None:
            ok, named = decisions.still_named(query, found[0][0])
            if not ok:
                return None  # the question names a choice that is not on record: ordinary recall
            found = [(found[0][0], named)]
        tz = settings.tz()
        answers = [decisions.answer(kind, query, g, named, tz) for g, named in found]
        text = answers[0][0] if len(answers) == 1 else (
            f"{len(answers)} recorded decisions match: " + " ".join(t for t, _ in answers))
        # the decision memories as recall results: the one each answer is about first, then the rest of its history
        order = []
        for (g, _), (_, about) in zip(found, answers):
            order += [(g["partition"], about["memory_id"])] + [(g["partition"], d["memory_id"]) for d in
                                                                reversed(g["history"]) if d is not about]
        rows = {}
        for part in {p for p, _ in order}:
            rows.update({(part, k): v for k, v in self.episodic.get_many(part, [m for p, m in order if p == part]).items()})
        memories = []
        for key in order[:max(int(limit), len(answers))]:
            m = rows.get(key)
            if m is None:
                continue
            m = dict(m)
            if isinstance(m.get("metadata"), str):
                try:
                    m["metadata"] = json.loads(m["metadata"])
                except ValueError:
                    pass
            m["relevance"] = 1.0
            m["receipt"] = self.recall_engine._memory_receipt(m)
            memories.append(m)
        first = found[0][0]
        about = answers[0][1]
        return {
            "recall_id": None, "intent": "decision", "status": "CONSISTENT",
            "answer": {"text": text, "memory_id": about["memory_id"], "margin": None},
            "memories": memories,
            "decision": {"kind": kind, "subject": first["subject"], "partition": first["partition"],
                         "current": first["current"], "history": first["history"],
                         "about": about["memory_id"], "also_matched": [g["subject"] for g, _ in found[1:]]},
            "receipt": {"decision": "CONSISTENT", "mode": None, "trust": None, "guarantee": None,
                        "reason": (f"answered from the recorded decision on \"{first['subject']}\" (memory "
                                   f"{about['memory_id']}, {len(first['history'])} in its history)"
                                   + (f" and {len(found) - 1} other matching decision(s)" if len(found) > 1 else "")),
                        "versions": {"decisions": "rules-1"}},
            "debug": {"decision_question": kind, "decision_groups": len(groups)},
            "latency_ms": round((time.time() - t0) * 1000, 1),
        }

    # ------------------------------------------------------------------
    # Deletion (removes every derived copy)
    # ------------------------------------------------------------------
    def delete(self, user_id, memory_id, reason="user request", withdrawn=False, keep_versions=False):
        """
        Deletes one memory and everything derived from it, with the withdrawn versions behind it (corrections.py),
        checks that nothing is left, and records a receipt in the tamper-evident deletion log. A withdrawn version can
        be deleted by its own id. Returns the receipt, or None if not found.
        withdrawn: its text was just kept as a withdrawn version (a correction); the receipt says so.
        keep_versions: leave the versions behind it (an edit, which relinks them).
        """
        import sqlite3
        from .audit import deletion_receipt
        mid = int(memory_id)
        found = self.episodic.get_many(user_id, [mid])
        if mid not in found:
            old = self.corrections.get(user_id, mid)
            if old is None:
                return None
            self.corrections.remove(user_id, [mid])
            self.corrections.relink(user_id, mid, old["replaced_by"])
            return self.audit.record(user_id, deletion_receipt(
                mid, old["content"], {"withdrawn_version": 1},
                {"withdrawn_version": self.corrections.get(user_id, mid) is None}, reason))
        versions = [] if keep_versions else self.corrections.chain(user_id, mid)
        content = found[mid].get("content", "")
        vector = self.episodic.get_embeddings([mid], self.semantic.model_name).get(mid)

        def counts():
            out = {}
            with sqlite3.connect(self.episodic.db_path) as c:
                out["memory"] = c.execute("SELECT COUNT(*) FROM episodic_events WHERE id = ? AND user_id = ?", (mid, user_id)).fetchone()[0]
                out["full_text_index"] = c.execute("SELECT COUNT(*) FROM episodic_fts WHERE rowid = ?", (mid,)).fetchone()[0]
            with sqlite3.connect(self.long_term.db_path) as c:
                out["long_term_copy"] = c.execute("SELECT COUNT(*) FROM long_term_facts WHERE user_id = ? AND source_id = ?", (user_id, mid)).fetchone()[0]
            with sqlite3.connect(self.timeline.db_path) as c:
                out["timeline_entry"] = c.execute("SELECT COUNT(*) FROM events WHERE user_id = ? AND memory_id = ?", (user_id, mid)).fetchone()[0]
            out.update(self.recall_engine.recall_log.forget_memory(user_id, mid, count_only=True))
            out["recent_messages"] = sum(s.forget(user_id, content, count_only=True) for s in (self.working, self.sensory))
            out["withdrawn_versions"] = sum(self.corrections.get(user_id, v) is not None for v in versions)
            if withdrawn:
                out["withdrawn_copy"] = int(self.corrections.get(user_id, mid) is not None)
            return out

        before = counts()
        self.episodic.delete(user_id, mid)
        vector_removed = self.semantic.remove(user_id, mid)
        self.long_term.delete_by_source(user_id, mid)
        self.timeline.delete_by_memory(user_id, mid)
        self.recall_engine.recall_log.forget_memory(user_id, mid)
        self.working.forget(user_id, content)
        self.sensory.forget(user_id, content)
        self.corrections.remove(user_id, versions)
        after = counts()
        removed = {k: v for k, v in before.items() if v and k != "withdrawn_copy"}
        absent = {k: after[k] == 0 for k in before}
        removed["vector"] = int(bool(vector_removed))
        if vector is not None:  # the vector must no longer be the nearest match to itself
            hits = self.semantic.search(user_id, "", top_k=1, vector=vector)
            absent["vector"] = not any(h[0] == mid for h in hits)
        return self.audit.record(user_id, deletion_receipt(mid, content, removed, absent, reason))

    def edit(self, user_id, memory_id, content, metadata=None, timestamp=None, agent_id=None,
             keep_previous=False, reason=None):
        """
        Replaces a memory's text (a user fixing "Pune" to "Mumbai"). The new text goes through the normal store
        pipeline with the original time, agent, type and client metadata (or the given ones), so its facts, topics
        and embedding are derived afresh; the old version is deleted with a receipt (reason "edited") like any
        deletion. The memory gets a new id. Returns None if the memory does not exist, else
        {"status": "edited" | "unchanged" | "merged", "memory_id", "previous_memory_id", "conflicts", "receipt"}
        ("merged": the new text is identical to another memory, which is kept instead).
        agent_id: who the new version is recorded as written by (default: the original writer).
        keep_previous: the old version was believed and turned out wrong, and that is worth knowing later. It is kept
        as withdrawn, with `reason`, linked to the new one (self.corrections), and never used to answer.
        """
        mid = int(memory_id)
        old = self.episodic.get_many(user_id, [mid]).get(mid)
        if old is None:
            return None
        meta = old.get("metadata") or {}
        if isinstance(meta, str):
            try:
                meta = json.loads(meta)
            except ValueError:
                meta = {}
        client = meta.get("client") if metadata is None else metadata
        ts = float(old["timestamp"]) if timestamp is None else float(timestamp)
        if content == old["content"] and metadata is None and timestamp is None:
            return {"status": "unchanged", "memory_id": mid, "previous_memory_id": mid, "conflicts": [], "receipt": None,
                    "previous_kept": False}
        if keep_previous and decisions.of(old) is not None:
            raise ValueError("a decision keeps its own history: record the new decision instead")
        if keep_previous:
            self.corrections.withdraw(user_id, mid, by=agent_id or old["agent_id"], reason=reason)
        # deleted first, so the old text is not a conflict or duplicate
        receipt = self.delete(user_id, mid, reason="corrected" if keep_previous else "edited", withdrawn=keep_previous,
                              keep_versions=True)
        try:
            out = self.store(user_id, content, agent_id=agent_id or old["agent_id"], memory_type=old["memory_type"],
                             client_metadata=client, timestamp=ts)
        except Exception:
            # never lose the memory: put the old text back (new id), then report the failure
            back = self.store(user_id, old["content"], agent_id=old["agent_id"], memory_type=old["memory_type"],
                              client_metadata=meta.get("client"), timestamp=float(old["timestamp"]))
            self.corrections.remove(user_id, [mid])
            self.corrections.relink(user_id, mid, back["memory_id"])
            raise
        if keep_previous:
            self.corrections.replaced(user_id, mid, out["memory_id"])
        else:
            self.corrections.relink(user_id, mid, out["memory_id"])
        return {"status": "edited" if out["status"] == "stored" else "merged", "memory_id": out["memory_id"],
                "previous_memory_id": mid, "conflicts": out.get("conflicts") or [], "receipt": receipt,
                "previous_kept": bool(keep_previous)}

    def clear_user(self, user_id):
        """Deletes all of one user's data in every store and their vector index."""
        n = self.episodic.clear_user(user_id)
        self.semantic.drop_user(user_id)
        for store in (self.long_term, self.reflective, self.timeline, self.state_inference,
                      self.working, self.sensory, self.archive, self.recall_engine.recall_log, self.corrections):
            store.clear_user(user_id)
        return n

    def clear_all(self):
        n = self.episodic.clear_all()
        self.semantic.drop_all()
        for store in (self.long_term, self.reflective, self.timeline, self.state_inference,
                      self.working, self.sensory, self.archive, self.recall_engine.recall_log, self.corrections):
            store.clear_all()
        return n
