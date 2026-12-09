#!/usr/bin/env python3
"""portfolio_v7 -- build dist/ from the GT3-derived content model.

Content: ../portfolio/content.py (-> design/gt.py -> resume_gt/GT3.md). Nothing numeric is
typed here except chart inputs copied from those bullets; the audit at the end fails the build
if a retired metric, or a number that GT3 does not contain, reaches visible text.

    python3 build.py            -> dist/  (local preview, with the chat popup; serve with serve.py)
    python3 build.py --static   -> docs/  (GitHub Pages build, no chat popup)
"""
import pathlib
import re
import sys
from html import escape as e

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE.parent / "portfolio"))
sys.path.insert(0, str(HERE.parent / "portfolio" / "design"))
sys.path.insert(0, str(HERE.parent / "smollm_chatbot"))
import charts as CH  # noqa: E402
import content as C  # noqa: E402
import gt  # noqa: E402
import webcontent as S  # noqa: E402

STATIC = "--static" in sys.argv           # published build: no chat button (Pages cannot run the model)
DIST = HERE / ("docs" if STATIC else "dist")
import hashlib
VER = hashlib.md5(b"".join((HERE / "src" / f).read_bytes() for f in ("styles.css", "app.js", "engine.js", "ask.js", "contact.js", "assets/icons.svg"))).hexdigest()[:8]
NAME, ROLE = C.NAME, C.ROLE

# ------------------------------------------------------------------ authored copy
# Presentation only; every factual clause is a compression of a GT3 bullet.
TRACKS = [("all", "All"), ("ai", "AI engineer"), ("fintech", "Fintech"), ("health", "Healthtech")]
_BODY = C.THESIS.split(" - ", 1)[1].split(" Optimization")[0]
SUMMARY = _BODY[0].upper() + _BODY[1:]          # GT summary without its role title and motto, verbatim
MOTTO = C.THESIS[C.THESIS.index("Optimization"):]
LEDE = {      # one plain-language summary per track; no metrics (Adi 2026-11-21), the cards carry the numbers
    "ai": "I'm an AI engineer focused on agents, retrieval and healthcare. At Value Global I automate ERP reporting for oil "
          "and gas clients and created a chemical-safety search tool now used at UPMC via a client. Before that I built LLM "
          "evaluation pipelines and a patient pricing agent at Carnegie Mellon (NIST-AIMSEC), migrated legacy analytics to "
          "PySpark at Tata Capital, and co-founded a hardware-validation startup. I also post-trained and released an open "
          "medical reasoning model.",
    "fintech": "I automate enterprise reporting: ERP report pulls for oil and gas clients at Value Global, legacy credit-bureau "
               "reporting moved to PySpark at Tata Capital, an executive KPI dashboard, and a fraud-identification NLP "
               "pipeline at Jocata.",
    "health": "I build AI for healthcare: a chemical-safety search tool now used at UPMC via a client, a patient pricing agent "
              "over UPMC hospitals' price files at Carnegie Mellon, LLM evaluation pipelines with human review, and an open "
              "medical reasoning model I post-trained and released.",
}
STATS = {
    "ai": [("~8s → 2s", "retrieval time over ~1,000 chemical safety data sheets"),
           ("73.5%", "MedQA for Med-Qwen at 66 tokens per answer"),
           ("97/100", "documents with all PII removed"),
           ("82% → 91%", "CPT/HCPCS code selection")],
    "fintech": [("3 days → 2 hours", "credit-bureau submission prep, Tata Capital"),
                ("0.86", "F1 for fraud identification, Jocata")],
    "health": [("73.5%", "MedQA for Med-Qwen at 66 tokens per answer"),
               ("+25%", "physician-rated accuracy + completeness, EMMA"),
               ("17,167", "schema-bound evaluation records"),
               ("82% → 91%", "CPT/HCPCS code selection")],
}


def _metric_row(value):
    return next(r for r in C.METRICS if r[1] == value)



# ------------------------------------------------------------- logos, bold numbers, links
ICON_RULES = [("qwen", r"qwen", "Qwen"), ("googlecloud", r"\bGCP\b|Google Cloud", "Google Cloud"),
              ("googlegemini", r"Gemini", "Gemini"), ("gemma", r"Gemma", "Gemma"), ("mongodb", r"MongoDB", "MongoDB"), ("redis", r"Redis", "Redis"), ("huggingface", r"hugging ?face", "Hugging Face"),
              ("pytorch", r"PyTorch", "PyTorch"), ("postgresql", r"pgvector|PostgreSQL", "PostgreSQL"),
              ("neo4j", r"Neo4j", "Neo4j"), ("qdrant", r"Qdrant", "Qdrant"),
              ("databricks", r"Databricks", "Databricks"), ("apachespark", r"PySpark", "PySpark"),
              ("oracle", r"Oracle", "Oracle"), ("python", r"\bPython\b", "Python"),
              ("spacy", r"SpaCy", "spaCy"), ("fastapi", r"FastAPI", "FastAPI"),
              ("streamlit", r"Streamlit", "Streamlit"), ("claude", r"\bClaude\b", "Claude"),
              ("mistralai", r"Mistral", "Mistral"), ("deepseek", r"DeepSeek", "DeepSeek"),
              ("amazonwebservices", r"\bAWS\b|Bedrock", "AWS Bedrock"), ("vllm", r"vLLM", "vLLM"),
              ("tensorflow", r"TensorFlow", "TensorFlow"), ("scikitlearn", r"scikit-learn", "scikit-learn")]


def icons_in(text):
    """Ordered, unique (slug, name) for every known technology mentioned in text."""
    seen, out = set(), []
    for slug, rx, name in ICON_RULES:
        if slug not in seen and re.search(rx, text, re.I if slug in ("qwen", "huggingface") else 0):
            seen.add(slug); out.append((slug, name))
    return out


def ic(slug, name):
    return (f'<span class="lg-i" title="{e(name)}"><svg class="ic" width="16" height="16" aria-hidden="true">'
            f'<use href="icons.svg?v={VER}#i-{slug}"/></svg></span>')


_TOK = re.compile(r"(arXiv:\d{4}\.\d{5})|(https?://[^\s)\]>,;]+)|((?<![\w.\-])~?\d(?:[\d,]*\d)?(?:\.\d+)?(?:-\d+(?:\.\d+)?)?(?:%|[BMK](?![A-Za-z]))?)")


def fmt(text):
    """Escape, bold every metric, and link arXiv ids and URLs. Returns trusted HTML."""
    out, pos = [], 0
    for m in _TOK.finditer(text):
        out.append(e(text[pos:m.start()])); pos = m.end()
        tok = m.group(0)
        if m.group(1):
            out.append(f'<a class="ln" href="https://arxiv.org/abs/{tok[6:]}" rel="noopener">{e(tok)}</a>')
        elif m.group(2):
            out.append(f'<a class="ln" href="{e(tok)}" rel="noopener">{e(tok)}</a>')
        elif re.fullmatch(r"(19|20)\d\d", tok.lstrip("~")):
            out.append(e(tok))
        else:
            out.append(f'<strong class="n">{e(tok)}</strong>')
    out.append(e(text[pos:]))
    return "".join(out)


COLOGOS = [("Value Global", "seal", "valueglobal.png"), ("Jocata", "img", "jocata.png"), ("Carnegie", "seal", "cmu.png"), ("Tata", "full", "tata.png"), ("Stealth", "full", "stealth.png")]


def co_logo(org):
    """Left-hand tile for an employer: its logo if we have one, otherwise initials (decorative)."""
    for key, kind, val in COLOGOS:
        if key in org:
            if kind in ("img", "full", "seal"):
                sz = 44 if kind == "full" else 40 if kind == "seal" else 32
                return (f'<span class="co{" fb" if kind == "full" else ""}{" ink" if val == "jocata.png" else ""}"><img src="logos/{val}" alt="" width="{sz}" height="{sz}" '
                        f'loading="lazy" decoding="async"></span>')
            return f'<span class="co">{ic(val, org)}</span>'
    ini = "ST" if org.startswith("Stealth") else "".join(w[0] for w in re.sub(r"[^A-Za-z ]", "", org).split()[:2]).upper()
    return f'<span class="co mn" aria-hidden="true">{e(ini)}</span>'


def honor(h):
    """'Title, Org - detail (when)' -> structured row, same words, split for scanning."""
    m = re.search(r"\(([^)]*)\)\s*$", h)
    when, h = (m.group(1), h[:m.start()].strip()) if m else ("", h)
    head, _, detail = h.partition(" - ")
    title, _, org = head.partition(", ")
    if not detail and when and "," in when:      # '(Kaggle competition, Spring 2025)' -> note + date
        note, _, when = when.rpartition(", ")
        detail = (org + " " if False else "") + note
    if detail and not when and re.match(r"^[A-Z][a-z]{2} \d{4}", detail):    # 'Nov 2025, Atlanta' is a date line
        when, detail = detail, ""
    return title, org, detail, when


# ------------------------------------------------------------ Med-Qwen comparison (GT3, model card)
MQ_HEAD, MQ_ROWS = gt.medqwen_table()


def mq_wins():
    """Out of the five benchmarks, how many does Med-Qwen beat each other model on? Derived from the table."""
    out = []
    for col, name in ((3, "MedGemma-1.5-4B"), (4, "Gemma-4-E4B"), (1, "Qwen3.5-4B")):
        won = [float(r[2]) > float(r[col]) for r in MQ_ROWS]
        out.append((name, won))
    return out


_W = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_T = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy"}


def mq_score():
    rows = "".join(
        f'<div class="vr"><span class="vn">{e(n)}</span><span class="cells" aria-hidden="true">'
        + "".join(f'<i class="{"w" if w else "l"}"></i>' for w in won)
        + f'</span><b>{sum(won)}/{len(won)}</b></div>' for n, won in mq_wins())
    return (f'<div class="vs" role="group" aria-label="Med-Qwen wins out of five benchmarks, per comparison model">'
            f'<span class="k">Wins out of {len(MQ_ROWS)} benchmarks</span>{rows}</div>')


