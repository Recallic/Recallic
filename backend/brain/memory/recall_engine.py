"""
Recall pipeline (no LLM):

  0. alias expansion from stored "X is also known as Y" facts
  1. candidates: lexical (FTS5 + entity index) and vector (this user's HNSW
     namespace), both bounded by recall.candidate_pool and filtered by agent
     visibility in SQL
  2. scoring: learned logistic relevance model over interpretable features
     (memory_ranking/ranker.py)
  3. truth arbitration: newest value per fact slot (TruthEngine)
  4. multi-hop: facts about entities a top memory points to ("contains",
     "powered by", "depends on")
  5. abstention: if the best candidate's relevance is below the learned
     threshold, return nothing rather than a guess
"""
import contextvars
import json
import re
import sqlite3
import time
import uuid

from backend import settings
from ..features.query import (analyze_query, capitalised_entities, norm_id, entity_matches, slot_matches,
                              resolve_first_person)
from ..memory_ranking.ranker import Ranker, RecallLog, candidate_features, memory_slots, memory_speaker
from ..memory_ranking.reinforcement_learning import MemoryRL
from ..features.answer_check import AnswerChecker
from ..features import reranker as rerank_cfg
from ..features import aggregation_check
from ..features import answer_verify
from ..features import modes
from ..features.reranker import Reranker
from ..features.implicit import ImplicitInference, rules_config as implicit_config
from ..features.facts import EXTRACTOR_VERSION
from ..features.rules_version import replacement_version
from . import freshness
from ..features import trust
from ..features.supersede import fold_key, replaced_by, superseded
from ..features import dates as date_resolution
from .updates import _norm_answer, about_the_user, asks_about_now, ended_values, matches_purpose, promote_updates, purpose_stems, resolve_answer_conflicts, someone_elses, states_a_change, states_change, user_perspective, without_other_people

# Recall across several memory partitions (Recallic Spaces: every space a key may read). Set for one recall by
# multi_stage_recall(partitions=...); None = the one partition `user_id`, as always. Candidates are gathered from
# every partition and ranked together once; everything after candidate generation is unchanged.
_PARTITIONS = contextvars.ContextVar("recall_partitions", default=None)


def _parts(user_id):
    return _PARTITIONS.get() or [user_id]


_INTERNAL_KEYS = ("_query_slot", "_slot_id", "_slot_value", "features", "semantic_score", "bm25_score",
                  "symbolic_match", "pool", "_answer_ok", "_counts", "_corrects")


# Speakers that are the person asking: an app stores its user's messages as {"speaker": "User"}, and that user asks
# in the first person ("Which city do I live in now?"). Their "I" stays "I" for the reader; a named speaker's "I"
# ("Caroline: I moved...") or an assistant's is still rewritten to the name.
_ASKER_SPEAKERS = {"user", "human", "me"}


def reader_speaker(memory):
    """memory_speaker(memory), except None for a speaker that is the person asking (see _ASKER_SPEAKERS)."""
    sp = memory_speaker(memory)
    return None if sp and sp.strip().lower() in _ASKER_SPEAKERS else sp


class _TimelessReader:
    """recall.as_of: reads "Where did I live in 2023?" as "Where did I live?" (the truth engine already picked the
    memory that was true in 2023; the memory itself rarely names the year, which made the reader decline)."""

    def __init__(self, checker, as_of):
        self._checker, self._as_of = checker, as_of

    def __getattr__(self, name):
        return getattr(self._checker, name)

    def check(self, question, contexts):
        from backend.brain.features.as_of import without_time
        return self._checker.check(without_time(question, self._as_of), contexts)