def words_of(n):
    return _W[n] if n < 20 else _T[n // 10] + ("" if n % 10 == 0 else "-" + _W[n % 10])


# ------------------------------------------------------------ deterministic Q&A data (TF-IDF built in the browser)
ENTRY_OF = {"get_med_qwen": "01", "get_emma": "02", "get_learning_portal": "03", "get_cmu_evaluation": "04",
            "get_pricing_agent": "05", "get_value_global": "06", "get_tata_capital": "07", "get_jocata": "08", "get_researchdroid": "09", "get_robot_arm": "10", "get_mars": "11", "get_ncm": "12", "get_diplomacy": "13"}
KIND_OF = {"get_value_global": "role", "get_cmu_evaluation": "research", "get_cmu_paper": "research", "get_pricing_agent": "research",
           "get_stealth_startup": "role", "get_tata_capital": "role", "get_jocata": "role", "get_med_qwen": "project", "get_emma": "project",
           "get_learning_portal": "project", "get_researchdroid": "project", "get_robot_arm": "project", "get_mars": "project", "get_ncm": "project", "get_diplomacy": "project", "get_publications": "papers", "get_recognition": "honors", "get_education": "education",
           "get_skills": "skills", "get_summary": "overview"}
ORG_OF = {"get_value_global": "Value Global", "get_cmu_evaluation": "Carnegie Mellon University, NIST-AIMSEC", "get_cmu_paper": "Carnegie Mellon University",
          "get_pricing_agent": "Carnegie Mellon University, NIST-AIMSEC", "get_stealth_startup": "Stealth Startup", "get_tata_capital": "Tata Capital",
          "get_jocata": "Jocata Financial Advisory", "get_researchdroid": "Distributed Systems course project", "get_robot_arm": "Robot48hrs hackathon", "get_mars": "MARS-Inspired Healthcare project", "get_ncm": "NCM-MoE training study", "get_diplomacy": "Diplomacy RSI harness", "get_emma": "Allegheny Health Network", "get_education": "Carnegie Mellon University, REVA University"}
YEAR_OF = {"get_value_global": "2026", "get_cmu_evaluation": "2025", "get_cmu_paper": "2025", "get_pricing_agent": "2025", "get_stealth_startup": "2025",
           "get_tata_capital": "2024", "get_jocata": "2023", "get_med_qwen": "2026", "get_emma": "2025", "get_learning_portal": "2025", "get_researchdroid": "2025", "get_robot_arm": "2026", "get_mars": "2026", "get_ncm": "2026", "get_diplomacy": "2026"}
DOMAINS_EXTRA = {"get_stealth_startup": ["ai"], "get_cmu_paper": ["health", "ai"], "get_publications": [], "get_summary": ["ai"]}
FACETS = {   # question words -> facet; authored routing vocabulary, never shown as facts
    "domain": {"fintech": ["fintech", "finance", "financial", "bank", "banking", "credit", "fraud", "payments", "lending", "loan"],
               "health": ["health", "healthcare", "healthtech", "clinical", "medical", "hospital", "physician", "patient", "pricing transparency"],
               "ai": ["ai engineer", "ml engineer", "machine learning engineer", "genai", "llm", "ai role"]},
    "kind": {"research": ["research", "researcher", "researchers"]},
    "topic": {"Retrieval & RAG": ["retrieval", "rag", "vector search", "search", "vector database", "vector databases", "vector store", "vector db", "embeddings"], "Fine-tuning & training": ["fine-tuning", "finetuning", "fine tuning", "fine-tuned", "fine tuned", "finetuned", "tuned", "training", "pretraining", "dora"],
              "Evaluation & benchmarks": ["evaluation", "evaluating", "benchmark", "benchmarks", "metrics"], "Agents & tool use": ["agent", "agents", "agentic", "mcp", "tool use"],
              "Data engineering": ["data engineering", "pipeline", "pipelines", "sql", "spark", "etl"], "Classical ML & NLP": ["nlp", "classical ml", "xgboost", "machine learning model"]}}


def ask_data():
    """The record, chunked into 15 sections (verbatim GT3 lines) plus routing metadata, as one small JSON file."""
    import sections as SEC
    LIST = {"get_publications", "get_recognition", "get_education", "get_skills", "get_summary"}
    LINKS = {
        "get_med_qwen": [{"label": "Model on Hugging Face", "href": "https://huggingface.co/adi274903/Med-Qwen-3.5-4B-it"}],
        "get_emma": [{"label": "App code on GitHub", "href": "https://github.com/adi274903/EMMA_AI_Accessible"}],
        "get_robot_arm": [{"label": "Project on GitHub (my branch)", "href": "https://github.com/rgupta1111/Robot48hrs/tree/adi_1"},
                          {"label": "Demo video (Google Drive)", "href": "https://drive.google.com/file/d/1Q7dwn_tRNeO0iJD7J3-1OeN8daDyMX5G/view?usp=sharing"}],
        "get_researchdroid": [{"label": "Project on GitHub", "href": "https://github.com/adi274903/researchdroid"}],
        "get_mars": [{"label": "Live demo", "href": "https://adi274903.github.io/MARS-Inspired-Healthcare/"}, {"label": "Project on GitHub", "href": "https://github.com/adi274903/MARS-Inspired-Healthcare"}],
        "get_diplomacy": [{"label": "Project on GitHub", "href": "https://github.com/adi274903/diplomacy-rsi-harness"}, {"label": "Live dashboard", "href": "https://34-59-183-174.sslip.io/ui/rsi/"}],
        "get_ncm": [{"label": "Training study on GitHub", "href": "https://github.com/adi274903/ncm-omni/blob/main/STUDY.md"}],
        "get_learning_portal": [{"label": "Project on GitHub", "href": "https://github.com/adi274903/NLX_Assignment3"}],
        "get_publications": [{"label": p["venue"], "href": p["url"]} for p in C.PUBLICATIONS],
        "get_recognition": [{"label": "11-785 leaderboard", "href": "https://www.kaggle.com/competitions/11785-hw-2-p-2-face-verification-spring-2025/leaderboard"},
                            {"label": "AMIA poster (PDF)", "href": "https://workshopamia2025.github.io/AMIA-KDDM-2025/posters/KDDM_Poster%5BCMU%5D.pdf"}],
        "get_cmu_paper": [{"label": "arXiv:2503.22954", "href": C.ARXIV}],
    }
    secs = []
    for tool, title, desc, asks, aliases, chunks in SEC.SECTIONS:
        chunks = [C.EMMA_PRINT if (tool == "get_emma" and c.startswith("Project EMMA")) else c for c in chunks]
        if tool == "get_skills":
            aliases = aliases + [t.strip().lower() for g, items in C.SKILLS for t in items.split(",") if t.strip()]
        ent = next((en for en in ENTRIES if en["n"] == ENTRY_OF.get(tool)), None)
        body = " ".join(chunks)
        meta = dict(
            project=title, kind=KIND_OF.get(tool, "record"), org=ORG_OF.get(tool, ""), year=YEAR_OF.get(tool, ""),
            domains=(ent["tracks"].split() if ent else DOMAINS_EXTRA.get(tool, [])),       # fintech / health / ai (the site's role tags)
            topics=[name for name, rx in CONCEPTS if re.search(rx, body, re.I)],           # derived: which areas the lines actually mention
            tech=[n for _, n in icons_in(body)],                                         # derived: tools named in the lines
            headline=(dict(metric=ent["metric"], note=ent["metric_note"], href=ent["slug"]) if ent else None))
        secs.append(dict(id=tool, title=title, desc=desc, asks=asks, aliases=aliases, chunks=chunks, meta=meta,
                         links=LINKS.get(tool, []), list=tool in LIST))
    starters = ["What did he do at EMMA AI?", "How fast is the retrieval at Value Global?", "What PubMedQA score did Med-Qwen get?",
                "Which project fits a fintech role?"]
    tracks = {}
    for key, label, lead in (("fintech", "Fintech", "Projects most relevant to a fintech role:"),
                             ("health", "Healthtech", "Projects most relevant to a healthtech role:"),
                             ("ai", "AI engineer", "Projects most relevant to an AI engineer role:")):
        items = [dict(title=en["title"], metric=en["metric"], note=en["metric_note"], href=en["slug"])
                 for en in ENTRIES if key in en["tracks"].split()]
        tracks[key] = dict(label=label, lead=lead, items=items)
    return dict(
        sections=secs, starters=starters, tracks=tracks, facets=FACETS,
        greeting="Hi. I answer questions about Aditya's projects, results, roles, papers and education, using only his record. Try one of these.",
        decline="I only answer questions about Aditya's record: his projects, results, experience, papers and education. I can't help with that.",
        contact=dict(reply=f"You can reach Aditya at {C.EMAIL}. He is based in {C.LOCATION} ({C.AVAILABILITY.lower()}).",
                     links=[{"label": "Email", "href": "mailto:" + C.EMAIL}, {"label": "LinkedIn", "href": C.LINKEDIN},
                            {"label": "GitHub", "href": C.GITHUB}, {"label": "Portfolio", "href": "https://adi274903.github.io/"}]))

# ---------------------------------------------------------------------- entries
def _chart_for(n, w=CH.W):
    if n == "01":
        return mq_score() + '<div class="rl">' + CH.delta("reasoning tokens per answer (MedQA)", 456, 66, "456 (SFT)", "66 (RLVR)",
                                     note="same MedQA accuracy: 73.2% SFT, 73.5% RLVR; my own evaluation harness", w=w) + "</div>"
    if n == "02":
        return CH.hbars("EMMA \u00b7 evidence base", [
            ("students surveyed", 48, "48", True), ("20 contexts", 20, "20", False),
            ("physician surveys", 2, "2", False)],
            maxv=50, note="+25% comes from the two physician surveys",
            label="EMMA evidence base", w=w)
    if n == "03":
        return CH.hbars("RACE · 15 Deep Research Bench queries", [
            ("Mistral-7B + BART", 0.0668, "0.0668", False),
            ("Claude Sonnet 3.7", 0.4201, "0.4201", True)],
            note="abstract-only retrieval limited the pipeline", w=w)
    if n == "04":
        return CH.hbars("NIST-AIMSEC evaluation corpus", [
            ("inclusion list", 28023, "28,023", False), ("records", 17167, "17,167", True),
            ("full-text papers", 15944, "15,944", False)],
            note="zero run-to-run skew over 10 repeats", w=w)
    if n == "05":
        return CH.delta("CPT/HCPCS code selection (%)", 82, 91, "82%", "91%", maxv=100,
                        note="465 synthetic queries", w=w)
    if n == "06":
        return CH.delta("retrieval time (seconds)", 8, 2, "~8 s", "2 s",
                        note="~1,000 chemical safety data sheets", w=w)
    if n == "07":
        return CH.delta("credit-bureau submission prep (hours)", 72, 2, "3 days", "2 hours",
                        note="3 days drawn as 72 hours, to scale", w=w)
    if n == "13":
        return CH.hbars("Diplomacy RSI harness · held-out human test, baseline vs Opus-learned playbook", [
            ("AUPRC, baseline", 0.150, "0.150", False), ("AUPRC, human-v2", 0.195, "0.195", True),
            ("ECE, baseline", 0.275, "0.275", False), ("ECE, human-v2", 0.143, "0.143", True)], maxv=0.3, order=False,
            note="higher AUPRC and lower ECE are better; 1,200 held-out human messages", label="Diplomacy harness AUPRC and calibration error", w=w)
    if n == "12":
        return CH.hbars("NCM-MoE · held-out CE at the end of the run (lower is better)", [
            ("text, model", 3.34, "3.34", True), ("text, baseline", 4.90, "4.90", False),
            ("image, model", 1.76, "1.76", True), ("image, baseline", 4.12, "4.12", False),
            ("audio, model", 1.78, "1.78", False), ("audio, baseline", 2.52, "2.52", False)], maxv=5.5,
            note="audio overfit: held-out CE rose from 1.52 at step 753 to 1.78", label="NCM-MoE held-out cross-entropy", w=w)
    if n == "11":
        return CH.hbars("MARS-Inspired Healthcare \u00b7 latency on Cloud Run, 30 streamed questions (ms)", [
            ("retrieval, p50", 984, "984", True), ("retrieval, p95", 1498, "1,498", False),
            ("first token, p50", 2033, "2,033", True), ("first token, p95", 5993, "5,993", False),
            ("total, p50", 5427, "5,427", True), ("total, p95", 10776, "10,776", False)], maxv=12000,
            note="30 of 30 answered, no errors; n = 30, so p99 (11,202 ms) is the maximum", label="MARS-Inspired Healthcare latency percentiles", w=w)
    if n == "10":
        return CH.hbars("24 logged live runs · outcome", [
            ("lifted the object", 9, "9", True), ("stopped by the operator", 9, "9", False),
            ("other failures", 3, "3", False), ("errors", 3, "3", False)], maxv=12,
            note="mostly tuning runs on the last day, not a benchmark", label="Robot arm logged runs by outcome", w=w)
    if n == "09":
        return CH.hbars("ResearchDroid · per request", [
            ("papers per search", 5, "5", False), ("summary sentences per paper", 2, "2", False),
            ("fields logged per request", 7, "7", True)], maxv=10,
            note="every request is logged and shown on a dashboard", label="ResearchDroid per-request figures", w=w)
    if n == "08":
        return CH.hbars("fraud identification · F1", [("F1", 0.86, "0.86", True)],
                        maxv=1, note="scale 0 to 1", w=w)


def _linkify(u):
    return u if not u or u.startswith("http") else "https://" + u


ENTRIES = []
for c in S.CARDS:
    ENTRIES.append(dict(c, label={"01": "Med-Qwen", "02": "EMMA", "03": "PLP", "04": "NIST eval",
                                  "05": "Pricing", "06": "Value Global"}[c["n"]]))
tr = {"01": "ai health", "02": "ai health", "03": "ai", "04": "ai health",
      "05": "ai health", "06": "ai"}
bul = {"01": ["Built Med-Qwen-3.5-4B-it in three stages on Qwen3.5-4B-Base: domain-adaptive pretraining, supervised fine-tuning and reinforcement learning with verifiable rewards (GRPO), released as one merged checkpoint on Hugging Face.",
                  "Scored 73.5% on MedQA (USMLE) and 75.2% on PubMedQA at about 66 generated tokens per answer, where the other recent small models in the comparison need 750 to 4,100 tokens for similar MedQA accuracy.",
                  "Cut medical reasoning length about 7x (456 to 66 tokens) at matching MedQA accuracy by training a GRPO RLVR adapter on Qwen3.5-4B with rule-based accuracy, format and length rewards."], "02": [C.EMMA_PRINT], "03": C.PROJECTS[2]["bullets"],
       "04": C.EXPERIENCE[1]["bullets"][:2], "05": C.EXPERIENCE[1]["bullets"][3:4],
       "06": C.EXPERIENCE[0]["bullets"]}
src = {"01": (C.PROJECTS[0]["meta"], C.PROJECTS[0]["url"]), "02": (C.PROJECTS[1]["meta"], "https://github.com/adi274903/EMMA_AI_Accessible"),
       "03": (C.PROJECTS[2]["meta"], C.PROJECTS[2]["url"]),
       "04": ("Carnegie Mellon University, NIST-AIMSEC", ""),
       "05": ("Carnegie Mellon University, NIST-AIMSEC", ""),
       "06": ("Value Global", "")}
for en in ENTRIES:
    n = en["n"]
    en.update(tracks=tr[n], bullets=bul[n], source=src[n][0], url=src[n][1])
    if n == "01":
        en["url"] = "https://huggingface.co/adi274903/Med-Qwen-3.5-4B-it"      # latest release, trained with RLVR
    if n == "02":   # the physician surveys measured the answers (source of +25%); the student survey is app feedback
        en["line"] = ("Rebuilt retrieval over a 20-context corpus on GCP with Gemini and pgvector. Two physician "
                      "surveys measured the answers, and 48 students surveyed the app.")
for n, ex, key, kick in (("07", C.TATA, "3 days → 2 hours", "Credit reporting"),
                         ("08", C.JOCATA, "0.86", "Fraud NLP")):
    row = _metric_row(key.replace("→", "→")) if key in [r[1] for r in C.METRICS] else None
    ENTRIES.append(dict(
        n=n, label="Tata" if n == "07" else "Jocata", year=ex["year"], kicker=kick,
        title="Credit-bureau submission automation" if n == "07" else "Fraud-identification NLP",
        metric=key, metric_note=row[0] if row else "",
        line=(row[2] if row else ""), tags=["SAS", "Databricks PySpark", "automated tests"] if n == "07"
        else ["XGBoost", "SpaCy NER", "REST APIs"],
        tracks="fintech ai" if n == "08" else "fintech", bullets=ex["bullets"],
        source=f'{ex["org"]} · {ex["meta"]}', url=""))
ENTRIES.append(dict(
    n="09", label="ResearchDroid", year="2025", kicker="Distributed systems", title="ResearchDroid",
    metric="3 tiers", metric_note="Android client, Java servlet on Tomcat, MongoDB Atlas, with the arXiv API behind it",
    line="An Android app and a Java servlet that search arXiv, summarize each abstract and log every request for a dashboard.",
    tags=["Java", "Android Studio", "Docker", "MongoDB Atlas"], tracks="ai",
    bullets=["Built a three-tier arXiv search system for a CMU Distributed Systems course: an Android client calls a Java servlet on Tomcat (WAR, Docker) that queries the arXiv API and summarizes abstracts with a custom extractive summarizer, logging each request to MongoDB Atlas for a dashboard of request count, average latency and top search term.",
             "Limits, as stated in the repository: a single servlet service rather than a set of separate services, a word-frequency summarizer rather than a model, only request logs stored, and no deployed instance."],
    source="Carnegie Mellon University, Distributed Systems course", url="https://github.com/adi274903/researchdroid"))
ENTRIES.append(dict(
    n="10", label="Robot arm", year="2026", kicker="Robotics hackathon", title="Robot arm pick-and-hand-over",
    metric="9 of 24", metric_note="logged live runs lifted the object, mostly tuning runs on the last day",
    line="A robot arm, a depth camera and Viam's motion planning, built in 48 hours: it finds a cup or bottle, picks it up and hands it over once a person says yes.",
    tags=["Viam", "YOLO", "MongoDB", "Python"], tracks="ai",
    bullets=["Built a Viam robot-arm pick-and-hand-over system at a 48-hour hackathon: YOLO and a depth camera locate a cup or bottle, Viam's motion service re-plans short collision-aware moves each step, the arm pauses when a person is close, and every run is logged to MongoDB with a failure class (9 of 24 logged live runs lifted the object).",
             "The arm hands the object over only after the operator presses Yes on a web control page, STOP is a clean stop, and the gripper, which has no force limit, closes by position to a width set per object (cup 70 mm, bottle 45 mm).",
             "Of the 24 live runs logged on the last day, 9 lifted the object (bottle 4 of 6, cup 5 of 18); the other 15 were 9 operator stops, 3 errors and 3 other failures. These were mostly tuning runs, not a benchmark."],
    source="Robot48hrs hackathon project", url="https://github.com/rgupta1111/Robot48hrs/tree/adi_1",
    video="https://drive.google.com/file/d/1Q7dwn_tRNeO0iJD7J3-1OeN8daDyMX5G/view?usp=sharing"))
ENTRIES.append(dict(
    n="11", label="MARS-Inspired Healthcare", year="2026", kicker="Healthcare AI evaluation", title="MARS-Inspired Healthcare",
    metric="30 of 30", metric_note="streamed questions answered on Cloud Run with no errors; p50 5,427 ms and p95 10,776 ms per answer, 984 ms median retrieval",
    line="A healthcare-AI evaluation assistant, deployed: nine event-driven services on GCP Cloud Run (Terraform, CI, OpenTelemetry), hybrid retrieval over 15,954 records, streamed answers with cited sources, and a retrieval harness with a random-vector control.",
    tags=["Python", "GCP Cloud Run", "Terraform", "OpenTelemetry", "Qdrant", "Gemma"], tracks="ai health",
    bullets=["Built a healthcare-AI evaluation assistant over a 15,954-row clinical corpus as nine event-driven Python services: a rule router sends each question to SQL and full-text search, Qdrant vector search or a graph leg, an open-weights Gemma model streams the answer, and a citation guard ties each item to its source paper.",
             "Deployed the stack on GCP Cloud Run with Terraform, Docker and GitHub Actions CI (154 tests), instrumented with OpenTelemetry (Cloud Trace and Cloud Monitoring), behind a default-deny API with per-IP rate limits, a daily question cap and a non-root container.",
             "Measured 30 streamed questions at two at a time on a warm instance: 30 of 30 answered, retrieval p50 984 ms and p95 1,498 ms, time to first token p50 2,033 ms and p95 5,993 ms, total p50 5,427 ms, p95 10,776 ms and p99 11,202 ms (n = 30, so p99 is the maximum), at about $0.0004 per question.",
             "Measured retrieval with a reproducible harness on 40 faceted questions with SQL-derived gold: hybrid retrieval scored MRR@8 0.850 against 0.215 for dense search alone (0.963 at depth 20), and a seeded random-vector control scored 0.000.",
             "Limits, as measured: the graph leg added nothing on this suite, BM25 scored 1.000 only because the gold is built from the same filters, no semantic or human-judged result exists, and the corpus fields are LLM extraction records, not ground truth.",
             "In the cloud the nine services share one container on an in-memory bus, and a cold start after idle takes about two minutes. An Azure migration was designed first (Container Apps, Azure OpenAI in Azure AI Foundry, Managed Redis, Key Vault); it was not deployed."],
    source="Personal project, built at a hackathon and then deployed", url="https://github.com/adi274903/MARS-Inspired-Healthcare", demo="https://adi274903.github.io/MARS-Inspired-Healthcare/"))
ENTRIES.append(dict(
    n="12", label="NCM-MoE", year="2026", kicker="Training study", title="NCM-MoE Omni training study",
    metric="170 TFLOPS", metric_note="sustained on 1 RTX PRO 6000 over a 2B-code run; MFU about 34% against an assumed peak",
    line="A from-scratch 1.68B sparse mixture-of-experts over text, image and audio codes on 1 GPU, published as a training study: throughput, ablations, and the audio overfit.",
    tags=["PyTorch", "Mixture-of-Experts", "DAC", "DINOv2"], tracks="ai",
    bullets=['Trained a from-scratch 1.68B sparse mixture-of-experts (about 364M active per token, 6 experts) on text, image and audio codes on 1 RTX PRO 6000, sustaining about 170 TFLOPS (about 65k codes/s) over a 2,006-step, 2B-code run.', "Cut the audio codec's cost by switching DAC from 44.1 kHz to 16 kHz: encode time per micro-batch fell from 0.690 to 0.262 seconds and throughput rose from 145 to 170 TFLOPS.", 'Text and image learned (held-out CE 3.34 and 1.76 against baselines of 4.90 and 4.12); audio overfit, with training CE 1.001 against held-out 1.775 and held-out audio CE rising from 1.52 at step 753 to 1.78.', 'Published as a training study, not a model: MFU about 34% against an assumed 500 TFLOPS peak, the single-factor ablations, what broke, and what I would change with 8 GPUs. No weights are released.'],
    source="Personal project", url="https://github.com/adi274903/ncm-omni/blob/main/STUDY.md"))
ENTRIES.append(dict(
    n="13", label="Diplomacy", year="2026", kicker="Self-improvement harness", title="Diplomacy self-improvement harness",
    metric="0.150 \u2192 0.195", metric_note="lie-detection AUPRC on a 1,200-message held-out human test, after a playbook written by Claude Opus 5.5",
    line="LLM agents play Diplomacy and judge each other's messages for lies; Claude Opus reviews the games and rewrites a shared trust playbook, and a statistical gate on human data decides what is kept.",
    tags=["Python", "Rust", "Claude Opus 5.5", "GCP"], tracks="ai",
    bullets=["Delivered a self-play harness in which 4 open reasoning models play Diplomacy, label their own messages truthful or deceptive and judge every message they receive, while Claude Opus 5.5 reviews each finished game with its decision-trace graph and rewrites a shared trust playbook, across 153 self-play games, 117 Opus reviews and 69 candidate playbooks.",
             "Raised lie-detection AUPRC from 0.150 to 0.195 (95% CI of the gain +0.016 to +0.087) and cut calibration error (ECE) from 0.275 to 0.143 on a 1,200-message held-out human test from the Peskov et al. (ACL 2020) deception dataset, by an Opus-learned playbook, with a paired cluster bootstrap gate that kept 2 of 69 candidate playbooks.",
             "Reported the limits: on the paper's lie-F1 at a 0.5 cutoff the harness scores 18.4 against 20.9 for LSTM+Power+BERT, 27.0 for the best model and 22.5 for humans, so it does not beat the supervised baselines, and the loop is iterated self-improvement with an external critic, not strong RSI.",
             "Deployed the harness on a GCP VM behind a Rust gateway (response cache, spend caps, retries) with live dashboards that replay recorded games at $0 in API credit, covered by 43 Python and 15 Rust tests."],
    source="Personal project, with one outside contributor", url="https://github.com/adi274903/diplomacy-rsi-harness", demo="https://34-59-183-174.sslip.io/ui/rsi/"))
for en in ENTRIES:
    en["chart"] = (_chart_for(en["n"]) if en["n"] == "01" else
                   f'<div class="dw">{_chart_for(en["n"])}</div><div class="mw">{_chart_for(en["n"], 360)}</div>')
    en["slug"] = f'case-{en["n"]}.html'

# ------------------------------------------------------------------ evidence matrix
CONCEPTS = [
    ("Retrieval & RAG", r"retriev|\bRAG\b|Qdrant|pgvector|vector"),
    ("Fine-tuning & training", r"fine-tun|pretrain|DoRA|SFT"),
    ("Evaluation & benchmarks", r"evaluat|benchmark|judge|skew|\bF1\b|survey|RACE|validated|queries|tests"),
    ("Agents & tool use", r"agent|MCP|tool"),
    ("Data engineering", r"SQL|PySpark|Databricks|SAS|pipeline|preprocess"),
    ("Classical ML & NLP", r"XGBoost|SpaCy|\bNER\b|NLP"),
]
MCOLS = [(en["label"], en["bullets"]) for en in ENTRIES if en["n"] not in ("09", "10", "12", "13")] + [("Stealth", C.STEALTH["bullets"])]   # the skills matrix is about the AI and data work


def matrix_svg():
    hits = [[sum(1 for b in bl if re.search(rx, b, re.I)) for _, bl in MCOLS] for _, rx in CONCEPTS]
    return CH.matrix([c for c, _ in CONCEPTS], [l for l, _ in MCOLS], hits,
                     "resume bullets mentioning each area")


TIMELINE = [    # newest first: top row is now, bottom row is where it started
    ("Med-Qwen \u00b7 clinical SLM", 2026.78, 2026.95, True),
    ("Value Global \u00b7 AI engineer", 2026.5, 2026.95, True),
    ("NIST-AIMSEC \u00b7 research", 2025.25, 2026.37, True),
    ("EMMA \u00b7 capstone", 2025.58, 2025.92, False),
    ("Stealth startup \u00b7 co-founder", 2025.42, 2025.75, False),
    ("CMU \u00b7 MISM", 2024.58, 2025.92, False),
    ("Tata Capital \u00b7 credit report", 2024.08, 2024.5, False),
    ("Jocata \u00b7 fraud NLP", 2023.58, 2023.92, False),
]

# ------------------------------------------------------------------------ pieces
ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
        "%3Crect width='32' height='32' rx='7' fill='%23f2f2ee'/%3E"
        "%3Cpath d='M8 25 L15.5 7.5 L23 25' fill='none' stroke='%231a1f1d' stroke-width='3.2' stroke-linejoin='round' stroke-linecap='round'/%3E"
        "%3Cpath d='M12.5 20 L17 16.5 L19.5 18.5 L26 11' fill='none' stroke='%23ff7a5c' stroke-width='2.4' stroke-linejoin='round' stroke-linecap='round'/%3E%3C/svg%3E")