class RecallEngine:
    def __init__(self, episodic, semantic):
        self.episodic = episodic
        self.semantic = semantic
        self.recall_log = RecallLog()
        self.rl = MemoryRL()

    @staticmethod
    def classify_query(analysis):
        """Reported as `intent`: identity / symbolic / conceptual."""
        if "user" in analysis["strong_entities"] and analysis["asks_relation"]:
            return "identity"
        if [e for e in analysis["strong_entities"] if e != "user"] or analysis["asks_relation"]:
            return "symbolic"
        return "conceptual"

    # ------------------------------------------------------------------
    @staticmethod
    def _replace_alias(query, name, thing):
        """
        Rewrite the words of `query` that spell the alias `name` (normalised id, optionally
        preceded by "the" and wrapped in quotes) as the canonical `thing`.
        """
        words = list(re.finditer(r"[\w'’-]+", query))
        for i in range(len(words)):
            for j in range(i, min(i + 6, len(words))):
                joined = re.sub(r"[^a-z0-9]+", "", query[words[i].start():words[j].end()].lower())
                if joined in (name, "the" + name):
                    start, end = words[i].start(), words[j].end()
                    while start > 0 and query[start - 1] in "'\"‘“":
                        start -= 1
                    while end < len(query) and query[end] in "'\"’”":
                        end += 1
                    return query[:start] + thing + query[end:]
        return None

    def _resolve_aliases(self, user_id, query, agent_id):
        """
        Aliases from stored "X is also known as Y" facts. A question using the alias is
        rewritten to the canonical name; a question using the canonical name is expanded
        with the alias. Returns (rewritten query, alias-definition memory ids).
        """
        expansions, sources = [], set()
        # same normalisation as stored slot entities (lowercase alphanumerics; "Dragon's" -> "dragons")
        q_norm = re.sub(r"[^a-z0-9]+", "", query.lower())
        rewritten = query
        pool = int(settings.get("recall.candidate_pool", 200))
        for m in (m for part in _parts(user_id) for m in self.episodic.search(part, query, agent_id=agent_id, limit=pool)):
            for s in memory_slots(m):
                if s.get("relation") != "alias_of":
                    continue
                name, thing = s.get("entity", ""), s.get("value", "")
                thing_norm = re.sub(r"[^a-z0-9]+", "", thing.lower())
                if thing_norm and thing_norm in q_norm and name not in q_norm:
                    display = next((span for span in re.findall(r"\b[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)*", m.get("content", ""))
                                    if re.sub(r"[^a-z0-9]+", "", span.lower()) in (name, "the" + name)), name)
                    expansions.append(display)
                    sources.add(m["id"])
                elif name and name in q_norm and thing_norm not in q_norm:
                    replaced = self._replace_alias(rewritten, name, thing)
                    rewritten = replaced if replaced is not None else f"{rewritten} {thing}"
                    sources.add(m["id"])
        if expansions:
            rewritten = f"{rewritten} {' '.join(dict.fromkeys(expansions))}"
        return rewritten, sources

    def _generate_candidates(self, user_id, query, agent_id, q_vec):
        pool = int(settings.get("recall.candidate_pool", 200))
        candidates, vector_hits, fetched = {}, [], {}
        for part in _parts(user_id):  # one partition, or every space the key may read
            candidates.update({c["id"]: c for c in self.episodic.search(part, query, agent_id=agent_id, limit=pool)})
            hits = self.semantic.search(part, query, top_k=pool, vector=q_vec) if q_vec is not None else []
            vector_hits += hits
            missing = [mid for mid, _ in hits if mid not in candidates]
            fetched.update(self.episodic.get_many(part, missing, agent_id=agent_id))  # one batched query per partition
        for mid, score in vector_hits:
            if mid in candidates:
                candidates[mid]["semantic_score"] = score
            elif mid in fetched:
                fetched[mid]["semantic_score"] = score
                candidates[mid] = fetched[mid]
        self._add_confirmed_candidates(user_id, agent_id, q_vec, candidates)
        out = list(candidates.values())
        self._attach_semantic_scores(q_vec, out)
        return out

    def _add_confirmed_candidates(self, user_id, agent_id, q_vec, candidates):
        """
        Recall-time distillation (recall.distillation): memories that feedback confirmed as the
        answer to a similar earlier question (cosine >= min_similarity) always join the candidate
        pool. Ranking is unchanged; this only stops a confirmed answer from being missed. The
        memory is re-read under this agent's visibility, so deleted or private memories never leak.
        """
        cfg = settings.get("recall.distillation", {}) or {}
        if q_vec is None or not cfg.get("enabled", True):
            return
        floor = float(cfg.get("min_similarity", 0.9))
        hits = {}
        for query, vec, mid in self.recall_log.confirmed(user_id, self.semantic.model_name):
            sim = self.semantic.cosine(q_vec, vec)
            if sim is not None and sim >= floor and sim > hits.get(mid, (-1.0, ""))[0]:
                hits[mid] = (sim, query)
        if not hits:
            return
        fetched = self.episodic.get_many(user_id, [m for m in hits if m not in candidates], agent_id=agent_id)
        for mid, (sim, query) in hits.items():
            c = candidates.get(mid) or fetched.get(mid)
            if c is not None:
                c["confirmed_for"] = query
                candidates[mid] = c

    def confirm(self, recall_id, user_id, relevant_ids):
        """
        Feedback: labels the recall's candidates (ranker training data) and distills the
        confirmed (question -> memory) pairs for future recalls. Returns labelled candidates.
        """
        n = self.recall_log.feedback(recall_id, user_id, relevant_ids)
        row = self.recall_log.query_of(recall_id, user_id)
        if n and row and relevant_ids:
            query, agent_id = row
            vec = self.semantic.embed(query)
            if vec is not None:
                self.recall_log.add_confirmed(user_id, agent_id, query, vec, self.semantic.model_name,
                                              relevant_ids, recall_id)
        return n

    def _attach_semantic_scores(self, q_vec, candidates):
        """q · v from stored embeddings for lexical-only candidates; legacy rows are embedded once and saved."""
        pending = [c for c in candidates if c.get("semantic_score") is None]
        if not pending:
            return
        if q_vec is None:
            for c in pending:
                c["semantic_score"] = 0.0
            return
        model = self.semantic.model_name
        cached = self.episodic.get_embeddings([c["id"] for c in pending], model)
        budget = int(settings.get("recall.backfill_per_query", 50))
        for c in pending:
            vec = cached.get(c["id"])
            if vec is None and budget > 0:
                vec = self.semantic.embed(c.get("content", ""))
                if vec is not None:
                    self.episodic.set_embedding(c["id"], vec, model)
                    self.semantic.index(c["user_id"], c["id"], vec)
                    budget -= 1
            sim = self.semantic.cosine(q_vec, vec)
            c["semantic_score"] = 0.0 if sim is None else sim

    def _after_decision(self, user_id, agent_id, query, final, resolved, seen_ids, q_vec, analysis, top_k, deep=None,
                        as_of=None):
        """
        Refills the places after the first results once recall has decided to answer:
        recall.second_pass proposes memories the first ranking under-ranks (a second search and the
        messages around the best result), then recall.rerank (when `deep`, or on by config) reorders those places by
        reading each memory with the question. The first `keep` results, and any later one the reader
        found the answer in, stay where they are.
        """
        sp = settings.get("recall.second_pass", {}) or {}
        rr = rerank_cfg.config()
        rerank_after = (rr["enabled"] or (rr["auto"] and self._needs_deep(query))) if deep is None else bool(deep)
        keep = rr["keep"] if rerank_after else int(sp.get("keep", 5))
        if top_k <= keep or not (sp.get("enabled", False) or rerank_after):
            return final
        # recall.multi_hop's finds stay too: the second pass's neighbouring messages would otherwise replace them
        head = final[:keep] + [m for m in final[keep:] if m.get("_answer_ok") or m.get("found_by") in ("multi_hop", "chain")]
        kept = {m["id"] for m in head}
        rest = [m for m in final[keep:] if m["id"] not in kept]
        rest += [m for m in resolved if m["id"] not in kept and m["id"] not in {r["id"] for r in rest}]
        ordered = head + rest
        if sp.get("enabled", False) and q_vec is not None:
            ordered = self._second_pass(user_id, agent_id, ordered, len(head), seen_ids, q_vec, analysis)
        if rerank_after:
            ordered = self._rerank(query, ordered, len(head), user_id, agent_id)
        # the second search can bring back a memory recall.supersede dropped ("Akio Morita founded Panasonic" after
        # "Soichiro Honda founded Panasonic"): drop it again
        return self._drop_superseded(ordered, as_of)[:top_k]

    def _rerank(self, query, ordered, n_head, user_id=None, agent_id=None):
        """
        recall.rerank: the `candidates` memories after the first `n_head` are reordered by a
        cross-encoder that reads each together with the question (features/reranker.py); the first
        `n_head` and everything after the re-read ones keep their places. With `context`, each
        memory is also read after the message stored just before it, and the better of the two
        scores counts: a short reply ("yes, last week!") only answers next to what it replies to.
        """
        model = Reranker.from_config(force=True)
        if model is None or len(ordered) <= n_head + 1:
            return ordered
        cfg = rerank_cfg.config()
        n = cfg["candidates"]
        head, pool, tail = ordered[:n_head], ordered[n_head:n_head + n], ordered[n_head + n:]
        texts = [self._with_dates(m) for m in pool]
        scores = model.scores(query, texts)
        if cfg["context"] and user_id is not None:
            before = {}
            for part in {m.get("user_id") or user_id for m in pool}:  # each memory's own partition
                before.update(self.episodic.previous_of(part, [m["id"] for m in pool if (m.get("user_id") or user_id) == part],
                                                        agent_id, cfg["context_gap_minutes"] * 60.0))
            short = cfg["context_max_words"]  # only short replies need the message before them (None: all)
            idx = [i for i, m in enumerate(pool) if m["id"] in before
                   and (short is None or len((m.get("content") or "").split()) <= short)]
            if idx:
                with_ctx = model.scores(query, [f"{before[pool[i]['id']]}\n{texts[i]}" for i in idx])
                for i, sc in zip(idx, with_ctx):
                    scores[i] = max(scores[i], sc)
        for m, sc in zip(pool, scores):
            m["rerank_score"] = round(sc, 3)
        pool = [m for _, m in sorted(zip(scores, pool), key=lambda t: -t[0])]  # sorted() is stable on ties
        return head + pool + tail

    def _attach_context_turns(self, user_id, agent_id, memories):
        """
        recall.context_turns: each served memory also carries the `before` messages stored just before it and the
        `after` just after it in the same conversation (within max_gap_minutes), as `context_before` /
        `context_after` lists of text: a reply ("Their name is Luna.") only makes sense next to what it answers.
        Ranking and the answer-or-decline decision are unchanged. Off by default.
        """
        cfg = settings.get("recall.context_turns", {}) or {}
        if not cfg.get("enabled", False) or not memories:
            return
        nb, na = int(cfg.get("before", 1)), int(cfg.get("after", 1))
        gap = float(cfg.get("max_gap_minutes", 60)) * 60.0
        for m in memories:
            rows = self.episodic.neighbours(m.get("user_id") or user_id, m["id"], agent_id, max(nb, na), gap)
            at = lambda r: (float(r.get("timestamp") or 0.0), int(r["id"]))  # noqa: E731
            before = sorted((r for r in rows if at(r) < at(m)), key=at)
            after = sorted((r for r in rows if at(r) > at(m)), key=at)
            m["context_before"] = [self._with_dates(r) for r in before[len(before) - nb:]] if nb else []
            m["context_after"] = [self._with_dates(r) for r in after[:na]]

    def _bridge(self, query, ranked, top_k, q_vec, all_scored):
        """
        recall.bridge (LLM-free bridge hop, for questions whose answer is in a memory that shares little with the
        question but much with the top results): the last `slots` of the `top_k` places the answer check reads go
        to the best candidates further down that mention a name or thing the top `seeds` results mention and the
        question does not (speakers' names excluded), ranked by closeness in meaning to the question plus those
        results. by: "entities" (needs a shared name) or "meaning" (closeness alone). Off by default.
        """
        cfg = settings.get("recall.bridge", {}) or {}
        slots = int(cfg.get("slots", 2))
        if not cfg.get("enabled", False) or q_vec is None or slots <= 0 or len(ranked) <= top_k:
            return ranked
        import numpy as np
        unit = lambda v: v / (float(np.linalg.norm(v)) or 1.0)  # noqa: E731
        keep = max(1, top_k - slots)
        seeds = ranked[:int(cfg.get("seeds", 3))]
        pool = ranked[keep:keep + int(cfg.get("pool", 50))]
        vecs = self.episodic.get_embeddings([m["id"] for m in seeds + pool], self.semantic.model_name)
        seed_vecs = [vecs[m["id"]] for m in seeds if m["id"] in vecs]
        if not seed_vecs:
            return ranked
        q2 = unit(unit(np.asarray(q_vec, dtype=np.float32)) + float(cfg.get("weight", 0.5)) * unit(np.mean(seed_vecs, axis=0)))
        if cfg.get("by", "entities") == "entities":
            speakers = {norm_id(sp) for sp in (memory_speaker(m) for m in all_scored[:200]) if sp}
            asked = set(capitalised_entities(query)) | {norm_id(w) for w in re.findall(r"[A-Za-z]+", query)}
            terms = {e for m in seeds for e in capitalised_entities(m.get("content", ""))} - asked - speakers
            if not terms:
                return ranked
            pool = [m for m in pool if terms & set(capitalised_entities(m.get("content", "")))]
        sim = {m["id"]: float(np.dot(vecs[m["id"]], q2)) for m in pool if m["id"] in vecs}
        picked = sorted((m for m in pool if m["id"] in sim), key=lambda m: -sim[m["id"]])[:slots]
        if not picked:
            return ranked
        for m in picked:
            m["found_by"] = "bridge"
        ids = {m["id"] for m in picked}
        head = ranked[:keep]
        return head + picked + [m for m in ranked[keep:] if m["id"] not in ids]

    def _second_pass(self, user_id, agent_id, ordered, n_head, seen_ids, q_vec, analysis):
        """
        recall.second_pass: of the places after the first `n_head`, `search` go to the memories
        closest in meaning to the question and the top results together (the question alone
        misses a second fact that shares few words with it); then come the messages stored right
        around the best-ranked result (the answer is often one line away from the best match);
        then the rest, in the second search's order. Returns the whole list, head unchanged.
        """
        cfg = settings.get("recall.second_pass", {}) or {}
        import numpy as np
        unit = lambda v: v / (float(np.linalg.norm(v)) or 1.0)  # noqa: E731
        head, tail = ordered[:n_head], ordered[n_head:]
        if not head or not tail:
            return ordered
        vecs = self.episodic.get_embeddings([m["id"] for m in ordered], self.semantic.model_name)
        # anchored on the best-ranked results: the reader may have moved an answering memory to the front
        by_rank = sorted(head, key=lambda m: -m["relevance"])
        seeds = [vecs[m["id"]] for m in by_rank[:int(cfg.get("seeds", 3))] if m["id"] in vecs]
        if seeds:
            q2 = unit(unit(np.asarray(q_vec, dtype=np.float32)) + float(cfg.get("weight", 0.5)) * unit(np.mean(seeds, axis=0)))
            sim = {m["id"]: float(np.dot(vecs[m["id"]], q2)) if m["id"] in vecs else -1.0 for m in tail}
            tail = sorted(tail, key=lambda m: -sim[m["id"]])  # stable: ties keep the first ranking
        picked = tail[:int(cfg.get("search", 2))] if seeds else []
        for m in picked:
            m["found_by"] = "second_search"
        taken = {m["id"] for m in head} | {m["id"] for m in picked}
        by_id = {m["id"]: m for m in tail}
        near = []
        window = int(cfg.get("neighbours", 2))
        if window > 0:
            rows = self.episodic.neighbours(by_rank[0].get("user_id") or user_id, by_rank[0]["id"], agent_id, window,
                                            float(cfg.get("max_gap_minutes", 60)) * 60.0)
            fresh = [r for r in rows if r["id"] not in seen_ids]  # not a candidate of the first search: score it now
            if fresh:
                self._attach_semantic_scores(q_vec, fresh)
                self._score(fresh, analysis, agent_id)
            for r in rows:
                if r["id"] in taken:
                    continue
                m = by_id.get(r["id"]) or (r if r["id"] not in seen_ids else None)  # None: removed by truth arbitration
                if m is not None:
                    m["found_by"], m["neighbour_of"] = "neighbour", by_rank[0]["id"]
                    near.append(m)
                    taken.add(m["id"])
        return head + picked + near + [m for m in tail if m["id"] not in taken]

    def _score(self, candidates, analysis, agent_id, alias_sources=()):
        candidate_features(candidates, analysis, agent_id, alias_sources)
        for c in candidates:
            c["relevance"] = Ranker.score(c["features"])
            # The fact slot that answers the question (TruthEngine arbitrates on it).
            q_slot = next((s for s in memory_slots(c) if slot_matches(s, analysis)), None)
            if q_slot:
                c["_query_slot"] = q_slot
        candidates.sort(key=lambda x: x["relevance"], reverse=True)
        return candidates

    # ------------------------------------------------------------------
    def multi_stage_recall(self, user_id, query, agent_id="default_agent", top_k=5, return_candidates=False, deep=None,
                           keep_on_decline=None, mode=None, adaptive=None, partitions=None):
        """
        mode: "cautious" | "cautious_lite" | "balanced" | "helpful" for this recall (features/modes.py); None = config recall.mode.
        adaptive: True / False for this recall; None = config recall.adaptive.enabled (see adaptive_config).
        partitions: search these memory partitions together (Recallic Spaces: every space the key may read); the
        first is the recall's own (its logs and feedback). None = `user_id` alone.
        """
        parts = list(dict.fromkeys(partitions or []))
        if parts:
            user_id = parts[0]
        part_token = _PARTITIONS.set(parts if len(parts) > 1 else None)
        token = modes.use(mode)
        try:
            cfg = self.adaptive_config()
            on = cfg["enabled"] if adaptive is None else bool(adaptive)
            if modes.current() == "cautious_lite":
                # cautious_lite: cautious plus the re-rank retry on decline (recall.adaptive.cautious_lite)
                cfg = {**cfg, **self.adaptive_config("cautious_lite")}
                on = adaptive is not False
            if not on or deep is not None:  # a caller that chose deep or not has already chosen the effort
                out = self._recall(user_id, query, agent_id, top_k, return_candidates, deep, keep_on_decline,
                                   rerank_first=self._rerank_first_pass())
            else:
                out = self._adaptive_recall(user_id, query, agent_id, top_k, return_candidates, keep_on_decline, cfg)
        finally:
            modes.reset(token)
            _PARTITIONS.reset(part_token)
        return out

    @staticmethod
    def _rerank_first_pass():
        """recall.rerank.first: re-rank the candidates with the cross-encoder before the answer check reads them
        (not only in the adaptive retry). true: every recall; "chat": only when the top candidates are mostly
        messages between named people (_chat_memories); false: never. Off by default (eval/results/ranking)."""
        v = (settings.get("recall.rerank", {}) or {}).get("first", False)
        return "chat" if str(v).strip().lower() == "chat" else bool(v)

    _NOT_CHAT_SPEAKERS = {"user", "assistant", "human", "me", "ai", "system", "bot", "agent"}

    @classmethod
    def _chat_memories(cls, memories, share=0.5):
        """Whether at least `share` of these memories were said by a named person (a speaker recorded at store time
        that is not the user or an assistant): a conversation between people, where the re-ranker helps
        (LoCoMo), rather than user / assistant turns, where it does not (LongMemEval; eval/results/ranking)."""
        if not memories:
            return False
        named = sum(1 for m in memories if (memory_speaker(m) or "").strip().lower() not in cls._NOT_CHAT_SPEAKERS | {""})
        return named >= share * len(memories)

    @staticmethod
    def adaptive_config(profile=None):
        """
        profile "cautious_lite": the settings under recall.adaptive.cautious_lite (that mode's retry: re-rank, read
        10, no deep recall, on decline only), whatever recall.adaptive.enabled says.
        recall.adaptive: spend more effort only on recalls that need it. A normal recall runs first; it is retried
        once, reading `limit` memories with deep recall, when
          on_decline   it declined although the answer check read its memories (not: no match, or a question
                       about someone memory has never heard of): the reader then also reads memories
                       top_k+1 .. limit, so an answer further down can be found; the answer check still decides;
          trust_below  it answered, but the top memory's trust score is below this (needs a fitted trust model;
                       null: never): the caller gets `limit` memories, re-ranked, instead of top_k.
        rerank_first: the retry re-ranks the candidates before the answer check reads them, instead of only
                      reading further down the first ranking.
        A retry that declines returns the first recall unchanged, so a retry never turns an answer into a decline. The result's "adaptive" field says what
        happened. No LLM calls either way; a retry costs one more recall (about 0.5 s on CPU with deep recall).
        """
        c = settings.get("recall.adaptive", {}) or {}
        if profile is not None:
            c = {"limit": 10, "deep": False, "on_decline": True, "trust_below": None, "rerank_first": True,
                 **(c.get(profile) or {}), "enabled": True}
        tb = c.get("trust_below")
        return {"enabled": bool(c.get("enabled", False)), "limit": int(c.get("limit", 20)),
                "deep": bool(c.get("deep", True)), "on_decline": bool(c.get("on_decline", True)),
                "trust_below": None if tb is None else float(tb), "rerank_first": bool(c.get("rerank_first", False))}

    @staticmethod
    def _escalation_reason(out, cfg):
        """Why a first recall should be retried with more effort, or None."""
        if out["status"] == "ABSTAINED" and cfg["on_decline"] and (out["debug"].get("answer_check") is not None):
            return "declined"
        if out["status"] == "CONSISTENT" and cfg["trust_below"] is not None and out["memories"]:
            t = out["memories"][0].get("trust")
            if t is not None and t < cfg["trust_below"]:
                return "low_trust"
        return None

    _NAME_SPAN = re.compile(r"[A-Z][\w'\u2019.&-]*(?:(?:\s+(?:of|the|de|da|del|di|du|von|van|der|la|le|and|y|on|upon)"
                            r")*\s+[A-Z][\w'\u2019.&-]*)*")
    _LIST_MARK = re.compile(r"^\s*(?:\d+[.)]|[-*\u2022])\s+")

    @classmethod
    def _names(cls, text):
        """Capitalised spans as written ("The Marriage of Figaro", "Thomas Kyd"); a lone sentence-initial word drops."""
        text = cls._LIST_MARK.sub("", text or "")
        out = []
        for m in cls._NAME_SPAN.finditer(text):
            span = m.group(0).strip(" .,'\u2019")
            if m.start() == 0 and " " not in span:
                continue  # "The", "What", "Anna" at the start of a sentence: too often not a name
            if span.lower().startswith("the ") and m.start() == 0:
                span = span[4:]
            if span:
                out.append(span)
        return out

    @classmethod
    def _relation_words(cls, text):
        """What a statement says, without its names: "Universal Pictures is a subsidiary of Banco Santander." ->
        "is a subsidiary of"."""
        text = cls._LIST_MARK.sub("", text or "")
        for n in sorted(cls._names(text), key=len, reverse=True):
            text = text.replace(n, " ")
        text = re.sub(r"^\s*the\s+", " ", text, flags=re.I)
        return " ".join(re.findall(r"[a-z]+", text.lower()))

    def _multi_hop(self, user_id, agent_id, query, resolved, top_k, q_vec=None):
        """
        recall.multi_hop (LLM-free bridge hop): "Where was the author of X born?" -- the first search finds "The author
        of X is Y" but not "Y was born in Z", which shares no words with the question. The names the top `seeds`
        results add to the question become a second search (name + question); hits that mention the name take the
        last `slots` of the top_k places. Up to `rounds` rounds, for three-step chains. Older restated values are
        dropped as by recall.supersede.
        """
        cfg = settings.get("recall.multi_hop", {}) or {}
        slots = min(int(cfg.get("slots", 4)), max(top_k - 1, 0))
        if not cfg.get("enabled", False) or slots <= 0 or not resolved:
            return resolved
        keep = top_k - slots
        subject_only = cfg.get("subject_only", True)
        head, picked = list(resolved[:keep]), []
        seen = {m["id"] for m in head}
        known = {n.lower() for n in self._names(query)}
        frontier = resolved[:int(cfg.get("seeds", 3))]
        for _ in range(int(cfg.get("rounds", 2))):
            terms, source = [], {}
            for m in frontier:
                for n in self._names(m.get("content", "")):
                    if n.lower() not in known and n.lower() not in query.lower() and n not in terms:
                        terms.append(n)
                        source[n] = m.get("content", "")
            terms = terms[:int(cfg.get("terms", 4))]
            if not terms:
                break
            known |= {t.lower() for t in terms}
            found = []
            for term in terms:
                q2 = f"{term} {query}"
                # facts about the name ("Verdi plays the drums", "The capital of Austria is ...") first; with
                # subject_only (default) the others are dropped: chat lines start "[date] Speaker:", and pulling in
                # every line that mentions a name cost LoCoMo recall (eval/results/memoryagentbench/multihop-dev)
                about_re = re.compile(rf"^(?:the\s+[\w\s'\u2019-]{{1,40}}?\s+of\s+(?:the\s+)?)?{re.escape(term.lower())}\b")
                is_about = lambda h: bool(about_re.match(  # noqa: E731
                    self._LIST_MARK.sub("", h.get("content") or "").lower().lstrip()))
                if subject_only and cfg.get("fast", True):
                    # fast path (5 Dec): a fact about the name contains the name, so a keyword search for the name
                    # finds it; keep the lines about it, then score only those against the question's own vector
                    # (no new embedding, no vector search). In chats nothing passes the filter, so this costs one
                    # keyword search per name.
                    cands = [h for part in _parts(user_id)
                             for h in self.episodic.search(part, term, agent_id=agent_id,
                                                           limit=int(settings.get("recall.candidate_pool", 200)))
                             if h["id"] not in seen and is_about(h)]
                    if not cands:
                        continue
                    self._attach_semantic_scores(q_vec, cands)
                    hits = self._score(cands, analyze_query(q2), agent_id)
                else:
                    cands = self._generate_candidates(user_id, q2, agent_id, self.semantic.embed(q2))
                    hits = [h for h in self._score(cands, analyze_query(q2), agent_id)
                            if h["id"] not in seen and term.lower() in (h.get("content") or "").lower()]
                    hits.sort(key=lambda h: not is_about(h))
                    if subject_only:
                        hits = [h for h in hits if is_about(h)]
                # not the same relation again ("X is a subsidiary of Y" -> "Y is a subsidiary of Z"): an AI chains
                # through it and answers Z to a one-step question
                rel = self._relation_words(source.get(term, ""))
                hits = [h for h in hits if self._relation_words(h.get("content") or "") != rel]
                for h in hits[:int(cfg.get("per_term", 2))]:
                    h["found_by"] = "multi_hop"
                    seen.add(h["id"])
                    found.append(h)
            if not found:
                break
            picked += found
            frontier = found
        if not picked:
            return resolved
        merged = self._drop_superseded(head + picked, None)
        merged_ids = {m["id"] for m in merged}
        head = [m for m in head if m["id"] in merged_ids]
        picked = [m for m in picked if m["id"] in merged_ids][:slots]
        ids = {m["id"] for m in head + picked}
        return head + picked + [m for m in resolved[keep:] if m["id"] not in ids]

    def _chain(self, user_id, agent_id, question, q_vec, checker, threshold):
        """
        recall.chain (off by default): answers a nested question ("Who founded the company that developed Super Mario
        Bros.?") by following facts name by name, never with the middle of the chain. Returns None when the question
        is not nested or no memory mentions its names (the usual answer stands), else {"answer": None or {"text",
        "margin"}, "path": [memories, the answer's fact first]}: with no answer the recall declines.
        """
        from backend.brain.features import chain as ch
        cfg = settings.get("recall.chain", {}) or {}
        want = min(ch.depth(question), 3)
        if not ch.enabled(cfg) or want < 2 or checker is None:
            return None
        per_name, n_seeds = int(cfg.get("per_name", 8)), int(cfg.get("seeds", 3))
        pool = int(cfg.get("pool", 500))
        raw, fresh, dropped = {}, {}, {}

        def about(term):
            """The memories that mention the name, newest value only (recall.supersede's loose rule among them)."""
            if term not in raw:
                hits = {h["id"]: h for part in _parts(user_id)
                        for h in self.episodic.search(part, term, agent_id=agent_id, limit=pool)
                        if ch.mentions(term, ch.text(h)) and memory_speaker(h) is None and ch.is_statement(ch.text(h))}
                hits = sorted(hits.values(), key=lambda h: (float(h.get("timestamp") or 0), str(h["id"])))
                drop = superseded(hits, text_of=ch.text, loose=True,
                                  value_guard=bool((settings.get("recall.supersede", {}) or {}).get("value_guard", True)))
                raw[term] = hits
                dropped[term] = {hits[i]["id"] for i in drop}
                fresh[term] = [h for i, h in enumerate(hits) if i not in drop]
                self._attach_semantic_scores(q_vec, fresh[term])
            return fresh[term]

        def top(term):
            return sorted(about(term), key=lambda h: -float(h.get("semantic_score") or 0))[:per_name]

        def stale(m):  # a later memory about one of its names restates it with a new value
            for n in self._names(ch.text(m)):
                about(n)
                if m["id"] in dropped[n]:
                    return True
            return False

        names = ch.anchors(question, self._names(question), lambda a: bool(about(a)))
        if not names:
            return None
        asked = {a.lower() for a in names}

        def read(paths, chained):
            if not paths:
                return []
            ctx = [" ".join(ch.text(m) for m in p) if chained else ch.text(p[-1]) for p in paths]
            return [(r["margin"], r["answer"], p) for r, p in zip(checker.check(question, ctx), paths)]

        def extend(paths):
            out, seen = [], set()
            for p in paths:
                used = set(asked) | {n.lower() for m in p[:-1] for n in self._names(ch.text(m))}
                for b in self._names(ch.text(p[-1])):
                    if b.lower() in used or b.lower() in question.lower():
                        continue
                    for m in top(b):
                        key = tuple(x["id"] for x in p) + (m["id"],)
                        if key in seen or any(m["id"] == x["id"] for x in p) \
                                or any(ch.mentions(a, ch.text(m)) for a in names):  # back to the name asked about
                            continue
                        seen.add(key)
                        out.append(p + [m])
            return out

        seeds = []
        for a in names:  # the first facts the reader finds most answer-like, per name in the question
            seeds += [p for _, _, p in sorted(read([[m] for m in top(a)], False), key=lambda x: -x[0])[:n_seeds]]
        level = read(extend(seeds), True)
        for _ in range(want - 2):
            usable = [x for x in sorted(level, key=lambda x: -x[0]) if not any(stale(m) for m in x[2])]
            level = read(extend([p for _, _, p in usable[:n_seeds]]), True)
        t = float(cfg["threshold"]) if cfg.get("threshold") is not None else threshold
        for margin, answer, p in sorted(level, key=lambda x: -x[0]):
            if margin < t:
                break
            if ch.answer_in_last(answer, [ch.text(m) for m in p]) and not any(stale(m) for m in p):
                return {"answer": {"text": answer.strip(), "margin": round(margin, 3)}, "path": p[::-1]}
        return {"answer": None, "path": []}

    def _split(self, user_id, agent_id, question, checker, threshold):
        """
        recall.split (off by default): a nested question is answered one lookup at a time. The splitter model marks
        the innermost phrase ("the company that makes the Model 3"); the reader answers it from the newest stated
        facts about the names in it; the answer takes the phrase's place and the question is read again, until no
        phrase is marked. Returns None when nothing is marked or the names have no stated facts (the usual answer
        stands), else {"answer": None or {"text", "margin"}, "path": [memories, the answer's fact first]}: with no
        answer the recall declines.
        """
        from backend.brain.features import chain as ch, splitter as sp
        cfg = settings.get("recall.split", {}) or {}
        if checker is None or not sp.enabled(cfg):
            return None
        first = sp.split(question, cfg)
        if first[0] is None or (cfg.get("whole_question", True) and sp.whole_question(question, first[0])):
            return None
        per_name, width, max_steps = int(cfg.get("per_name", 12)), int(cfg.get("beams", 2)), int(cfg.get("steps", 3))
        pool, step_t = int(cfg.get("pool", 500)), float(cfg.get("step_threshold", 0.0))
        t = float(cfg["threshold"]) if cfg.get("threshold") is not None else threshold

        def forms(ph, person):
            """How a step is asked: "Who is ...?" when the model says the phrase is a person (who: model)."""
            mode = cfg.get("who", "model")
            if mode == "model":
                return [("Who is %s?" if person else "What is %s?") % ph]
            return ["What is %s?" % ph] + (["Who is %s?" % ph] if mode is True or mode == "both" else [])
        guard = bool((settings.get("recall.supersede", {}) or {}).get("value_guard", True))
        fresh = {}

        def about(term):
            """The stated facts that mention the name, newest value only (recall.supersede's loose rule among them)."""
            if term not in fresh:
                hits = {h["id"]: h for part in _parts(user_id)
                        for h in self.episodic.search(part, term, agent_id=agent_id, limit=pool)
                        if ch.mentions(term, ch.text(h)) and memory_speaker(h) is None and ch.is_statement(ch.text(h))}
                hits = sorted(hits.values(), key=lambda h: (float(h.get("timestamp") or 0), str(h["id"])))
                texts = [ch.text(h) for h in hits]
                # an update: recall.supersede's loose rule (unless a name was "replaced" by a number), or the same
                # sentence with one name or number changed
                drop = {i for i, j in replaced_by(hits, text_of=ch.text, loose=True, value_guard=guard).items()
                        if sp.kinds_agree(texts[i], texts[j])} if cfg.get("loose", True) else set()
                if cfg.get("same_sentence", True):
                    drop |= {i for i in range(len(hits)) if any(sp.same_but_value(texts[i], texts[j])
                                                                for j in range(i + 1, len(hits)))}
                fresh[term] = [h for i, h in enumerate(hits) if i not in drop]
            return fresh[term]

        def read(ask, text, extra=()):
            """(margin, answer, memory) for each distinct answer the reader finds, best first."""
            names = ch.anchors(text, list(extra) + sp.names_in(text, self._names), lambda a: bool(about(a)))
            if not names:
                return None
            vec = self.semantic.embed(ask[0])
            mems = {}
            for n in names:
                cand = [dict(h) for h in about(n)]
                self._attach_semantic_scores(vec, cand)
                for h in sorted(cand, key=lambda h: -float(h.get("semantic_score") or 0))[:per_name]:
                    mems.setdefault(h["id"], h)
            mems = list(mems.values())
            ctx, best = [ch.text(m) for m in mems], {}
            for q in ask:
                for r, m in zip(checker.check(q, ctx), mems):
                    a = (r["answer"] or "").strip(" .,")
                    key = sp.norm(a)
                    if not key or key in sp.norm(text) or any(key == sp.norm(n) for n in names):
                        continue  # nothing found, or the reader handed back a name the question already has
                    if key not in best or r["margin"] > best[key][0]:
                        best[key] = (float(r["margin"]), a, m)
            return sorted(best.values(), key=lambda x: -x[0])

        beams, done = [(question, first, [], [], ())], []     # question now, its phrase, path, margins, names so far
        for step in range(max_steps + 1):
            nxt = []
            for cur, (ph, person), path, margins, carried in beams:
                if ph is None:
                    found = read([cur], cur, carried)
                    for margin, answer, m in (found or [])[:1]:
                        if margin >= t and not any(m["id"] == x["id"] for x in path):
                            done.append((margins + [margin], answer, path + [m]))
                    continue
                if step == max_steps:
                    continue
                found = read(forms(ph, person), ph, carried)
                if found is None and step == 0:
                    return None   # the names have no stated facts (a chat, or lower case): leave the question alone
                for margin, answer, m in (found or [])[:width]:
                    if margin < step_t or any(m["id"] == x["id"] for x in path):
                        continue
                    after = sp.substitute(cur, ph, answer) if cfg.get("lead_sentence", True) \
                        else cur.replace(ph, answer, 1)
                    nxt.append((after, sp.split(after, cfg), path + [m], margins + [margin], (sp.as_name(answer),)))
            beams = nxt
            if not beams:
                break
        if not done:
            return {"answer": None, "path": []}
        rank = {"min": min, "sum": sum, "final": lambda ms: ms[-1]}[cfg.get("score", "sum")]
        margins, answer, path = max(done, key=lambda d: rank(d[0]))
        return {"answer": {"text": answer, "margin": round(margins[-1], 3)}, "path": path[::-1],
                "steps": [round(x, 3) for x in margins]}

    @staticmethod
    def _nested_guard(question):
        """recall.nested_guard (on): no top-level answer to a question whose wording chains facts, unless recall.split
        or recall.chain is on (they answer it from a chain, or decline)."""
        from backend.brain.features import chain as chain_rules
        from backend.brain.features import splitter
        if not (settings.get("recall.nested_guard", {}) or {}).get("enabled", False):
            return False
        if splitter.enabled(settings.get("recall.split", {}) or {}) or chain_rules.enabled(settings.get("recall.chain", {}) or {}):
            return False
        return chain_rules.nested(question)

    @staticmethod
    def _drop_superseded(resolved, as_of):
        """recall.supersede (on by default since 4 Dec 2026): among the top candidates, drop a memory that a later one restates
        with a new value ("X was developed by Apple" -> later "X was developed by Boeing"), so the reader and the
        caller's AI see only the newer value; the next candidates move up. Not with an "as of" time, which needs the
        value that held then."""
        cfg = settings.get("recall.supersede", {}) or {}
        if as_of or not resolved:
            return resolved
        window = int(cfg.get("window", 50))
        loose, guard = bool(cfg.get("loose", True)), bool(cfg.get("value_guard", True))
        if cfg.get("enabled", False):
            drop = superseded(resolved[:window], loose=loose, value_guard=guard)
            if drop:
                resolved = [m for i, m in enumerate(resolved[:window]) if i not in drop] + resolved[window:]
        if (settings.get("recall.fold_duplicates", {}) or {}).get("enabled", False):
            resolved = RecallEngine._fold_duplicates(resolved, window)
        if cfg.get("enabled", False) and cfg.get("mark_loose", False) and not loose:
            RecallEngine._mark_replaced(resolved[:window], guard)
        return resolved

    @staticmethod
    def _fold_duplicates(resolved, window):
        """recall.fold_duplicates (off by default): a memory that repeats an earlier-ranked one word for word (case,
        spacing and punctuation around words ignored; same speaker) is folded into it, so one fact said three times takes
        one of the served slots, not three. The kept memory lists the folded ones and when the words were last said."""
        kept, seen, out = {}, {}, []
        for i, m in enumerate(resolved):
            if i >= window:
                out.append(m)
                continue
            key = (fold_key(m.get("content")), memory_speaker(m) or "")
            if not key[0]:
                out.append(m)
                continue
            first = seen.get(key)
            if first is None:
                seen[key] = m
                out.append(m)
                continue
            rep = first.setdefault("repeats", {"ids": [], "last_said": float(first.get("timestamp") or 0)})
            if m["id"] not in rep["ids"]:
                rep["ids"].append(m["id"])
            rep["last_said"] = max(rep["last_said"], float(m.get("timestamp") or 0))
        return out

    @staticmethod
    def _mark_replaced(top, value_guard):
        """recall.supersede.mark_loose (off by default): while dropping uses the strict rule, the loose rule only marks a
        memory a later one probably replaces ("Service X listens on port 8080" / later "... on port 9090"). The marked
        memory is still served, with the newer one named, so a wrong match never removes the right answer."""
        for i, j in replaced_by(top, loose=True, value_guard=value_guard).items():
            top[i]["may_be_replaced_by"] = {"id": top[j]["id"], "timestamp": top[j].get("timestamp")}

    def _adaptive_recall(self, user_id, query, agent_id, top_k, return_candidates, keep_on_decline, cfg):
        first = self._recall(user_id, query, agent_id, top_k, return_candidates, None, keep_on_decline, record=False,
                             rerank_first=self._rerank_first_pass())
        reason = self._escalation_reason(first, cfg) if cfg["limit"] > top_k or cfg["deep"] or cfg.get("rerank_first") \
            else None
        chosen, info = first, {"escalated": False}
        if reason is not None:
            retry = self._recall(user_id, query, agent_id, max(top_k, cfg["limit"]), return_candidates,
                                 True if cfg["deep"] else None, keep_on_decline, record=False,
                                 rerank_first=bool(cfg.get("rerank_first")))
            info = {"escalated": True, "reason": reason, "first_status": first["status"],
                    "first_latency_ms": first["latency_ms"], "used": "first"}
            if retry["status"] == "CONSISTENT":  # a retry that declines never replaces the first recall
                chosen, info["used"] = retry, "retry"
                retry["latency_ms"] = round(first["latency_ms"] + retry["latency_ms"], 1)
            else:
                first["latency_ms"] = round(first["latency_ms"] + retry["latency_ms"], 1)
        for op in chosen.pop("_record"):  # only the returned recall is logged and reinforces its memories
            op()
        for r in (first, chosen):
            r.pop("_record", None)
        chosen["adaptive"] = info
        return chosen

    def _recall(self, user_id, query, agent_id="default_agent", top_k=5, return_candidates=False, deep=None,
                keep_on_decline=None, record=True, rerank_first=False):
        """
        deep: True reads the candidates with the re-ranker (recall.rerank: better on questions whose
        answer is spread over several memories, slower); False never; None follows the config.
        record: False defers the writes (recall log, reinforcement) to result["_record"], a list of
        callables, so an adaptive recall can run twice and record only the result it returns.
        rerank_first: the re-ranker (recall.rerank) reorders the candidates BEFORE the answer check reads
        them, so a memory the first ranking put just out of reach can be read (adaptive retry option).
        """
        ops = []
        from .reasoning_engine import ReasoningEngine
        from .truth_engine import TruthEngine
        t0 = time.time()

        asked = query
        query = user_perspective(query, self._NOT_PEOPLE, lambda name: any(self.episodic.has_speaker(part, name) for part in _parts(user_id)))
        # "does she work" -> "do I work" (recall.user_perspective)
        effective_query, alias_sources = self._resolve_aliases(user_id, query, agent_id)
        aliases = [effective_query] if effective_query != asked else []
        analysis = analyze_query(effective_query)
        q_vec = self.semantic.embed(effective_query)

        candidates = self._generate_candidates(user_id, effective_query, agent_id, q_vec)
        ranked = promote_updates(self._score(candidates, analysis, agent_id, alias_sources), effective_query)  # recall.updates
        all_scored = list(ranked)

        truth = TruthEngine()
        as_of = None
        if (settings.get("recall.as_of", {}) or {}).get("enabled", False):  # "Where did I work in 2024?"
            from backend.brain.features.as_of import parse as parse_as_of, pending_now
            as_of = parse_as_of(effective_query)
            if as_of is None:  # recall.as_of.future_starts: "Where do I work?" before an announced new job begins
                as_of = pending_now(effective_query, ranked[:50], time.time())
        resolved = truth.resolve(ranked, as_of=as_of)

        # Multi-hop: pull in facts about an entity the top memories point to;
        # rank them above the source only if they answer the asked relation better.
        sources = resolved[:2]
        hops = ReasoningEngine().identify_multi_hop_opportunities(sources, analysis)
        if hops and sources:
            src = sources[0]
            source_ids = {m["id"] for m in sources}
            known = {r["id"]: r for r in ranked}
            for hop_target in hops:
                target_id = norm_id(hop_target)
                hop_cands = self._generate_candidates(user_id, hop_target, agent_id, q_vec)
                for h in self._score(hop_cands, analysis, agent_id)[:20]:
                    if h["id"] in source_ids:
                        continue
                    mentions = any(entity_matches(target_id, e) for e in capitalised_entities(h.get("content", ""))) \
                        or any(entity_matches(target_id, s.get("entity", "")) for s in memory_slots(h))
                    if not mentions:
                        continue
                    better = h["features"]["relation_match"] > src["features"]["relation_match"]
                    target = known.setdefault(h["id"], h)
                    if target is h:
                        ranked.append(h)
                    target["is_hop_result"] = better
                    target["relevance"] = max(target["relevance"], src["relevance"] * (1.01 if better else 0.99))
            ranked.sort(key=lambda x: x["relevance"], reverse=True)
            resolved = truth.resolve(ranked, as_of=as_of)
        resolved = self._drop_superseded(resolved, as_of)
        # recall.preferences: for "recommend / suggest" questions, the person's own like/dislike statements that the
        # search already ranked near the top move to the front (no new search; never the assistant's turns)
        from backend.brain.features import preferences
        resolved = preferences.lift(asked, resolved, memory_speaker)

        # Abstain when the best candidate's relevance (which includes the answer-level
        # attribution features) is below the learned threshold, or the configured override.
        override = settings.get("recall.abstain_threshold")
        threshold = float(override) if override is not None else Ranker.threshold()
        # One abstention mechanism at a time: the answer-level check reads the served
        # memories when it is available; otherwise the relevance threshold decides.
        answer_check = None
        # keep_on_decline (per request; None = recall.keep_results_on_decline, off by default): a decline
        # still returns the ranked results (status ABSTAINED, answer None), so a caller that checks the
        # status can show them as low-confidence instead of nothing
        if keep_on_decline is None:
            keep_on_decline = settings.get("recall.keep_results_on_decline", False)
        keep_on_decline = bool(keep_on_decline)
        checker = AnswerChecker.from_config()
        if as_of and checker is not None:  # the time already chose the memory; the reader reads the question without it
            checker = _TimelessReader(checker, as_of)
        outsider = self._unknown_person(asked, all_scored)
        # recall.aggregation_check: for counting / ordering / time-between questions, whether the memories
        # support every event the question presupposes. mode "decide": that alone answers or declines.
        # mode "rescue" (the default when enabled): it only turns a decline of the usual path into an answer,
        # further down; it never declines anything itself.
        agg_mode = aggregation_check.config()["mode"]
        aggregation = self._aggregation_check(asked, resolved) if resolved and not outsider and agg_mode == "decide" else None
        if outsider:
            status, final = "ABSTAINED", []
        elif not resolved:
            status, final = "NO_MATCH", []
        elif aggregation is not None:
            status = "CONSISTENT" if aggregation["supported"] else "ABSTAINED"
            final = resolved[:top_k] if (aggregation["supported"] or keep_on_decline) else []
        elif checker is not None:
            if rerank_first is True or (rerank_first == "chat" and self._chat_memories(resolved[:max(top_k, 10)])):
                resolved = self._rerank(asked, resolved, 0, user_id, agent_id)
            resolved = self._bridge(asked, resolved, top_k, q_vec, all_scored)
            resolved = self._multi_hop(user_id, agent_id, effective_query, resolved, top_k, q_vec)
            final = resolved[:top_k]
            t = checker.threshold()
            if modes.current() == "helpful":
                # helpful: accept a slightly less confident reader span (recall.helpful_threshold_offset); answers more
                # clear questions the reader is unsure of in texting-style memories, and a few more trick questions
                t -= float(settings.get("recall.helpful_threshold_offset", 0.8) or 0)
            accept, subject = self._subject_contrast(checker, asked, all_scored)
            conflicts = (settings.get("recall.answer_conflicts", {}) or {})
            min_read = int(conflicts.get("read", 3)) if conflicts.get("enabled", True) else 1
            speakers = list(dict.fromkeys(sp for sp in (memory_speaker(m) for m in all_scored[:200]) if sp))
            named = [sp for sp in speakers if re.search(rf"\b{re.escape(sp)}\b", asked, re.I)]
            person = named[0] if len(named) == 1 and len(speakers) > 1 and named[0].lower() not in self._ROLE_NAMES else None
            read, best, answered = self._read_until_answer(checker, asked, final, t, accept, min_read, speakers, person)  # the reader keeps the question as asked
            cert = checker.certificate() if hasattr(checker, "certificate") else None  # custom checkers may omit it
            answer_check = {"model": checker.model_name, "threshold": t, "best_margin": round(best, 3),
                            "read": len(read), "guarantee": cert["statement"] if cert else None,
                            # best margin among answers the rules accept (-100: none): what the threshold acts on
                            "counted_margin": round(max((m["answer_margin"] for m in read if m.get("_counts")), default=-100.0), 3),
                            "subject": subject,
                            "rejected_as_about_someone_else": [m["id"] for m in read if not m.get("_answer_ok") and
                                                               m.get("subject_contrast") is not None],
                            # recall.answer_check.relation_conflict: read, answer-like, but the wrong kind of fact
                            "wrong_relation": [m["id"] for m in read if m.get("answer_wrong_relation")
                                               and m.get("answer_margin", -100) >= t]}
            if answered:
                # recall.answer_check.verify: the memory the reader answered from must actually answer the question
                verifier = answer_verify.AnswerVerifier.from_config()
                if verifier is not None:
                    accepted = [m for m in read if m.get("_answer_ok")]
                    scores = verifier.scores(asked, [answer_verify.premise(m.get("content", ""), reader_speaker(m))
                                                     for m in accepted])
                    vt = answer_verify.config()["threshold"]
                    for m, sc in zip(accepted, scores):
                        m["answer_verified"] = round(sc, 5)
                        if sc < vt:
                            m["_answer_ok"] = False  # the best-answer pick and the receipt skip it
                    answer_check["verify"] = {"model": verifier.model_name, "threshold": vt,
                                              "scores": {m["id"]: round(sc, 5) for m, sc in zip(accepted, scores)}}
                    if accepted and not any(sc >= vt for sc in scores):
                        answered = False
                        answer_check["unverified"] = [m["id"] for m in accepted]
            status = "CONSISTENT" if answered else "ABSTAINED"
            if status == "ABSTAINED":
                inferred = self._answer_by_inference(checker, asked, resolved[:3], t)
                if inferred is not None:
                    status, answer_check["inferred_from"] = "CONSISTENT", inferred["id"]
                    final = [inferred] + [m for m in resolved[:top_k] if m["id"] != inferred["id"]][: top_k - 1]
            if status == "ABSTAINED" and self._needs_calculation(asked) and not answer_check["rejected_as_about_someone_else"] \
                    and resolved[0]["relevance"] >= threshold:
                # recall.answer_check.calculation_questions: "how many times ...", "how long since ..." are
                # answered by counting or subtracting across memories, never by a phrase inside one, so
                # the reader cannot confirm them. The relevance threshold decides instead, and the
                # result says the answer still has to be worked out.
                status, final, answer_check["needs_calculation"] = "CONSISTENT", resolved[:top_k], True
            if status == "ABSTAINED":
                final = resolved[:top_k] if keep_on_decline else []
            elif (settings.get("recall.answer_check", {}) or {}).get("rerank", False):
                # memories in which the reader found an answer first (stable: keeps relevance order within)
                final = sorted(final, key=lambda m: not m.get("_answer_ok"))
            if status == "CONSISTENT" and not answer_check.get("inferred_from"):
                final = resolve_answer_conflicts(final, asked)  # recall.answer_conflicts: later answer first
            if as_of is None and not outsider:
                # recall.chain: a nested question is answered from the end of a chain of facts, or declined; never
                # with the middle of the chain ("Nintendo" for "Who founded the company that developed Super Mario Bros.?")
                # recall.split (its own model marks the phrase to look up first) goes before recall.chain (wording rules)
                chained = self._split(user_id, agent_id, asked, checker,
                                      float((settings.get("recall.split", {}) or {}).get("threshold") or 0.0))
                if chained is None:
                    chained = self._chain(user_id, agent_id, asked, q_vec, checker,
                                          float((settings.get("recall.chain", {}) or {}).get("threshold") or 0.0))
                if chained is not None:
                    answer_check["chain"] = {"answer": chained["answer"], "path": [m["id"] for m in chained["path"]]}
                    if chained.get("steps"):
                        answer_check["chain"]["steps"] = chained["steps"]  # recall.split: reader margin per lookup
                    if chained["answer"]:
                        known = {m["id"]: m for m in resolved}
                        new = [m for m in chained["path"] if m["id"] not in known]
                        if new:
                            self._attach_semantic_scores(q_vec, new)
                            self._score(new, analysis, agent_id)  # relevance and features, as every served memory
                        chained["path"] = [known.get(m["id"], m) for m in chained["path"]]
                        ids = {m["id"] for m in chained["path"]}
                        for m in chained["path"]:
                            m["found_by"] = "chain"
                        chained["path"][0]["_answer_ok"] = True
                        status = "CONSISTENT"
                        final = (chained["path"] + [m for m in resolved if m["id"] not in ids])[:top_k]
                    else:
                        status = "ABSTAINED"
                        final = resolved[:top_k] if keep_on_decline else []
        elif resolved[0]["relevance"] < threshold:
            status, final = "ABSTAINED", (resolved[:top_k] if keep_on_decline else [])
        else:
            status, final = "CONSISTENT", resolved[:top_k]

        if status == "ABSTAINED" and agg_mode == "rescue" and resolved and not outsider:
            # Held-out LongMemEval: deciding these questions outright refused more real questions than it
            # caught traps, while rescuing the usual path's declines cut wrong refusals 78 -> 55 of 470 with
            # no unanswerable question answered (eval/results/aggregation_check/README.md).
            rescue = self._aggregation_check(asked, resolved)
            if rescue is not None and rescue["supported"]:
                rescue["rescued"] = True
                aggregation, status, final = rescue, "CONSISTENT", resolved[:top_k]
        computed = None
        agg_cfg = aggregation_check.config()
        if status == "CONSISTENT" and resolved and not outsider and agg_cfg["enabled"] and agg_cfg["compute"]:
            # recall.aggregation_check.compute: for time-between and ordering questions, work the answer out from
            # the memories the check verified (exact dates, shown in the receipt); never changes the decision
            basis = aggregation
            if basis is None:
                parsed = aggregation_check.presuppositions(asked)
                if parsed is not None and parsed["kind"] in ("time_between", "ordering"):
                    basis = self._aggregation_check(asked, resolved)
            computed = aggregation_check.compute(basis, {m["id"]: m for m in resolved}, agg_cfg["compute_min_support"])

        if status == "CONSISTENT" and answer_check is not None and self._as_of_cutoff(as_of, final) is not None \
                and (settings.get("recall.as_of", {}) or {}).get("decline_without_answer", True) \
                and any(m.get("_answer_ok") for m in final) and self._best_answer(final, final, asked, as_of=as_of) is None:
            # recall.as_of: every answer the reader found was said after the time asked about ("Revolut", said in 2021,
            # for "What bank was I using in 2019?"). Declined, not "answered" with no answer (dogfooding, 6 Dec 2026)
            status, answer_check["as_of_no_answer"] = "ABSTAINED", as_of.get("phrase") or True
            final = resolved[:top_k] if keep_on_decline else []
        if status == "CONSISTENT":
            # recall.second_pass and recall.rerank: applied after the answer-or-decline
            # decision, so they cannot change it
            final = self._after_decision(user_id, agent_id, asked, final, resolved, {r["id"] for r in ranked},
                                         q_vec, analysis, top_k, deep, as_of=as_of)

        recall_id = uuid.uuid4().hex
        ops.append(lambda: self.recall_log.log(recall_id, user_id, all_scored))
        ops.append(lambda: self.recall_log.log_query(recall_id, user_id, agent_id, asked))
        if answer_check is not None:
            read_ids = [m["id"] for m in read]
            ops.append(lambda: self.recall_log.log_answer_check(recall_id, user_id, answer_check["model"],
                                                                answer_check["counted_margin"], read_ids))
        used = list(final) if status == "CONSISTENT" else []  # kept-on-decline results were not used
        ops.append(lambda: self._reinforce(used))

        memories = []
        for m in final:
            out = {k: v for k, v in m.items() if k not in _INTERNAL_KEYS}
            out["explain"] = {k: round(v, 3) for k, v in m.get("features", {}).items()}
            out["relevance"] = round(m["relevance"], 4)
            if isinstance(out.get("metadata"), str):
                try:
                    out["metadata"] = json.loads(out["metadata"])
                except ValueError:
                    pass
            resolved_text = self._with_dates(out)
            if resolved_text != out.get("content"):
                out["content_resolved"] = resolved_text  # memory.resolve_dates: "yesterday [7 May 2023]"
            out["receipt"] = self._memory_receipt(out)
            memories.append(out)
        self._attach_context_turns(user_id, agent_id, memories)
        fresh = settings.get("recall.freshness", {}) or {}
        if fresh.get("enabled", True):
            freshness.annotate([f for m in memories for f in m["receipt"]["facts"]], self.episodic.db_path,
                               user_id, agent_id, time.time(), float(fresh.get("prior_events", 1.0)),
                               float(fresh.get("prior_days", 365.0)))
        for m in memories:  # calibrated P(this memory answers), when a fitted trust model is installed
            m["trust"] = trust.score(m)

        answer = self._best_answer(final, memories, asked, as_of=as_of) if status == "CONSISTENT" else None
        chained = (answer_check or {}).get("chain") or {}
        if status == "CONSISTENT" and chained.get("answer") and chained["path"][0] in {m.get("id") for m in memories}:
            # recall.chain: the answer is read from the last fact of the chain; the receipt lists the chain, answer first
            answer = {**chained["answer"], "memory_id": chained["path"][0], "chain": chained["path"]}
        elif answer is not None and as_of is None and self._nested_guard(asked):
            # recall.nested_guard: one memory cannot answer "Who founded the company that developed X?"; its answer is
            # the middle of the chain or a guess. The memories are still served; the caller recalls one step at a time.
            answer = None
            if answer_check is not None:
                answer_check["answer_withheld"] = "nested question: recall the inner question first, then the next"
        if answer is not None and answer_check is not None:
            answer_check["answer_memory"] = answer["memory_id"]  # the receipt names the memory the answer came from
        result = {
            "recall_id": recall_id,
            "intent": self.classify_query(analysis),
            "status": status,
            "answer": answer,
            "memories": memories,
            "receipt": self._recall_receipt(status, resolved, final, threshold, answer_check, outsider, aggregation),
            "debug": {
                "aliases": aliases,
                "read_as": query if query != asked else None,
                "promoted_updates": [{"memory": m["id"], "update_of": m["update_of"], "shared": m.get("update_shared_words")}
                                     for m in all_scored[:5] if m.get("update_of") is not None],
                "query_entities": analysis["strong_entities"],
                "candidates": len(all_scored),
                "threshold": round(threshold, 4),
                "top_relevance": round(resolved[0]["relevance"], 4) if resolved else None,
                "model": Ranker.model().get("source", ""),
                "answer_check": answer_check,
                "aggregation_check": aggregation,
                "mode": modes.current(),
            },
            "latency_ms": round((time.time() - t0) * 1000, 1),
        }
        if computed is not None:
            result["computed_answer"] = computed
            result["receipt"]["computed"] = computed["working"]
        if memories:
            result["receipt"]["trust"] = memories[0].get("trust")
            result["receipt"]["trust_calibration"] = trust.trust_calibration()
            z = trust.logit(memories[0])
            if z is not None:  # feedback on this recall later labels it: deployment calibration data
                top_id = memories[0]["id"]
                ops.append(lambda: self.recall_log.log_trust(recall_id, user_id, top_id, z))
        if return_candidates:
            result["_candidates"] = all_scored
        if record:
            for op in ops:
                op()
        else:
            result["_record"] = ops
        return result

    _PERSON_IN_QUESTION = re.compile(
        r"\b(?:does|did|do|is|was|are|were|has|have|had|will|can|would)\s+([A-Z][a-z]+)\b|\b([A-Z][a-z]+)['’]s\b")
    _NOT_PEOPLE = {"I", "The", "What", "When", "Where", "Who", "Which", "How", "Why", "January", "February", "March",
                   "April", "May", "June", "July", "August", "September", "October", "November", "December", "Monday",
                   "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}

    # Counting occurrences, or the time between / since events. Not "how many employees ..." or
    # "how much rent ...": those are single facts the reader can find (and a trap if never said).
    _CALCULATION = re.compile(
        r"\bhow many times\b"
        r"|\bhow many (?:days|weeks|months|years) (?:passed|have passed|between|since|ago|apart|has it been)\b"
        r"|\bhow long (?:ago|has it been|since|passed|between)\b", re.I)

    # Questions whose answer is usually spread over several memories: lists, kinds, "what has X done",
    # two people, "in common". recall.rerank.auto makes these deep recalls.
    _SPREAD_OUT = re.compile(
        r"\bwhat (?:kinds?|types?|sorts?|activities|things|are some|events|hobbies|sports|books|places|countries|cities|"
        r"pets|items|ways|games|foods|songs|movies|shows|instruments|classes|plans)\b"
        r"|\b(?:what|which) .*\b(?:has|have|did) .* (?:done|tried|pursued|made|visited|attended|participated|bought|read|"
        r"watched|played|taken|learned|joined)\b|\bboth\b|\bin common\b|\b[A-Z][a-z]+ and [A-Z][a-z]+\b", re.I)

    @classmethod
    def _needs_deep(cls, query):
        return bool(cls._SPREAD_OUT.search(str(query or "")))

    @classmethod
    def _needs_calculation(cls, query):
        on = (settings.get("recall.answer_check", {}) or {}).get("calculation_questions", False)
        return bool(on and cls._CALCULATION.search(str(query or "")))

    @staticmethod
    def _aggregation_check(query, resolved):
        """
        recall.aggregation_check (features/aggregation_check.py). None when it is off, the entailment model
        is unavailable, or the question is not a counting / ordering / time-between question; otherwise
        {"kind", "supported", "claims", "model", "threshold", "needs_calculation": True, "read": memories read}.
        """
        cfg = aggregation_check.config()
        if not cfg["enabled"] or aggregation_check.presuppositions(query) is None:
            return None
        checker = aggregation_check.EntailmentChecker.from_config()
        if checker is None:
            return None
        memories = resolved[:cfg["memories"]]
        out = aggregation_check.check(checker, query, memories, cfg["threshold"],
                                      read=lambda m: without_other_people(m.get("content", ""), query),
                                      speaker=memory_speaker)
        if out is not None:
            out.update(model=checker.model_name, threshold=cfg["threshold"], needs_calculation=True, read=len(memories))
        return out

    def _unknown_person(self, query, candidates):
        """
        recall.unknown_person_check: a question about a named person ("Where does Morgan work?",
        "What is Quinn's dog?") whom no candidate memory mentions and who never spoke cannot be
        answered from memory — returning the user's own facts would misattribute them. Returns the
        name, or None. Only person-like wording triggers it (not "my favourite Netflix show").
        """
        if not (settings.get("recall.unknown_person_check", {}) or {}).get("enabled", True):
            return None
        names = {a or b for a, b in self._PERSON_IN_QUESTION.findall(query)} - self._NOT_PEOPLE
        if not names:
            return None
        known_text = " ".join(c.get("content", "") for c in candidates[:200]).lower()
        speakers = {(memory_speaker(c) or "").lower() for c in candidates[:200]}
        for name in sorted(names):
            if name.lower() not in speakers and not re.search(rf"\b{re.escape(name.lower())}\b", known_text):
                return name
        return None

    @staticmethod
    def _answer_by_inference(checker, query, memories, threshold):
        """
        Implicit facts (recall.implicit): when no memory answers directly, the top memories are
        expanded into verified implications (stored at write time, or inferred now) and the
        reader looks for the answer in those. Returns the memory whose implication answered, or None.
        """
        inference = ImplicitInference.from_config()
        if inference is None:
            return None
        cfg = implicit_config()
        for m in memories:
            meta = m.get("metadata")
            meta = json.loads(meta) if isinstance(meta, str) else (meta or {})
            implied = meta.get("implied") or inference.infer(
                m.get("content", ""), reader_speaker(m), min_entailment=cfg["question_min_entailment"],
                min_similarity=cfg["pattern_similarity"])
            if not implied:
                continue
            checks = checker.check(query, [i["statement"] for i in implied])
            best = max(range(len(checks)), key=lambda k: checks[k]["margin"])
            if checks[best]["margin"] >= threshold:
                m["answer"], m["answer_margin"], m["_answer_ok"] = checks[best]["answer"], round(checks[best]["margin"], 3), True
                m["inferred"] = {**implied[best], "source": inference.source}
                return m
        return None

    @staticmethod
    def _subject_contrast(checker, query, candidates):
        """
        "Who said what" check (config recall.answer_check.subject_contrast). If the question
        names exactly one of the people speaking in this user's memories, a memory only counts
        as answering it when the reader finds the answer *more strongly for that person* than
        when the same question is asked about each other speaker:

            contrast = margin(question) - max over other speakers s' of margin(question[subject -> s'])

        A memory that "answers" just as well for someone else is not evidence about the asked
        person. Accept when contrast > min_contrast (default 0: support the asked person more
        than anyone else; no fitting). Returns (accept(memory, context) or None, subject).
        """
        cfg = ((settings.get("recall.answer_check", {}) or {}).get("subject_contrast") or {})
        if not cfg.get("enabled", False):
            return None, None
        speakers = []
        for m in candidates[:200]:
            sp = memory_speaker(m)
            if sp and sp not in speakers:
                speakers.append(sp)
        named = [sp for sp in speakers if re.search(rf"\b{re.escape(sp)}\b", query, re.I)]
        if len(named) != 1 or len(speakers) < 2:
            return None, None
        subject = named[0]
        others = [sp for sp in speakers if sp != subject][: int(cfg.get("max_alternatives", 3))]
        swapped = [re.sub(rf"\b{re.escape(subject)}\b", alt, query, flags=re.I) for alt in others]
        min_contrast = float(cfg.get("min_contrast", 0.0))

        def accept(memory, context):
            alt = max(checker.check(q, [context])[0]["margin"] for q in swapped)
            memory["subject_contrast"] = round(memory["answer_margin"] - alt, 3)
            return memory["subject_contrast"] > min_contrast
        return accept, subject

    _VOCATIVE_CUE = r"(?:hey|hi|hello|thanks|thank you|congrats|congratulations|wow|yeah|yes|oh|aw+|omg|sorry|good luck)"

    _SECOND_PERSON = re.compile(r"\b(?:you|your|you're|you've|you'll|yours|yourself)\b", re.I)
    _FIRST_PERSON = re.compile(r"\b(?:i|i'm|i've|i'd|i'll|my|me|mine|myself|we|our|us|we're|we've)\b", re.I)

    @classmethod
    def _about_the_listener(cls, memory, subject):
        """
        The asked person's own message that speaks only to the listener ("That charity race sounds
        great, Mel! Making a difference for mental health is huge.") is about the listener, not
        about them. Checked on the stored text (before "I" is rewritten to the speaker's name).
        """
        if not subject or memory_speaker(memory) != subject:  # (role names never reach here: see the caller)
            return False
        body = re.sub(r"^\s*(?:\[[^\]]*\]\s*)?[^:\n]{1,40}:\s*", "", memory.get("content", ""))
        return bool(cls._SECOND_PERSON.search(body)) and not cls._FIRST_PERSON.search(body)

    _ROLE_NAMES = {"user", "assistant", "ai", "bot", "system", "agent", "human", "me", "you"}

    @classmethod
    def _answer_says_nothing(cls, answer, context, speakers, subject=None):
        """
        recall.answer_check.reject_non_statements: spans a SQuAD reader takes from text that states no
        fact, measured on LoCoMo dev to be (almost) never the right answer:
          * the answer lies only inside questions ("Wow, that looks amazing! What inspired it?"): the
            speaker is asking, so the fact (if any) belongs to someone else;
          * the answer is a speaker's name used to address them ("Thanks, Melanie!", "Hey Caroline,").
        (_about_the_listener is the third case.)
        """
        a = (answer or "").strip(" .,!?;:'\"")
        if not a:
            return False
        body = re.sub(r"^\s*(?:\[[^\]]*\]\s*)?[^:\n]{1,40}:\s*", "", context or "")
        hits = [x for x in re.split(r"(?<=[.!?])\s+", body) if a.lower() in x.lower()]
        # Only for questions about a named participant of a conversation between people: an assistant
        # often suggests things as questions ("Have you tried Kyoto?"), and then that is the answer.
        if subject and hits and all(x.rstrip().endswith("?") for x in hits):
            return True
        if any(a.lower() == sp.lower() for sp in speakers):
            name = re.escape(a)
            if re.search(rf"\b{cls._VOCATIVE_CUE}\b[\s,]*{name}\b|\b{name}\s*[!?]|,\s*{name}\s*[,.!?]|^\s*{name}\s*,", body, re.I):
                return True
        return False

    @staticmethod
    def _as_of_cutoff(as_of, final):
        """The time an as-of question asks about (recall.as_of), or None: the end of the period it names, or just
        before the first memory naming the value of "before Zoho"."""
        if not as_of or as_of.get("previous"):
            return None
        if as_of.get("before"):
            from backend.brain.features.as_of import effective_time
            target = {w for w in re.findall(r"[a-z0-9]+", as_of["before"].lower()) if len(w) >= 3}
            starts = [effective_time(m) for m in final
                      if target and target <= set(re.findall(r"[a-z0-9]+", str(m.get("content") or "").lower()))]
            return min(starts) - 1e-6 if starts else None
        return as_of.get("at")

    @staticmethod
    def _best_answer(final, memories, query="", as_of=None):
        """
        The answer to show: the span the reader was most confident in among the memories it accepted.
        Measured on LoCoMo dev (eval/results/retrieval_fixes): answer token-F1 0.339 -> 0.375 and
        time questions answered with the gold date 59 -> 68 of 156 over preferring the
        recall.answer_conflicts pick; our dev set and the Gemini batches unchanged. When that check
        found a later, different answer (a possible update without a cue word), it is reported as
        `later_answer` (and its memory stays first in `memories`); best_answer: "conflict" restores
        the old choice. {"text", "memory_id", "margin"[, "later_answer", "later_memory_id"]} or None.

        A memory that a later message explicitly updates (promote_updates marks the later one with
        `update_of`: "update: ballet got rescheduled to wednesdays" updates "ballet on tuesdays") is not
        a candidate: its span is the outdated fact, however confident the reader is in it. If only
        outdated memories hold an answer (the update says "cancelled", with no new value), there is no
        top-level answer rather than the outdated one.
        """
        from backend.brain.features.as_of import effective_time, plans_a_change
        cutoff = RecallEngine._as_of_cutoff(as_of, final)
        accepted = [(m, out) for m, out in zip(final, memories) if m.get("_answer_ok") and m.get("answer")]
        # An update outdates what it replaces only from the time it was said: "gave up on japanese, switching to korean"
        # (2023) does not outdate "started learning japanese" (2020) for "Which language was I studying in 2021?"
        outdated = {m.get("update_of") for m in final if m.get("update_of") is not None
                    and (cutoff is None or effective_time(m) <= cutoff)}
        # recall.supersede.mark_loose: a memory marked as probably replaced does not give the answer while the newer
        # memory came back with it ("port 8080" / later "port 9090": the answer is 9090 or none, never 8080)
        served_ids = {m.get("id") for m in final}
        outdated |= {m.get("id") for m in final
                     if (m.get("may_be_replaced_by") or {}).get("id") in served_ids and cutoff is None}
        accepted = [(m, out) for m, out in accepted if m.get("id", out.get("id")) not in outdated]
        # recall.as_of.corrections (10 Dec 2026, eval/results/as_of/corrections): "oops earlier i said Kestrel,
        # autocorrect, it's Kessel Insurance" -- the corrected message never answers, and the correction holds from
        # when the corrected one began, not from the day it was said. A correction whose span is the mistaken value
        # answers nothing.
        from backend.brain.features.as_of import corrections as find_corrections, drop_mistake, repeats_mistake
        fixed = find_corrections(final)                                   # id(corrected) -> correction
        fixed_by = {id(c): o for o in final for c in [fixed.get(id(o))] if c is not None}
        for m in final:  # a later correction the truth engine kept, whose corrected memory did not come back
            if m.get("_corrects") and id(m) not in fixed_by:
                fixed_by[id(m)] = {"content": m["_corrects"]["content"], "timestamp": m["_corrects"]["from"]}
        def eff(m):
            o = fixed_by.get(id(m))
            return min(effective_time(o), effective_time(m)) if o is not None else effective_time(m)
        def usable(m):
            return id(m) not in fixed and not (id(m) in fixed_by and repeats_mistake(m, fixed_by[id(m)]))
        accepted = [(m, out) for m, out in accepted if usable(m)]
        fix_pool = [(m, out) for m, out in zip(final, memories) if id(m) in fixed_by and m.get("answer") and usable(m)]
        if not accepted and not (fix_pool and as_of and not as_of.get("previous")):
            return None
        if as_of and not as_of.get("previous"):
            # recall.as_of: "Where did I work in 2023?" -- the state at a time is the latest thing the user said up to
            # then. Answers stated later are not candidates (also for facts no pattern knows: cars, gyms, phones),
            # and among the user's own confident answers the latest before the time wins.
            if cutoff is not None:
                accepted = [(m, out) for m, out in accepted if eff(m) <= cutoff
                            and not someone_elses(m.get("content"), query)]
                taken = {id(m) for m, _ in accepted}
                accepted += [(m, out) for m, out in fix_pool if id(m) not in taken and eff(m) <= cutoff
                             and not someone_elses(m.get("content"), query)]
                # recall.as_of.dated_changes (10 Dec 2026, eval/results/as_of/reader_diagnosis): a later message that
                # itself dates a change of the user's situation ("start date is next week", "joined Zomato last week")
                # replaces the earlier value from that date even when the reader is unsure of its span, as a stated
                # change already does for questions about now. Not someone else's change, not a plan cancelled
                # before it began.
                changes = []
                if (settings.get("recall.as_of", {}) or {}).get("dated_changes", False):
                    from backend.brain.features.as_of import cancelled_before_start, change_for_user, dated_change, names_earlier_value
                    from backend.brain.features.facts import change_values
                    taken = {id(m) for m, _ in accepted}
                    changes = [(m, out) for m, out in zip(final, memories)
                               if id(m) not in taken and m.get("answer") and eff(m) <= cutoff and usable(m)
                               and m.get("id", out.get("id")) not in outdated
                               and not someone_elses(m.get("content"), query)
                               and (about_the_user(m.get("content")) or plans_a_change(m.get("content")))
                               and (dated_change(m) or states_change(m.get("content"), query)
                                    or _norm_answer(m.get("answer")) in change_values(m.get("content")))
                               and change_for_user(m, query) and not cancelled_before_start(m, final)
                               and not names_earlier_value(m, final)]
                if not accepted and not changes:
                    return None
                if not accepted:
                    m, out = max(changes, key=lambda p: eff(p[0]))
                    return {"text": m["answer"], "memory_id": out.get("id"), "margin": m.get("answer_margin")}
                floor = float((settings.get("recall.answer_conflicts", {}) or {}).get("override_min_margin", -0.5))
                confident = max(accepted, key=lambda p: p[0].get("answer_margin", float("-inf")))
                pool = [p for p in accepted if p is confident or id(p[0]) in fixed_by or
                        ((about_the_user(p[0].get("content")) or plans_a_change(p[0].get("content")))
                         and float(p[0].get("answer_margin") or -99) >= floor)] + changes
                # a correction replaces what it corrects: it wins a tie on start time
                m, out = max(pool, key=lambda p: (eff(p[0]), id(p[0]) in fixed_by))
                text = drop_mistake(m["answer"], fixed_by[id(m)]) if id(m) in fixed_by else m["answer"]
                return {"text": text, "memory_id": out.get("id"), "margin": m.get("answer_margin")}
        if not accepted:
            return None
        if asks_about_now(query):
            # a value a later message says has ended ("resigned from infosys", "sold the honda") is not the user's
            # present: no answer rather than the outdated one
            ended = ended_values(final)
            def still_current(m):
                words = {w for w in re.findall(r"[a-z0-9]+", str(m.get("answer") or "").lower()) if len(w) >= 3}
                ts = float(m.get("timestamp") or 0)
                return not any(t >= ts and words & e for t, e in ended)
            # "her blood group is b negative" does not answer "What is my blood group?"
            accepted = [(m, out) for m, out in accepted if still_current(m) and not someone_elses(m.get("content"), query)]
            if not accepted:
                return None
            # "I worked at Starbucks in college" is not the present when another memory answers in the present
            # ("I work at Google"); alone it is still read as before (memory.facts.change_verbs)
            from backend.brain.features.facts import _change_verbs_enabled, says_in_past
            if _change_verbs_enabled():
                present = [p for p in accepted if not says_in_past(p[0].get("content"), p[0].get("answer"))]
                if present and len(present) < len(accepted):
                    accepted = present
            # "Where do I live?": when memories give different answers, the user's latest statement is their present,
            # even when the two share no words to be paired as an update ("i live in delhi" ... "found a flat in pune
            # near my new office"). eval/results/update_set
            # Only answers stated about the user, and confident enough to replace an earlier one, can override it
            # (recall.answer_conflicts.override_min_margin; acceptance alone is a much lower bar): "I moved to Mumbai"
            # does not answer "Where do I work?" over "I work at Zomato", nor "Anita lives in Bangalore" "Where do I live?".
            answers = {_norm_answer(m.get("answer")) for m, _ in accepted}
            floor = float((settings.get("recall.answer_conflicts", {}) or {}).get("override_min_margin", -0.5))
            confident = max(accepted, key=lambda p: p[0].get("answer_margin", float("-inf")))
            # a memory that says the fact changed ("issued revised circular postponing agm to 29th september") may replace
            # it without the margin floor; it still has to be accepted by the reader
            # A change verb whose value is the reader's answer ("I joined Zoho last week!" read as "Zoho" for "Where do
            # I work?") is a stated change too, however unsure the reader is (memory.facts.change_verbs).
            from backend.brain.features.facts import change_values
            pool = [p for p in accepted if p is confident or
                    (about_the_user(p[0].get("content")) and (float(p[0].get("answer_margin") or -99) >= floor
                                                              or states_change(p[0].get("content"), query)
                                                              or _norm_answer(p[0].get("answer"))
                                                              in change_values(p[0].get("content"))))]
            # "Which credit card do I use for booking flights?": when the question narrows the topic and some memories
            # match it ("hdfc regalia for all flight bookings"), a later one that does not ("sbi cashback card for
            # swiggy orders") is a different fact, not an update. eval/results/update_set_fresh
            stems = purpose_stems(query)
            if any(matches_purpose(p[0].get("content"), stems) for p in pool):
                pool = [p for p in pool if matches_purpose(p[0].get("content"), stems)]
            if len(answers) > 1 and len(pool) > 1:
                m, out = max(pool, key=lambda p: float(p[0].get("timestamp") or 0))
                return {"text": m["answer"], "memory_id": out.get("id"), "margin": m.get("answer_margin")}
        conflict = next((p for p in accepted if p[0].get("answer_conflict_with")), None)
        policy = (settings.get("recall.answer_conflicts", {}) or {}).get("best_answer", "confidence")
        if conflict and policy == "confidence" and asks_about_now(query):
            policy = "conflict"  # "who is MY manager?": the later answer is the current fact (see asks_about_now)
        if conflict and policy == "confidence":
            by_id = {out.get("id"): m for m, out in zip(final, memories)}
            earlier = [by_id.get(i, {}).get("content") for i in conflict[0].get("answer_conflict_with") or []]
            if any(states_a_change(conflict[0].get("content"), e, query) for e in earlier if e):
                policy = "conflict"  # "shifted meera to inventure academy": a stated change for the person asked about
        m, out = conflict if conflict and policy == "conflict" else max(
            accepted, key=lambda p: p[0].get("answer_margin", float("-inf")))
        best = {"text": m["answer"], "memory_id": out.get("id"), "margin": m.get("answer_margin")}
        if conflict and conflict[1].get("id") != best["memory_id"]:
            best["later_answer"], best["later_memory_id"] = conflict[0]["answer"], conflict[1].get("id")
        return best

    @staticmethod
    def _with_resolved_date(answer, context):
        """
        memory.resolve_dates writes "last weekend [the weekend before 17 July 2023]". A reader span
        that ends right before such a bracket ("last weekend") is answered with the resolved date.
        """
        if not answer or not context:
            return answer
        i = context.find(answer)
        if i < 0:
            return answer
        m = re.match(r"\s*\[([^\[\]]{3,80})\]", context[i + len(answer):])
        return m.group(1) if m else answer

    @staticmethod
    def _location_fact(m):
        """The memory's facts are about where the user lives or moved (location group). The relation_conflict guard
        is kept to these: the confusion it fixes is a move answering a "where ... work" question, and slot extraction
        is not reliable enough to block other relations ("product designer at Grab" is read as a role, not an
        employer, and must still answer "Where do I work?")."""
        from ..features.query import RELATION_GROUPS, expand_relations
        location = next(g for g in RELATION_GROUPS if "location" in g)
        return any(expand_relations(set(str(s.get("relation", "")).split("_")) | {str(s.get("relation", ""))}) & location
                   for s in memory_slots(m))

    @staticmethod
    def _read_until_answer(checker, query, memories, threshold, accept=None, min_read=1, speakers=(), subject=None):
        """
        Reads memories in rank order — 1, then 2 at a time — and stops at the first batch in
        which one contains an answer (margin >= threshold). The decision ("does any served
        memory answer?") is identical to reading all of them, but an answered recall usually
        needs one read instead of top_k. Declines still read everything. With a non-finite or
        calibration-mode threshold (<= -1e8) everything is read, so margins stay complete.
        `accept(memory, context)`, if given, must also hold for a memory to count as answering
        (the subject-contrast check). At least `min_read` memories are read even when the first
        answers, so disagreeing answers can be found (recall.answer_conflicts).
        Returns (memories read, best margin, answered).
        """
        # the reader sees first-person statements resolved to their recorded speaker, and without
        # clauses about other people the question does not ask about (recall.answer_check.other_people)
        contexts = [without_other_people(resolve_first_person(RecallEngine._with_dates(m), reader_speaker(m)), query)
                    for m in memories]
        early_exit = threshold > -1e8
        read, best, answered, i = [], float("-inf"), False, 0
        # recall.answer_check.relation_conflict: a memory whose facts name another relation than the one asked does not
        # answer while some candidate has the asked relation ("I moved to Pune" for "Where am I working now?")
        # Only for "where" questions: that is the ambiguity it fixes. "Moved to Razorpay" is read as a location but is a
        # job change, and must still answer "Which company am I at?" (fresh as-of set 5, cur_bank_and_salary).
        guard = bool((settings.get("recall.answer_check", {}) or {}).get("relation_conflict", False)) and \
            bool(re.search(r"\bwhere\b", str(query), re.I)) and \
            any((x.get("features") or {}).get("relation_match") for x in memories)
        while i < len(memories):
            size = (max(1, min_read) if i == 0 else 2) if early_exit else len(memories) - i
            batch, ctxs = memories[i:i + size], contexts[i:i + size]
            results = checker.check(query, [c or "." for c in ctxs])
            for m, c, ctx in zip(batch, results, ctxs):
                if not ctx:  # entirely about someone else the question does not ask about
                    c = {"margin": -100.0, "answer": ""}
                    m["about_someone_else"] = True
                m["answer"], m["answer_margin"] = RecallEngine._with_resolved_date(c["answer"], ctx), round(c["margin"], 3)
                best = max(best, c["margin"])
            reject = (settings.get("recall.answer_check", {}) or {}).get("reject_non_statements", False)
            for m, ctx in zip(batch, ctxs):
                # `_counts`: the rules would accept this memory's answer, whatever the threshold. The cheap
                # rules are checked for every memory; the subject-contrast check (another reader pass) only
                # where the threshold is met, as before. Its margin is what the threshold acts on
                # (counted_margin, logged for learning the threshold: answer_check_learning.py).
                if reject and (RecallEngine._answer_says_nothing(m["answer"], ctx, speakers, subject)
                               or RecallEngine._about_the_listener(m, subject)):
                    if m["answer_margin"] >= threshold:
                        m["answer_not_a_statement"] = True
                    continue
                if guard and (m.get("features") or {}).get("relation_conflict") and RecallEngine._location_fact(m):
                    m["answer_wrong_relation"] = True
                    continue
                m["_counts"] = True
                if m["answer_margin"] >= threshold:
                    if accept is not None and not accept(m, ctx):
                        m["_counts"] = False
                        continue
                    m["_answer_ok"] = True
                    answered = True
            read.extend(batch)
            i += size
            if early_exit and answered:
                break
        return read, best, answered

    @staticmethod
    def _with_dates(m):
        """The memory's text with its resolved relative dates inline (memory.resolve_dates), else its text."""
        meta = m.get("metadata")
        if isinstance(meta, str):
            try:
                meta = json.loads(meta)
            except ValueError:
                meta = {}
        found = (meta or {}).get("dates") if isinstance(meta, dict) else None
        return date_resolution.annotate(m.get("content", ""), found) if found else m.get("content", "")

    @staticmethod
    def _memory_receipt(m):
        """Where a returned memory came from: who said it, when, and which rule extracted each fact."""
        meta = m.get("metadata") if isinstance(m.get("metadata"), dict) else {}
        content = m.get("content", "")
        facts = []
        for slot in meta.get("slots", []) or []:
            src = slot.get("source") or {}
            span = src.get("span")
            facts.append({"fact": slot.get("slot_id"), "value": slot.get("value"), "rule": src.get("rule") or None,
                          "quote": content[span[0]:span[1]] if span else None, "extractor": src.get("extractor")})
        return {"memory_id": m.get("id"), "stored_at": m.get("timestamp"), "agent_id": m.get("agent_id"),
                "memory_type": m.get("memory_type"), "speaker": memory_speaker(m) or None, "facts": facts,
                "derived_by": meta.get("derived_by"),  # the rules that read it, also when they found no fact; None: not recorded
                "confirmed_for": m.get("confirmed_for"),
                "inferred": m.get("inferred"),
                "answer": m.get("answer") or None, "answer_margin": m.get("answer_margin")}

    def _recall_receipt(self, status, resolved, final, threshold, answer_check, outsider=None, aggregation=None):
        """Why this recall answered or declined, and which models and rules were involved."""
        if outsider:
            reason = f"the question asks about {outsider}, who is not mentioned in any memory"
        elif status == "NO_MATCH":
            reason = "no stored memory matched the question"
        elif aggregation is not None:
            t = aggregation["threshold"]
            missing = [c for c in aggregation["claims"] if c["support"] < t]
            if aggregation.get("rescued"):
                reason = ("the answer check found no answer phrase, but the memories support every event this "
                          f"{aggregation['kind'].replace('_', '-')} question takes for granted: "
                          + "; ".join(f"\"{c['statement']}\" (memory {c['memory']}, support {c['support']})"
                                      for c in aggregation["claims"])
                          + ". The answer has to be worked out across the memories")
            elif missing:
                reason = (f"this {aggregation['kind'].replace('_', '-')} question takes for granted "
                          + "; ".join(f"\"{c['statement']}\" (support {c['support']})" for c in missing)
                          + f", which no memory supports (threshold {t})"
                          + "".join(f". Memory {c['plan_only']['memory']} only records a plan for it, not the event"
                                    for c in missing if c.get("plan_only")))
            else:
                reason = (f"the memories support every event this {aggregation['kind'].replace('_', '-')} question takes "
                          "for granted: " + "; ".join(f"\"{c['statement']}\" (memory {c['memory']}, support {c['support']})"
                                                      for c in aggregation["claims"])
                          + ". The answer has to be worked out across the memories")
        elif answer_check is not None and answer_check.get("as_of_no_answer"):
            when = answer_check["as_of_no_answer"]
            reason = ("the memories that answer the question were said after the time it asks about"
                      + (f" ({when})" if isinstance(when, str) else "") + "; none says what was true then")
        elif answer_check is not None:
            t, b = answer_check["threshold"], answer_check["best_margin"]
            rejected = answer_check.get("rejected_as_about_someone_else") or []
            src = next((m for m in final if m.get("inferred")), None) if answer_check.get("inferred_from") else None
            if src is not None:
                inf = src["inferred"]
                reason = (f"answer inferred from memory {src['id']}: \"{src.get('content', '')[:80]}\" implies "
                          f"\"{inf['statement']}\" (commonsense pattern \"{inf['pattern']}\" -> {inf['relation']}; "
                          f"entailment {inf['entailment']})")
            elif status == "ABSTAINED" and answer_check.get("unverified"):
                v = answer_check["verify"]
                reason = (f"the reader found answer-like spans in memories {answer_check['unverified']}, but none of them "
                          f"answers the question (verifier {v['model']}: best score "
                          f"{max(v['scores'].values()):.5f} < {v['threshold']})")
            elif status == "ABSTAINED" and answer_check.get("wrong_relation"):
                reason = (f"memories {answer_check['wrong_relation']} have an answer, but about a different kind of fact "
                          "than the question asks; no memory with the asked kind of fact contains an answer "
                          f"(best margin among them below threshold {t:.3f})")
            elif status == "ABSTAINED" and rejected:
                reason = (f"memories {rejected} answer a question like this, but about someone other than "
                          f"{answer_check.get('subject')}; nothing answers it about {answer_check.get('subject')}")
            elif status == "ABSTAINED":
                reason = f"none of the top memories contains an answer (best answer margin {b} < threshold {t:.3f})"
            else:
                top = next((m for m in final if m.get("id") == answer_check.get("answer_memory")), None) or \
                    next((m for m in final if m.get("_answer_ok")), final[0] if final else None)
                reason = (f"answer found in memory {top['id']}: \"{top.get('answer')}\" (margin {top.get('answer_margin')} "
                          f">= threshold {t:.3f})") if top else "answer found"
        elif status == "ABSTAINED":
            reason = f"best relevance {resolved[0]['relevance']:.3f} is below the threshold {threshold:.3f}"
        else:
            reason = f"best relevance {resolved[0]['relevance']:.3f} >= threshold {threshold:.3f}"
        return {
            "decision": status,
            "mode": modes.current(),
            "reason": reason,
            "trust": None,
            "guarantee": (answer_check or {}).get("guarantee"),
            "versions": {"ranker": Ranker.model().get("source", ""), "embedding": self.semantic.model_name,
                         "extractor": EXTRACTOR_VERSION, "replacement": replacement_version(),
                         "answer_check": (answer_check or {}).get("model"),
                         "aggregation_check": (aggregation or {}).get("model")},
        }

    def _reinforce(self, memories):
        if not memories:
            return
        conn = sqlite3.connect(self.episodic.db_path, timeout=30)
        try:
            with conn:
                for m in memories:
                    row = conn.execute("SELECT reinforcement_score FROM episodic_events WHERE id = ?", (m["id"],)).fetchone()
                    if row:
                        conn.execute("UPDATE episodic_events SET reinforcement_score = ?, retrieval_count = retrieval_count + 1 "
                                     "WHERE id = ?", (self.rl.reinforce_positive(row[0] or 1.0), m["id"]))
        finally:
            conn.close()