MAIL = f"mailto:{C.EMAIL}?subject=" + "Let%27s%20talk"

# photographs of the places in the record (Wikimedia Commons, credited in the footer); never presented as his own pictures
PLACES = {   # key -> (file, what the caption says, alt)
    "houston": ("houston.webp", "Houston, the nearest big city to Tomball, TX, where Value Global is based.", "Skyline of downtown Houston under a blue sky"),
    "pittsburgh": ("pittsburgh.webp", "Pittsburgh, where Carnegie Mellon University is.", "Carnegie Mellon University campus buildings in Pittsburgh"),
    "mumbai": ("mumbai.webp", "Mumbai, where Tata Capital is based.", "Mumbai skyline seen across the water with sailing boats"),
    "hyderabad": ("hyderabad.webp", "Hyderabad, where Jocata is based.", "The Charminar monument in Hyderabad at night"),
}
CITY_OF = {"Value Global": "houston", "Carnegie": "pittsburgh", "Tata": "mumbai", "Jocata": "hyderabad"}


def _credits():
    import json
    rows = json.loads((HERE / "src/assets/places/credits.json").read_text())
    by = {}
    for r in rows:
        key = next((k for k, (f, _, _) in PLACES.items() if r["file"].split("/")[-1].startswith(
            {"houston": "buildings-city-houston", "pittsburgh": "carnegie-mellon", "mumbai": "mumbai-skyline",
             "hyderabad": "charminar-hyderabad"}[k])), None)
        if key:
            by[key] = r
    return by


def credits_html():
    by = _credits()
    parts = []
    for k in ("houston", "pittsburgh", "mumbai", "hyderabad"):
        r = by[k]
        parts.append(f'<a href="{e(r["page"])}" rel="noopener">{e(r["title"])}</a> by {e(r["creator"])}, {e(r["license"])}')
    return "Photographs of cities, via Wikimedia Commons: " + "; ".join(parts) + "."


CHAT_BTN = ""


def shell(title, desc, body, depth_attr="", page="index", extra_js="", fab=True, credits=False, bodycls=""):
    cur = lambda n: ' aria-current="page"' if page == n else ""
    nav = (f'<a href="index.html#work">Work</a><a class="mh" href="index.html#experience">Experience</a>'
           f'<a class="mh" href="index.html#research">Research</a><a href="ask.html"{cur("ask.html")}>Ask</a>'
           f'<a href="index.html#contact">Contact</a>'
           f'<button class="thm" id="tg" type="button" aria-label="Switch between dark and light"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>')
    cr = f'<p class="cr" id="credits">{credits_html()}</p>' if credits else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta name="color-scheme" content="dark light"><meta name="theme-color" content="#0c0a08">
<link rel="icon" href="{ICON}">
<link rel="preload" href="fonts/Newsreader-500.woff" as="font" type="font/woff" crossorigin>
<link rel="preload" href="fonts/Inter-400.woff" as="font" type="font/woff" crossorigin>
<link rel="stylesheet" href="styles.css?v={VER}">
<script>document.documentElement.classList.add("js");try{{var t=localStorage.getItem("th");if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
</head><body{bodycls}>
<header class="topbar"><a class="wm" href="index.html"><img src="{ICON}" width="28" height="28" alt="">{e(NAME)}</a><nav aria-label="Main">{nav}</nav></header>
<main>{body}</main>
<footer class="foot"><p class="cr">© {e(NAME)}. Logos and marks shown on this site are the trademarks of their respective owners. They appear only to identify the tools, models, publishers and organisations named, and imply no affiliation, sponsorship or endorsement. Icons come from Simple Icons (CC0) and LobeHub Icons (MIT); logos of employers are used to identify roles I held.</p>{cr}</footer>
{extra_js}<script src="app.js?v={VER}" defer></script></body></html>"""


BLURB = {
    "01": "A small clinical reasoning model that beats MedGemma on all five benchmarks I ran. I continued pretraining Qwen3.5 on medical text, fine-tuned it on clinical reasoning data, then trained it with reinforcement learning on rule-based rewards (GRPO), which cut its reasoning about sevenfold at the same MedQA accuracy. It is published on Hugging Face.",
    "02": "I rebuilt the retrieval behind a clinical education podcast platform so residents get more accurate, more complete answers, using Gemini and pgvector on GCP. Physicians rated the answers, and students surveyed the app.",
    "03": "A research assistant that pulls from six scholarly sources. I benchmarked open models against Claude on Deep Research Bench and showed that abstract-only retrieval is what limits it.",
    "04": "At CMU I built an evaluation pipeline that turns thousands of full-text papers into schema-bound records. Two extractor models, a DeepSeek judge and a human verifier keep the results consistent from run to run.",
    "05": "A patient-facing agent that turns a plain-language question into the right billing code. MedGemma works out the intent and deterministic SQL does the pricing across hospital price files, so the answer is reproducible.",
    "06": "At Value Global I built an agentic proof of concept for chemical safety data sheets, combining vector search with graph traversal. I also built governed MCP tool access to Oracle ERP.",
    "07": "I moved legacy SAS credit-bureau reporting onto Databricks PySpark with automated tests, turning a multi-day manual prep into a short automated run.",
    "08": "An NLP pipeline that flags fraud in text messages and cost data, using XGBoost and SpaCy entity recognition, served through REST APIs.",
    "10": "A 48-hour hackathon build: a robot arm that finds a cup or bottle with a depth camera and a YOLO detector, plans short collision-aware moves through Viam, pauses when a person is close, and hands the object over only after a person presses Yes. Every run is logged to MongoDB with a failure class.",
    "12": "A from-scratch sparse mixture-of-experts over text, image and audio, trained on 1 GPU at about 170 TFLOPS and written up as a training study: what was measured, the ablations, and why audio overfit.",
    "11": "A healthcare-AI evaluation assistant: nine event-driven services, hybrid retrieval over 15,954 records, streamed answers with cited sources, and a retrieval harness whose random-vector control scores zero. An Azure migration is designed, not deployed.",
    "09": "A distributed-systems course project: an Android app and a Java servlet that search arXiv, summarize each abstract with a simple extractive summarizer, and log every request to MongoDB for a dashboard of requests, latency and top searches.",
}


def work_row(en):
    tags = "".join(f"<li>{''.join(ic(s, n) for s, n in icons_in(t)[:1])}{e(t)}</li>" for t in en["tags"][:4])
    n = en["n"]
    return (f'<li data-n="{n}" data-tr="{en["tracks"]}" data-reveal>'
            f'<button class="wn" type="button" aria-controls="wf-{n}" aria-expanded="false">'
            f'<span class="wt">{e(en["title"])}</span><span class="wm">{e(en["kicker"])}, {e(en["year"])}</span></button>'
            f'<p class="wb">{e(BLURB[n])}</p><ul class="chips">{tags}</ul>'
            f'<div class="wf" id="wf-{n}"><div class="big">{e(en["metric"])}</div><p class="note">{e(en["metric_note"])}</p>{en["chart"]}</div>'
            f'<div class="wa"><button class="show" type="button">Show numbers</button><a href="{en["slug"]}">Case study</a></div></li>')


HIGHLIGHTS = [   # (entry number, one line on why it matters, external link label, external link) - presentation only, no new numbers
    ("01", "A full post-training pipeline, released on Hugging Face, with a contamination audit and an honest comparison table.",
     "Model on Hugging Face", "https://huggingface.co/adi274903/Med-Qwen-3.5-4B-it"),
    ("12", "Trained from scratch on 1 GPU and written up as a study: throughput, ablations, and what failed.",
     "Training study on GitHub", "https://github.com/adi274903/ncm-omni/blob/main/STUDY.md"),
    ("04", "Research-scale evaluation with an LLM judge and a human verifier, behind a paper on arXiv.",
     "Paper on arXiv", C.ARXIV),
    ("11", "A 9-service system with an evaluation harness that includes a random-vector control.",
     "Live demo and code", "https://adi274903.github.io/MARS-Inspired-Healthcare/"),
]


def highlights():
    cards = []
    for n, why, lab, href in HIGHLIGHTS:
        en = next(x for x in ENTRIES if x["n"] == n)
        cards.append(f'<li><a class="ht" href="{en["slug"]}">{e(en["title"])}</a>'
                     f'<span class="hm"><b>{e(en["metric"])}</b> {e(en["metric_note"])}</span>'
                     f'<p>{e(why)}</p>'
                     f'<div class="ha"><a href="{en["slug"]}">Case study</a><a href="{href}" rel="noopener">{e(lab)}</a></div></li>')
    return ('<section id="highlights"><h2 class="sh" data-reveal>Start with these 4.</h2>'
            '<p data-reveal>The strongest evidence: post-training, training from scratch, evaluation research and systems.</p>'
            f'<ol class="hl">{"".join(cards)}</ol></section>')


def stage_panes():
    out = ['<div class="pane me on" data-pane="me"><figure><img src="me.webp" width="640" height="640" '
           f'alt="Portrait of {e(NAME)}" decoding="async" fetchpriority="high">'
           f'<figcaption>{e(NAME)}, {e(C.LOCATION)}. {e(C.AVAILABILITY)}.</figcaption></figure></div>']
    for en in ENTRIES:
        chart = _chart_for(en["n"])
        out.append(f'<div class="pane" data-pane="w{en["n"]}" aria-hidden="true"><div class="fill">'
                   f'<span class="ttl">{e(en["title"])}</span><div class="big">{e(en["metric"])}</div>'
                   f'<p class="note">{e(en["metric_note"])}</p>{chart}</div></div>')
    for k, (f, cap, alt) in PLACES.items():
        out.append(f'<div class="pane" data-pane="{k}" aria-hidden="true"><figure><img src="places/{f}" width="1500" height="1000" '
                   f'alt="{e(alt)}" loading="lazy" decoding="async"><figcaption>{e(cap)} <a href="#credits">Photo credit</a></figcaption></figure></div>')
    return "".join(out)


def mq_table():
    order = [2, 1, 3, 4]          # Med-Qwen first, then its base, then the two comparison models (left to right)
    head = "".join(f'<th class="c{i}{" us" if i == 2 else ""}" scope="col">{e("Med-Qwen" if i == 2 else MQ_HEAD[i])}</th>' for i in order)
    head = '<th scope="col">Benchmark</th>' + head
    body = ""
    for r in MQ_ROWS:
        tds = "".join(f'<td class="c{i}{" us" if i == 2 else ""}" data-v="{e(r[i])}">{e(r[i])}</td>' for i in order)
        body += f'<tr><th scope="row">{e(r[0])}</th>{tds}</tr>'
    return (f'<div class="tblw"><table class="cmp" id="cmp" data-sel="all">'
            f'<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
            f'<p class="cap">MedQA (USMLE 4-option), PubMedQA, MedMCQA, GPQA Diamond and MMLU Med (four subjects). '
            f'Generative evaluation: each model reasons, then answers, with greedy decoding, one shared prompt and parser, in my own harness. '
            f'Most differences sit inside the 95% confidence intervals, so near-ties are ties, and GPQA Diamond favours models that answer briefly. '
            f'Benchmark overlap: 0.03% of the RLVR prompt pool matched a benchmark question verbatim; the SFT and DAPT data were not fully audited. '
            f'Source: <a class="ln" href="https://huggingface.co/adi274903/Med-Qwen-3.5-4B-it" rel="noopener">the Med-Qwen-3.5-4B-it model card</a>.</p>')


def mq_verdict():
    w = {n: sum(won) for n, won in mq_wins()}
    k = list(w.items())
    return (f"Med-Qwen beats MedGemma-1.5-4B on <em>{words_of(k[0][1])} of five</em> benchmarks, Qwen3.5-4B on "
            f"<em>{words_of(k[2][1])} of five</em>, and Gemma-4-E4B on <em>{words_of(k[1][1])} of five</em>. "
            f"It does so in about 66 generated tokens per answer.")


def skills_list():
    hits = [(c, [lab for lab, bl in MCOLS if any(re.search(rx, b, re.I) for b in bl)],
             sum(1 for _, bl in MCOLS for b in bl if re.search(rx, b, re.I))) for c, rx in CONCEPTS]
    mx = max(t for _, _, t in hits)
    return "".join(
        f'<li data-reveal><span class="a">{e(c)}</span><div class="m"><div class="bar2" role="img" aria-label="{e(c)}: {t} resume bullets">'
        f'<i style="--w:{100 * t / mx:.0f}%"></i></div><span class="who">{t} {'bullet' if t == 1 else 'bullets'} across {e(", ".join(who))}</span></div></li>'
        for c, who, t in hits)


# ---- home page, copied from the Canva design (text, order, layout); logos replaced by real marks ----
BAND = [("73.5%", "MedQA, 4B medical model"), ("3d → 2h", "credit-report prep"),
        ("~8s → 2s", "safety retrieval"), ("0.86", "F1, fraud identification")]
BRANDS = [("claude", "Claude"), ("anthropic", "Anthropic"), ("openai", "OpenAI"), ("googlegemini", "Gemini"), ("gemma", "Gemma"),
          ("qwen", "Qwen"), ("huggingface", "Hugging Face"), ("qdrant", "Qdrant"), ("mongodb", "MongoDB"), ("googlechrome", "Chrome")]
# card text as shown in the design: (category, metric, caption, title, blurb, tags)
CARDS = {
    "01": ("Healthcare AI", "73.5%", "MedQA (USMLE) at ~66 generated tokens per answer", "Med-Qwen-3.5-4B-it",
           "A compact clinical reasoning model that answers in about a seventh of the length.", ["Qwen3.5-4B-Base", "LoRA", "GRPO (RLVR)", "vLLM"]),
    "02": ("Healthcare AI", "+25%", "physician-rated accuracy and completeness", "EMMA AI Clinical Education Platform",
           "Rebuilt retrieval for a resident podcast platform.", ["GCP", "Gemini", "pgvector"]),
    "03": ("Research", "0.0668", "RACE score vs 0.4201 for Claude Sonnet 3.7", "Personal Learning Portal",
           "A six-source research assistant, benchmarked honestly against Claude.", ["PyTorch", "Mistral-7B", "BART", "Claude Sonnet 3.7"]),
    "04": ("Evaluation", "17,167", "schema-bound records, zero run-to-run skew", "NIST-AIMSEC evaluation records",
           "Consistent structured records extracted from research papers.", ["Gemma3-12B", "Gemma4-26B-A4B", "DeepSeek-R1", "Temperature 0"]),
    "05": ("Healthcare AI", "82→91%", "CPT/HCPCS selection over 465 synthetic queries", "Patient-facing pricing agent",
           "Finds the right billing code, then prices it with plain SQL.", ["MedGemma", "SQL", "Hospital MRFs"]),
    "06": ("Retrieval", "~8s→2s", "retrieval over ~1,000 safety data sheets", "Chemical safety retrieval, governed MCP",
           "Fast, governed retrieval plus controlled access to Oracle ERP tools.", ["Qdrant", "Neo4j", "AWS Bedrock", "MCP"]),
    "07": ("Data", "3d→2h", "submission preparation time", "Credit-bureau submission automation",
           "Legacy SAS reporting migrated to Databricks PySpark.", ["SAS", "Databricks PySpark", "Automated tests"]),
    "08": ("Data", "0.86", "F1 for fraud identification", "Fraud-identification NLP",
           "End-to-end NLP over text messages and costs, served through REST APIs.", ["XGBoost", "spaCy NER", "REST APIs"]),
    "09": ("Systems", "3 tiers", "Android client, Java servlet, MongoDB Atlas", "ResearchDroid",
           "arXiv search and abstract summaries on Android.", ["Java", "Apache Tomcat", "Android Studio", "Docker"]),
    "10": ("Systems", "9 / 24", "logged live runs lifted the object", "Robot arm pick-and-hand-over",
           "A hackathon arm that finds, picks and safely hands over a cup or bottle.", ["Viam", "YOLO", "MongoDB", "Python"]),
    "11": ("Healthcare AI", "30 / 30", "streamed questions answered without errors", "MARS-Inspired Healthcare",
           "Nine event-driven services that help evaluate healthcare AI from a clinical corpus.", ["Python", "GCP Cloud Run", "Terraform", "OpenTelemetry"]),
    "12": ("Training", "~170 TFLOPS", "sustained on one RTX PRO 6000 (~34% MFU)", "NCM-MoE Omni training study",
           "A sparse text, image and audio mixture-of-experts trained from scratch on one GPU.", ["PyTorch", "Mixture-of-Experts", "DAC", "DINOv2"]),
}
CARDS["13"] = ("Research", "0.150\u21920.195", "lie-detection AUPRC on held-out human games", "Diplomacy self-improvement harness",
               "Agents play Diplomacy and judge each other's messages for lies; Claude Opus rewrites their trust playbook and a statistical gate decides.",
               ["Python", "Rust", "Claude Opus 5.5", "GCP"])
WIDE = {"01", "06", "12"}
FULL = {"13"}
# mini chart in each card header, drawn from numbers the case page already states
BARS = {"03": [0.0668, 0.4201], "04": [28023, 15944, 17167], "05": [82, 91], "06": [8, 2], "07": [72, 2],
        "11": [984, 5427, 10776], "12": [3.34, 1.76, 1.78], "13": [0.150, 0.195]}
BAR_NOTE = {"03": "RACE: Mistral-7B 0.0668 and Claude Sonnet 3.7 0.4201", "04": "28,023-paper list, 15,944 papers, 17,167 records",
            "05": "CPT/HCPCS selection 82% before, 91% after", "06": "retrieval time 8 seconds before, 2 seconds after",
            "07": "submission prep 3 days (72 hours) before, 2 hours after",
            "11": "median retrieval 984 ms, p50 5,427 ms, p95 10,776 ms", "12": "held-out cross-entropy, text 3.34, image 1.76, audio 1.78",
            "13": "AUPRC 0.150 baseline, 0.195 with the Opus-learned playbook"}


def _bars(n):
    v = BARS[n]
    mx = max(v)
    hot = len(v) - 1 if n in ("03", "04", "05", "06", "07", "11", "12", "13") else 0
    bars = "".join(f'<i{" class=hot" if i == hot else ""} style="height:{max(4, 100 * x / mx):.0f}%"></i>' for i, x in enumerate(v))
    return f'<div class="cv bars" role="img" aria-label="{e(BAR_NOTE[n])}">{bars}</div>'


def _donut(frac_parts, big, small, label):
    import math
    r, c = 34, 2 * math.pi * 34
    off, segs = 0.0, ""
    for frac, cls in frac_parts:
        segs += (f'<circle class="{cls}" cx="44" cy="44" r="{r}" fill="none" stroke-width="14" '
                 f'stroke-dasharray="{c * frac - 1.5:.1f} {c:.1f}" stroke-dashoffset="{-off * c:.1f}" transform="rotate(-90 44 44)"/>')
        off += frac
    return (f'<div class="cv donut" role="img" aria-label="{e(label)}"><svg viewBox="0 0 88 88" width="88" height="88">{segs}</svg>'
            f'<div><b>{e(big)}</b><span>{e(small)}</span></div></div>')


NET = ('<div class="cv net" role="img" aria-label="Three tiers: Android client, Java servlet, MongoDB Atlas, with the arXiv API behind it">'
       '<svg viewBox="0 0 240 100" preserveAspectRatio="xMidYMid slice"><g class="ln2"><path d="M20 70 L70 30 L120 66 L170 24 L220 62"/><path d="M70 30 L96 92"/>'
       '<path d="M120 66 L150 96"/><path d="M170 24 L196 -4"/></g><circle class="hot" cx="20" cy="70" r="4"/><circle class="hot" cx="170" cy="24" r="4"/>'
       '<circle cx="70" cy="30" r="3"/><circle cx="120" cy="66" r="3"/><circle cx="220" cy="62" r="3"/><circle cx="96" cy="92" r="3"/>'
       '<circle cx="150" cy="96" r="3"/></svg></div>')


def card_visual(n):
    if n in BARS:
        return _bars(n)
    if n == "08":
        return _donut([(0.86, "hot"), (0.14, "off")], "0.86", "F1 score", "F1 score 0.86")
    if n == "09":
        return NET
    if n == "10":
        return _donut([(9 / 24, "hot"), (9 / 24, "t2"), (3 / 24, "t3"), (3 / 24, "off")], "9 / 24", "Outcome of all 24 runs",
                      "Robot arm, 24 logged runs: 9 lifted the object, 9 stopped by the operator, 3 other failures, 3 errors")
    return ""


def card(en):
    n = en["n"]
    cat, metric, cap, title, blurb, tags = CARDS[n]
    tg = "".join(f"<li>{e(t)}</li>" for t in tags)
    return (f'<li class="card{" w" if n in WIDE else ""}{" full" if n in FULL else ""}" data-reveal>{card_visual(n)}'
            f'<div class="cb2"><div class="ck"><span>{e(cat)}</span><span>{n}</span></div>'
            f'<div class="cm">{e(metric)}</div><p class="cn">{e(cap)}</p>'
            f'<h3><a href="{en["slug"]}">{e(title)}</a></h3><p class="cb">{e(blurb)}</p>'
            f'<ul class="chips">{tg}</ul><a class="rc" href="{en["slug"]}">Read case study <span aria-hidden="true">→</span></a></div></li>')


def logo_tile(slug, name):
    return f'<span class="pl" title="{e(name)}"><svg class="ic" width="26" height="26" aria-hidden="true"><use href="icons.svg?v={VER}#i-{slug}"/></svg></span>'


XP = [  # (org key, shown name, dates, role, one line, case numbers)  as in the design
    ("Value Global", "Value Global", "Jul 2026 – present", "AI Engineer",
     "Chemical-safety retrieval, governed Oracle ERP tools and PII removal.", ["06"]),
    ("Carnegie", "Carnegie Mellon University · NIST-AIMSEC", "Jan 2025 – May 2026", "Research Assistant",
     "Evaluation pipelines, medical knowledge research and a patient pricing agent.", ["04", "05"]),
    ("Stealth", "Stealth Startup", "Jun – Sep 2025", "Co-Founder & AI Engineer",
     "Prototyped the test definitions and unit-test layer of a hardware-validation test suite.", []),
    ("Tata", "Tata Capital", "Feb – Jun 2024", "Business Analyst Intern",
     "Credit-reporting migration from SAS to Databricks PySpark.", ["07"]),
    ("Jocata", "Jocata Financial Advisory", "Aug – Nov 2023", "Data Scientist Intern",
     "Fraud-identification NLP.", ["08"]),
]
# toolbox as in the design: (label, icon slug or None). No mark is invented where none exists.
TOOLBOX = [("Qwen3.5-4B-Base", "qwen"), ("LoRA", None), ("GRPO (RLVR)", None), ("vLLM", "vllm"), ("GCP", "googlecloud"), ("Gemini", "googlegemini"),
           ("pgvector", "postgresql"), ("PyTorch", "pytorch"), ("Mistral-7B", "mistralai"), ("BART", None), ("Claude Sonnet 3.7", "claude"),
           ("Deep Research Bench", None), ("Gemma3-12B", "gemma"), ("Gemma4-26B-A4B", "gemma"), ("DeepSeek-R1", "deepseek"), ("Temperature 0", None),
           ("MedGemma", "gemma"), ("SQL", None), ("Hospital MRFs", None), ("Qdrant", "qdrant"), ("Neo4j", "neo4j"), ("AWS Bedrock", "amazonwebservices"),
           ("MCP", None), ("SAS", None), ("Databricks PySpark", "databricks"), ("Automated tests", None), ("XGBoost", None), ("spaCy NER", "spacy"),
           ("REST APIs", None), ("Java", "openjdk"), ("Apache Tomcat", "apachetomcat"), ("Android Studio", "androidstudio"), ("Docker", "docker"),
           ("MongoDB Atlas", "mongodb"), ("Viam", None), ("YOLO", None), ("MongoDB", "mongodb"), ("Python", "python"), ("GCP Cloud Run", "googlecloud"),
           ("Terraform", "terraform"), ("OpenTelemetry", "opentelemetry"), ("Gemma", "gemma"), ("Mixture-of-Experts", None), ("DAC", None), ("DINOv2", "meta")]
FOCUS_D = ["Retrieval & RAG", "Model training", "Evaluation", "Agents", "Data engineering", "NLP"]
HONOR_LINKS = {"Kaggle": "https://www.kaggle.com/competitions/11785-hw-2-p-2-face-verification-spring-2025/leaderboard",
               "AMIA": "https://workshopamia2025.github.io/AMIA-KDDM-2025/posters/KDDM_Poster%5BCMU%5D.pdf"}


def _slug(t):
    return re.sub(r"[^a-z]+", "-", t.lower()).strip("-")


def home():
    by_n = {x["n"]: x for x in ENTRIES}
    cards = "".join(card(en) for en in ENTRIES)
    band = "".join(f'<li><b>{e(v)}</b><span>{e(t)}</span></li>' for v, t in BAND)
    brands = "".join(f'<li>{ic(s, n)}<span>{e(n)}</span></li>' for s, n in BRANDS)
    tools = "".join(
        (f'<li><span class="tl"><svg class="ic" width="22" height="22" aria-hidden="true"><use href="icons.svg?v={VER}#i-{s}"/></svg></span>' if s else '<li>')
        + f'<span>{e(n)}</span></li>' for n, s in TOOLBOX)
    focus = "".join(f"<li>{e(f)}</li>" for f in FOCUS_D)
    xp = ""
    for key, name, when, role, line, cases in XP:
        org = next(x["org"] for x in C.EXPERIENCE if key in x["org"])
        links = "".join(f'<a href="{by_n[c]["slug"]}">Case {c}: {e(CARDS[c][3])} →</a>' for c in cases)
        xp += (f'<li data-reveal>{co_logo(org)}<span class="when">{e(when)}</span><div><h3>{e(name)}</h3><p class="role">{e(role)}</p>'
               f'<p class="ln1">{e(line)}</p>{f"<p class=cl>{links}</p>" if links else ""}</div></li>')

    def _pub(p):
        v = (p["venue"] + " " + p["url"]).lower()
        logo = logo_tile("arxiv", "arXiv") if "arxiv" in v else logo_tile("ieee", "IEEE") if "ieee" in v else '<span class="pl mono" aria-hidden="true">P</span>'
        lab = "arXiv" if "arxiv" in v else p["venue"]
        return f'<li>{logo}<div><a class="pt" href="{p["url"]}" rel="noopener">{e(p["title"])}</a><span>{e(lab)} ↗</span></div></li>'
    pubs = "".join(_pub(p) for p in C.PUBLICATIONS)
    pubs += (f'<li><span class="pl mono" aria-hidden="true">AMIA</span><div><a class="pt" href="{HONOR_LINKS["AMIA"]}" rel="noopener">'
             f'AMIA workshop poster (KDDM 2025, Carnegie Mellon)</a><span>Poster PDF ↗</span></div></li>'
             f'<li>{logo_tile("kaggle", "Kaggle")}<div><a class="pt" href="{HONOR_LINKS["Kaggle"]}" rel="noopener">'
             f'Kaggle face-verification competition (CMU course)</a><span>Leaderboard ↗</span></div></li>')
    edu = (f'<li><span class="pl"><img src="logos/cmu.png" width="30" height="30" alt="" loading="lazy" decoding="async"></span>'
           f'<div><span class="pt">Carnegie Mellon University</span><span>MISM-BIDA, master’s</span></div></li>'
           f'<li><span class="pl mono" aria-hidden="true">REVA</span><div><span class="pt">REVA University</span><span>B.Tech · capstone award</span></div></li>')
    return f"""<section class="hero2" id="top"><div class="wrap hg">
<div><p class="eyebrow">AI Engineer · {e(C.LOCATION.split(",")[0])} · Open to roles</p>
<h1 data-rise style="--i:0">Building AI agents that <em>earn trust</em> in healthcare.</h1>
<p class="lede2" data-rise style="--i:1">I work on retrieval, agents and model training, then measure them honestly: benchmarks, baselines and the runs that didn’t work.</p>
<div class="cta" data-rise style="--i:2"><a class="btn p" href="#work">See the work</a><a class="btn o" href="ask.html">Ask my record</a><a class="btn o" href="contact.html">Book a chat</a></div></div>
<figure class="pc" data-rise style="--i:3"><img src="me.webp" width="640" height="640" alt="Portrait of {e(NAME)}" decoding="async" fetchpriority="high">
<figcaption><b>{e(NAME)}</b><span>AI Engineer · {e(C.LOCATION.split(",")[0])}</span></figcaption></figure></div>
<div class="wrap"><ul class="band" aria-label="Selected results">{band}</ul></div></section>

<section class="brands" aria-label="Models and platforms"><div class="wrap"><p class="eyebrow">Models &amp; platforms I work with</p><ul>{brands}</ul></div></section>

<section id="work"><div class="wrap"><h2 class="sh" data-reveal>Selected work</h2>
<p class="sub2" data-reveal>Thirteen case studies across clinical AI, retrieval, evaluation and systems. Each opens with its numbers, charts and limits.</p>
<ol class="cards" id="cards">{cards}</ol></div></section>

<section id="experience"><div class="wrap"><h2 class="sh" data-reveal>Experience</h2>
<p class="sub2" data-reveal>From credit analytics to clinical AI.</p>
<ol class="xp2">{xp}</ol></div></section>

<section id="research"><div class="wrap two"><div><h2 class="sh" data-reveal>Research</h2><ul class="pl-list" data-reveal>{pubs}</ul></div>
<div><h2 class="sh" data-reveal>Education</h2><ul class="pl-list" data-reveal>{edu}</ul></div></div></section>

<section id="toolbox"><div class="wrap"><h2 class="sh" data-reveal>Toolbox</h2>
<p class="sub2" data-reveal>The stack behind the case studies.</p>
<p class="eyebrow dim">Focus</p><ul class="focus" aria-label="Focus areas">{focus}</ul>
<p class="eyebrow dim" style="margin-top:34px">Tools used across the case studies</p>
<ul class="toolgrid" aria-label="Tools used across the work">{tools}</ul></div></section>

<section class="contact2" id="contact"><div class="wrap"><p class="eyebrow">Contact</p>
<h2 data-reveal>Let’s build something <em>measurable</em>.</h2>
<div class="cta" data-reveal><a class="btn lt" href="contact.html">Send a message</a><a class="btn o" href="{MAIL}">{e(C.EMAIL)}</a>
<a class="btn o" href="{C.GITHUB}" rel="noopener">GitHub</a><a class="btn o" href="{C.LINKEDIN}" rel="noopener">LinkedIn</a></div></div></section>"""


def case(i):
    en = ENTRIES[i]
    prev_ = ENTRIES[i - 1] if i else None
    next_ = ENTRIES[i + 1] if i + 1 < len(ENTRIES) else None
    tmap = dict(TRACKS)
    trk = "".join(f"<li>{e(tmap[t])}</li>" for t in en["tracks"].split())
    tags = "".join(f"<li>{''.join(ic(s, n) for s, n in icons_in(t)[:1])}{e(t)}</li>" for t in en["tags"])
    bl = "".join(f"<li>{fmt(b)}</li>" for b in en["bullets"])
    link = (f'<a class="btn p" href="{_linkify(en["url"])}" rel="noopener">View project</a>' if en["url"] else "")
    link += (f'<a class="btn" href="{en["demo"]}" rel="noopener">Try the live demo</a>' if en.get("demo") else "")
    link += (f'<a class="btn" href="{en["video"]}" rel="noopener">Watch the demo video</a>' if en.get("video") else "")
    pn = ((f'<a class="btn" href="{prev_["slug"]}">Previous: {e(prev_["title"])}</a>') if prev_ else
          '<a class="btn" href="index.html#work">All work</a>')
    pn += (f'<a class="btn" href="{next_["slug"]}">Next: {e(next_["title"])}</a>' if next_ else
           '<a class="btn p" href="contact.html">Get in touch</a>')
    src = f'{e(en["year"])}' + (f', {e(en["source"])}' if en["source"] else "")
    body = f"""<div class="page">
<div class="top">
<div><h1 data-rise>{e(en["title"])}</h1>
<p class="sub" data-rise style="--i:1">{e(en["kicker"])}, {src}</p>
<div class="bigm" data-rise style="--i:2"><b>{e(en["metric"])}</b><span>{e(en["metric_note"])}</span></div></div>
<div class="fig" data-rise style="--i:3">{en["chart"]}</div></div>
<div class="cols"><div><h3 data-reveal>What I built</h3><ul class="b">{"".join(f'<li data-reveal>{fmt(b)}</li>' for b in en["bullets"])}</ul>
<p class="cap" data-reveal>{fmt(en["line"])}</p><div class="cta" data-reveal>{link}</div></div>
<div><h3 data-reveal>Stack</h3><ul class="chips" data-reveal>{tags}</ul>
<h3 data-reveal>Relevant to</h3><ul class="chips" data-reveal>{trk}</ul></div></div>
{('<div style="margin-top:clamp(48px,6vw,88px)" data-reveal><h2 class="sh w">The full comparison.</h2>' + mq_table() + '</div>') if en["n"] == "01" else ""}
<div class="pn" data-reveal>{pn}</div></div>"""
    return shell(f'{en["title"]} — {NAME}', en["metric"] + " — " + en["metric_note"], body, bodycls=' class="sub"')


HOW_STEPS = [   # (title, lines) for the example question "What did he do at EMMA AI?"
    ("Question", ["What did he do", "at EMMA AI?"]),
    ("Read it", ["tokens: emma, ai", "intent: describe", "typos fixed"]),
    ("Find section", ["match: EMMA", "metadata: project", "health \u00b7 AI \u00b7 2025"]),
    ("Rank lines", None),
    ("Quote", ["best line,", "numbers in bold,", "+ source line"]),
]


def how_svg(vertical=False):
    """Animated pipeline diagram (SMIL packet + CSS highlight loop). Static for prefers-reduced-motion."""
    bw, bh, gap = (300, 100, 28) if vertical else (142, 132, 16)
    n = len(HOW_STEPS)
    W, H = (330, 24 + n * (bh + gap) - gap + 24) if vertical else (24 + n * (bw + gap) - gap + 24, 190)
    out = []
    pos = []
    for i, (title, lines) in enumerate(HOW_STEPS):
        x, y = (15, 24 + i * (bh + gap)) if vertical else (24 + i * (bw + gap), 28)
        pos.append((x, y))
        g = [f'<g class="hs" opacity=".35"><animate attributeName="opacity" values=".35;1;1;.35;.35" keyTimes="0;0.04;0.14;0.19;1" dur="7.5s" begin="{1.5 * i - 0.3:.1f}s" repeatCount="indefinite"/>',
             f'<rect class="hb" x="{x}" y="{y}" width="{bw}" height="{bh}" />',
             f'<text class="ht" x="{x + 14}" y="{y + 24}">{i + 1}. {e(title)}</text>']
        if not lines:
            g.append(f'<text class="hl sm" x="{x + 14}" y="{y + bh - 10}">similarity</text>')
        if lines:
            for k, t in enumerate(lines):
                tl = f' textLength="{bw - 28}" lengthAdjust="spacingAndGlyphs"' if len(t) * 6.9 > bw - 28 else ""   # never wider than the box
                g.append(f'<text class="hl" x="{x + 14}" y="{y + 46 + k * 19}"{tl}>{e(t)}</text>')
        else:                                   # cosine bars: the winner is the accent colour
            for k, (sc, win) in enumerate(((0.57, True), (0.21, False), (0.11, False))):
                yy = y + 40 + k * 26
                g.append(f'<rect class="hbt" x="{x + 14}" y="{yy}" width="{bw - 28}" height="10"/>'
                         f'<rect class="hbar{" win" if win else ""}" x="{x + 14}" y="{yy}" width="{(bw - 28) * sc / 0.62:.1f}" height="10"/>'
                         )
        g.append("</g>")
        out.append("".join(g))
    arrows = []
    for i in range(n - 1):
        (x0, y0), (x1, y1) = pos[i], pos[i + 1]
        if vertical:
            arrows.append(f'<path class="ha" d="M{x0 + bw / 2} {y0 + bh + 4} L{x1 + bw / 2} {y1 - 6}" marker-end="url(#ah)"/>')
        else:
            arrows.append(f'<path class="ha" d="M{x0 + bw + 3} {y0 + bh / 2} L{x1 - 5} {y1 + bh / 2}" marker-end="url(#ah)"/>')
    if vertical:
        tx = 7
        path = f"M{tx} {pos[0][1] + bh / 2} L{tx} {pos[-1][1] + bh / 2}"
        track = f'<path class="ha" d="{path}"/>'
    else:
        ty = pos[0][1] + bh + 16
        path = f"M{pos[0][0] + bw / 2} {ty} L{pos[-1][0] + bw / 2} {ty}"
        track = f'<path class="ha" d="{path}"/>'
    packet = (f'<circle class="hp" r="6"><animateMotion dur="7.5s" repeatCount="indefinite" path="{path}" keyPoints="0;1;1" keyTimes="0;0.8;1" calcMode="linear"/></circle>')
    defs = '<defs><marker id="ah" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L8 4 L0 8 z" class="hah"/></marker></defs>'
    label = "How the Ask page works: question, read it, find the section, rank the lines, quote the best match"
    return f'<svg class="hws" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">{defs}{"".join(arrows)}{track}{"".join(out)}{packet}</svg>'


def page_ask():
    data = ask_data()
    n_sec = len(data["sections"]); n_lines = sum(len(s["chunks"]) for s in data["sections"])
    return f"""<div class="page"><div class="askn">
<h1 data-rise>Ask about my work.</h1>
<p class="intro s" data-rise style="--i:1">Ask about my projects, results, roles or papers, or which of my work fits a role.</p>
<div class="hwbar"><button class="hwb" id="hwb" type="button" aria-expanded="false" aria-controls="hwp">How it works <i aria-hidden="true">▾</i></button></div>
<div class="hwp" id="hwp" hidden><div class="hwd" aria-hidden="false"><div class="dw">{how_svg(False)}</div><div class="mw">{how_svg(True)}</div></div>
<ol>
<li><b>Chunk.</b> My record is cut into {words_of(n_sec)} sections, one per project, role or topic, split into {words_of(n_lines)} short lines. Each section carries metadata: project, organisation, year, domain, topics and tools.</li>
<li><b>Match.</b> No AI model runs here. Each question and each line becomes a TF-IDF vector; names such as EMMA or Tata pick the section, metadata filters pick projects by topic or role, and cosine similarity picks the best lines.</li>
<li><b>Quote.</b> A fixed template writes the reply around those lines. Same question, same answer, every time.</li></ol>
<p class="cap">It refuses anything outside my record, such as coding help or general questions. It was checked on fifty-six questions I wrote; every set was used to tune it, so treat that as a regression check, not a blind test. With this panel open, each answer also shows its similarity score and metadata tags. <a class="ln" href="how-it-works.gif" download>Download this diagram as a GIF</a>.</p></div>
<div class="askp" id="askp"><div class="thread" id="thread" aria-live="polite"></div>
<div class="starts" id="starts" aria-label="Suggested questions"></div>
<form id="askf" class="askf"><input id="askq" type="text" maxlength="300" autocomplete="off" placeholder="Ask about EMMA AI, Med-Qwen, Value Global, fintech work…" aria-label="Your question"><button type="submit">Ask</button></form></div>
</div></div>"""


FORM_ENDPOINT = "https://formsubmit.co/ajax/" + C.EMAIL      # FormSubmit: free, no account; first message needs a one-time confirmation


def page_contact():
    return f"""<div class="page">
<h1 data-rise>Let’s talk.</h1>
<p class="intro s" data-rise style="--i:1">Tell me who you are and what you have in mind: a role, a project, a question about my work. Your message goes straight to my inbox and I reply to the email you give.</p>
<div class="askw" style="margin-top:clamp(34px,5vw,64px)">
<div class="cfw"><form id="cf" action="{FORM_ENDPOINT}" method="post" novalidate>
<div class="fr"><label for="cn">Your name</label><input id="cn" name="name" type="text" autocomplete="name" maxlength="120" required></div>
<div class="fr"><label for="ce">Your email</label><input id="ce" name="email" type="email" autocomplete="email" maxlength="200" required></div>
<div class="fr"><label for="cs">Subject</label><input id="cs" name="subject" type="text" maxlength="160" placeholder="e.g. AI engineer role at your company" required></div>
<div class="fr"><label for="cm">Message</label><textarea id="cm" name="message" rows="7" maxlength="4000" required></textarea></div>
<input type="text" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;opacity:0;height:0;width:0">
<input type="hidden" name="_subject" value="Portfolio message"><input type="hidden" name="_template" value="table"><input type="hidden" name="_captcha" value="false">
<button class="btn p" type="submit">Send message</button>
<p id="cmsg" class="cmsg" role="status" aria-live="polite"></p></form>
<div id="cdone" class="cdone" tabindex="-1" hidden><h2>Message sent.</h2><p>Thank you. I will reply to the email you gave.</p>
<p style="margin-top:18px"><a class="btn" href="index.html">Back to the portfolio</a></p></div></div>
<aside class="how"><h3>Or reach me directly</h3>
<div class="direct"><a href="{MAIL}">{e(C.EMAIL)}</a><a href="{C.LINKEDIN}" rel="noopener">LinkedIn</a><a href="{C.GITHUB}" rel="noopener">GitHub</a></div>
<p class="cap">The form sends your message by email through FormSubmit. Nothing is stored on this site. Based in {e(C.LOCATION)}; {e(C.AVAILABILITY.lower())}.</p></aside></div></div>"""


def build():
    DIST.mkdir(exist_ok=True)
    (DIST / "styles.css").write_text((HERE / "src/styles.css").read_text())
    import shutil
    shutil.rmtree(DIST / "logos", ignore_errors=True)
    (DIST / "logos").mkdir(exist_ok=True)
    for f in (HERE / "src/assets/logos").iterdir():
        (DIST / "logos" / f.name).write_bytes(f.read_bytes())
    import json
    (DIST / "ask-data.json").write_text(json.dumps(ask_data(), ensure_ascii=False, separators=(",", ":")))
    (DIST / "engine.js").write_text((HERE / "src/engine.js").read_text())
    (DIST / "how-it-works.gif").write_bytes((HERE / "src/assets/how-it-works.gif").read_bytes()) if (HERE / "src/assets/how-it-works.gif").exists() else None
    (DIST / "icons.svg").write_text((HERE / "src/assets/icons.svg").read_text())
    (DIST / "me.webp").write_bytes((HERE / "src/assets/me.webp").read_bytes())
    for sub in ("fonts", "places"):
        shutil.rmtree(DIST / sub, ignore_errors=True)
        (DIST / sub).mkdir(exist_ok=True)
        for f in (HERE / "src/assets" / sub).iterdir():
            if f.suffix in (".woff2", ".woff", ".webp"):
                (DIST / sub / f.name).write_bytes(f.read_bytes())
    (DIST / "app.js").write_text((HERE / "src/app.js").read_text())
    (DIST / "ask.js").write_text((HERE / "src/ask.js").read_text())
    (DIST / "contact.js").write_text((HERE / "src/contact.js").read_text())
    (DIST / "contact.html").write_text(shell(f"Book a chat \u2014 {NAME}", "Send Aditya a message: name, email, subject and message.", page_contact(), page="contact.html", bodycls=' class="sub"', extra_js=f'<script src="contact.js?v={VER}" defer></script>'))
    (DIST / "ask.html").write_text(shell(f"Ask my record \u2014 {NAME}", "Ask about Aditya\u2019s projects, results and experience. Answers are quoted from his record by cosine similarity, with no AI model.", page_ask(), page="ask.html", fab=False, bodycls=' class="sub"', extra_js=f'<script src="engine.js?v={VER}" defer></script><script src="ask.js?v={VER}" defer></script>'))
    (DIST / "index.html").write_text(shell(
        f"{NAME} — {ROLE}",
        "AI engineer focused on agents, retrieval and healthcare: production agents, search, "
        "evaluation and post-training, each with the number it produced.", home(), credits=False, bodycls=' class="home"'))
    for i, en in enumerate(ENTRIES):
        (DIST / en["slug"]).write_text(case(i))


def audit():
    blob = gt.blob(gt.load()).replace(",", "")
    bad_r, bad_n = set(), set()
    for p in sorted(DIST.glob("*.html")):
        h = p.read_text()
        h = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", h, flags=re.S)
        h = re.sub(r'<p class="cr"[^>]*>.*?</p>', " ", h, flags=re.S)       # third-party photo credits
        text = re.sub(r"<[^>]+>", " ", h)
        for t in C.RETIRED:
            if t in text:
                bad_r.add((p.name, t))
        for num in re.findall(r"\b\d[\d,]*(?:\.\d+)?", text):
            k = num.replace(",", "")
            if re.match(r"^0?\d$", k):      # ordinals and one-digit counts
                continue
            if not re.search(r"(?<!\d)" + re.escape(k) + r"(?!\d)", blob):
                bad_n.add((p.name, num))
    return bad_r, bad_n


if __name__ == "__main__":
    build()
    r, n = audit()
    sz = {p.name: p.stat().st_size for p in DIST.iterdir()}
    print(f"built {len(sz)} files; index {sz['index.html']:,} B, css {sz['styles.css']:,} B, js {sz['app.js']:,} B")
    print("retired metrics:", sorted(r) or "none")
    print("numerals not in GT3:", sorted(n) or "none")
    sys.exit(1 if (r or n) else 0)
