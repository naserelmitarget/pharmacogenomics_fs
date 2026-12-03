#!/usr/bin/env python3
"""
Build the presentation: five questions, answered.

Structure follows the questions, one answer per slide, with the numbers on the
slide and the source underneath. Re-runnable from the data tables.
"""
import os
import sys

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = os.environ.get("PGX_ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[2])
ASSETS = f"{ROOT}/presentation/assets"
OUT = f"{ROOT}/presentation/PGx_Oman_Feasibility.pptx"

ACCENT = RGBColor(0xB8, 0x45, 0x2F)
DARK = RGBColor(0x2F, 0x33, 0x37)
MUTED = RGBColor(0x7A, 0x7A, 0x7A)
LIGHT = RGBColor(0xF2, 0xF0, 0xED)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GOOD = RGBColor(0x4A, 0x7C, 0x59)

W, H = Inches(13.333), Inches(7.5)
M = Inches(0.62)


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def textbox(slide, x, y, w, h, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return tf


def para(tf, text, size=16, bold=False, color=DARK, space_after=8,
         first=False, align=None, italic=False):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.text = text
    p.space_after = Pt(space_after)
    if align is not None:
        p.alignment = align
    for r in p.runs:
        r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
        r.font.color.rgb = color; r.font.name = "Calibri"
    return p


def bullets(tf, items, size=15.5, space_after=10):
    first = True
    for it in items:
        lead, rest = (it if isinstance(it, tuple) else (None, it))
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(space_after)
        if lead:
            r1 = p.add_run(); r1.text = lead + "  "
            r1.font.bold = True; r1.font.size = Pt(size)
            r1.font.color.rgb = ACCENT; r1.font.name = "Calibri"
        r2 = p.add_run(); r2.text = rest
        r2.font.size = Pt(size); r2.font.color.rgb = DARK; r2.font.name = "Calibri"


def header(slide, title, kicker=None):
    y = M
    if kicker:
        tf = textbox(slide, M, y, W - 2 * M, Inches(0.3))
        para(tf, kicker.upper(), size=11, bold=True, color=ACCENT, first=True, space_after=0)
        y += Inches(0.36)
    avail_in = (W - 2 * M) / 914400.0
    size = 28 if len(title) <= 66 else (25 if len(title) <= 84 else 22)
    cpl = max(20, int(avail_in * 96 / (size * 0.50)))
    n_lines = max(1, -(-len(title) // cpl))
    title_h = Inches(0.02) + Pt(size * 1.25 * n_lines)
    tf = textbox(slide, M, y, W - 2 * M, title_h)
    para(tf, title, size=size, bold=True, color=DARK, first=True, space_after=0)
    rule_y = y + title_h + Inches(0.06)
    ln = slide.shapes.add_shape(1, M, rule_y, Inches(1.15), Pt(3.5))
    ln.fill.solid(); ln.fill.fore_color.rgb = ACCENT
    ln.line.fill.background(); ln.shadow.inherit = False
    return rule_y + Inches(0.30)


def source(slide, text):
    tf = textbox(slide, M, H - Inches(0.62), W - 2 * M, Inches(0.38))
    para(tf, text, size=9.5, color=MUTED, first=True, space_after=0)


def picture(slide, name, x, y, w):
    p = os.path.join(ASSETS, name)
    if os.path.exists(p):
        slide.shapes.add_picture(p, x, y, width=w)
        return True
    return False


def statbar(slide, y, stats, width=None, color=ACCENT):
    width = width or (W - 2 * M)
    n = len(stats); cw = int(width / n)
    for i, (big, cap) in enumerate(stats):
        x = M + i * cw
        box = slide.shapes.add_shape(1, x, y, Emu(cw - Inches(0.16)), Inches(1.28))
        box.fill.solid(); box.fill.fore_color.rgb = LIGHT
        box.line.fill.background(); box.shadow.inherit = False
        tf = box.text_frame; tf.word_wrap = True
        tf.margin_top = Inches(0.1); tf.margin_bottom = Inches(0.06)
        para(tf, big, size=25, bold=True, color=color, first=True,
             align=PP_ALIGN.CENTER, space_after=2)
        para(tf, cap, size=11, color=DARK, align=PP_ALIGN.CENTER, space_after=0)


def table(slide, x, y, w, rows, col_w, header_row=True, size=12.5, rh=Inches(0.42)):
    """Simple banded table built from shapes: predictable, no PowerPoint styling."""
    yy = y
    for i, row in enumerate(rows):
        bg = slide.shapes.add_shape(1, x, yy, w, rh)
        bg.fill.solid()
        bg.fill.fore_color.rgb = (DARK if (header_row and i == 0)
                                  else (LIGHT if i % 2 else WHITE))
        bg.line.fill.background(); bg.shadow.inherit = False
        cx = x + Inches(0.14)
        for j, cell in enumerate(row):
            tf = textbox(slide, cx, yy + Inches(0.04), col_w[j], rh - Inches(0.06))
            para(tf, str(cell), size=size,
                 bold=(header_row and i == 0),
                 color=(WHITE if (header_row and i == 0) else DARK),
                 first=True, space_after=0)
            cx += col_w[j]
        yy += rh
    return yy


# ------------------------------------------------------------------ slides --
def s_title(prs):
    s = blank(prs)
    bg = s.shapes.add_shape(1, 0, 0, W, H)
    bg.fill.solid(); bg.fill.fore_color.rgb = DARK
    bg.line.fill.background(); bg.shadow.inherit = False
    bar = s.shapes.add_shape(1, 0, 0, Inches(0.22), H)
    bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background(); bar.shadow.inherit = False
    tf = textbox(s, Inches(1.1), Inches(2.2), Inches(10.8), Inches(2.6))
    para(tf, "PHARMACOGENOMICS FROM EXISTING SEQUENCING DATA", size=13,
         bold=True, color=ACCENT, first=True, space_after=16)
    para(tf, "Five questions, answered", size=42, bold=True, color=WHITE, space_after=14)
    para(tf, "Which variants are actionable, how they sort by disease, what the drugs cost, "
             "what each sequencing type delivers, and what it would mean for Oman",
         size=17, color=RGBColor(0xC9, 0xC9, 0xC9), space_after=0)
    tf2 = textbox(s, Inches(1.1), H - Inches(1.15), Inches(10.8), Inches(0.6))
    para(tf2, "2 December 2026   ·   every number traceable to a file in report/",
         size=11, color=RGBColor(0x8A, 0x8A, 0x8A), first=True, space_after=0)


def s_contents(prs):
    s = blank(prs)
    y = header(s, "The five questions", kicker="Contents")
    qs = [
        ("1", "Which genes and variants have an actionable, dosable drug target?",
         "135 gene-drug pairs, 31 genes, 103 drugs"),
        ("2", "How do they classify into disease categories?",
         "17 areas. Psychiatry and neurology dominate, not oncology"),
        ("3", "What are the target drugs and what do they cost?",
         "Cheap generics. The cost is in the harm, not the drug"),
        ("4", "How many are detectable by exome, genome and long-read genome?",
         "Exome loses a quarter outright; long read mostly relabels"),
        ("5", "What would it mean for the healthcare system in Oman?",
         "Three of the four top genes have no regional data at all"),
    ]
    yy = y + Inches(0.1)
    for num, q, a in qs:
        c = s.shapes.add_shape(9, M, yy, Inches(0.52), Inches(0.52))
        c.fill.solid(); c.fill.fore_color.rgb = ACCENT
        c.line.fill.background(); c.shadow.inherit = False
        para(c.text_frame, num, size=16, bold=True, color=WHITE, first=True,
             align=PP_ALIGN.CENTER, space_after=0)
        tf = textbox(s, M + Inches(0.74), yy - Inches(0.02), Inches(11.6), Inches(0.82))
        para(tf, q, size=16.5, bold=True, color=DARK, first=True, space_after=2)
        para(tf, a, size=13.5, color=ACCENT, space_after=0)
        yy += Inches(0.95)
    source(s, "Full answers in report/ANSWERS.md. Review of the 33 papers in report/review/. "
              "How to run it in report/technical/RUNBOOK.md.")


def s_q1(prs):
    s = blank(prs)
    y = header(s, "135 prescribing decisions, across 31 genes and 103 drugs",
               kicker="Question 1  ·  What is actionable")
    statbar(s, y, [("135", "gene-drug pairs with a\npublished recommendation"),
                   ("96", "at the highest\nevidence tier"),
                   ("95", "where the action is a dose\nchange or avoidance"),
                   ("289", "alleles with reduced or\nabsent function")])
    picture(s, "q1_funnel.png", M, y + Inches(1.52), Inches(7.3))
    tf = textbox(s, Inches(8.2), y + Inches(1.6), Inches(4.5), Inches(3.2))
    bullets(tf, [
        ("The filter is strict on purpose.", "A pair counts only if a guideline body reviewed "
         "the evidence and published a prescribing recommendation."),
        ("Not 7,000.", "That figure counts any variant associated with any drug in any study, "
         "mostly single candidate-gene reports."),
    ], size=14, space_after=11)
    source(s, "CPIC level A, A/B or B pairs, from the local database. "
              "Built by pgx/analysis/build_actionable_table.py.")


def s_q1b(prs):
    s = blank(prs)
    y = header(s, "The 31 genes are not one kind of thing",
               kicker="Question 1  ·  What is actionable")
    rows = [["Gene class", "n", "Genes"],
            ["Mendelian disease gene", "10", "ABL2, ASL, ASS1, CPS1, GBA, HPRT1, NAGS, OTC, POLG, SCN1A"],
            ["ADME gene, straightforward", "8", "ABCG2, CACNA1S, CYP2C9, CYP4F2, G6PD, NUDT15, RYR1, SLCO1B1"],
            ["ADME gene, fragile on exome", "6", "CFTR, CYP2C19, CYP3A5, DPYD, UGT1A1, VKORC1"],
            ["Needs a dedicated caller", "4", "CYP2D6, HLA-A, HLA-B, MT-RNR1"],
            ["ADME gene, phase-sensitive", "3", "CYP2B6, NAT2, TPMT"]]
    end = table(s, M, y, W - 2 * M, rows,
                [Inches(3.3), Inches(0.7), Inches(8.0)], size=12.5)
    tf = textbox(s, M, end + Inches(0.28), W - 2 * M, Inches(1.6))
    bullets(tf, [
        ("Only some of these yield a metaboliser phenotype.", "The ten Mendelian genes are mostly "
         "urea-cycle and mitochondrial disorders where valproate is hazardous. They are easy to "
         "sequence; the hard part is deciding whether a variant is pathogenic, which is a "
         "different problem from calling a star allele."),
        ("So the genuine pharmacogene core is 21 genes:", "seventeen metabolising and drug-response "
         "genes, plus the four that need a dedicated caller."),
    ], size=14.5, space_after=11)
    source(s, "report/actionable/gene_modality_table.csv")


def s_q2(prs):
    s = blank(prs)
    y = header(s, "Psychiatry and neurology dominate, not oncology",
               kicker="Question 2  ·  Disease categories")
    picture(s, "q2_disease.png", M, y - Inches(0.05), Inches(8.0))
    tf = textbox(s, Inches(8.8), y + Inches(0.1), Inches(3.9), Inches(4.2))
    bullets(tf, [
        ("46 of 135 pairs", "are nervous-system drugs, because CYP2D6 and CYP2C19 between them "
         "metabolise most antidepressants and many antipsychotics."),
        ("That is the largest opportunity by prescribing volume,", "and the one most often "
         "overlooked in favour of oncology."),
        ("Some rows are a reaction, not an indication.", "Allopurinol is a gout drug whose "
         "pharmacogenomic issue is a severe skin reaction. Those rows are labelled."),
    ], size=13.5, space_after=11)
    source(s, "report/actionable/actionable_by_disease.csv. Celecoxib and ibuprofen were moved out "
              "of oncology and cardiology: their ATC codes reflect niche licensed indications, "
              "not the use the recommendation concerns.")


def s_q3(prs):
    s = blank(prs)
    y = header(s, "The drugs are cheap. The harm is not",
               kicker="Question 3  ·  Drugs and cost")
    statbar(s, y, [("$813", "8-cycle capecitabine\ncourse, Omani price"),
                   ("$28,303", "one severe toxicity\nadmission"),
                   ("$318", "a year of clopidogrel,\nOmani retail"),
                   ("$185", "one Omani\nhospital bed-day")])
    tf = textbox(s, M, y + Inches(1.58), Inches(7.3), Inches(3.1))
    bullets(tf, [
        ("Testing cannot pay for itself out of the drug budget.", "Most drugs with "
         "pharmacogenomic guidance are generics costing cents a tablet. It pays out of avoided "
         "harm, or it does not pay at all."),
        ("One averted toxicity pays for about 35 courses", "of the drug it protects, even at the "
         "worst Omani price."),
        ("The evidence is prospective, not modelled.", "Genotype-guided dosing cut severe toxicity "
         "from 73% to 28% and drug-induced death from 10% to zero."),
    ], size=14.5, space_after=12)
    box = s.shapes.add_shape(1, Inches(8.0), y + Inches(1.58), Inches(4.7), Inches(2.9))
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT
    box.line.fill.background(); box.shadow.inherit = False
    bt = box.text_frame; bt.word_wrap = True
    bt.margin_left = bt.margin_right = Inches(0.28); bt.margin_top = Inches(0.24)
    para(bt, "Three cautions on these prices", size=12, bold=True, color=ACCENT,
         first=True, space_after=10)
    para(bt, "They are retail ceilings. Oman buys by tender and does not publish what it pays.",
         size=13.5, space_after=8)
    para(bt, "Five drugs have no Omani price at all, including fluorouracil, irinotecan and "
             "rasburicase. A retail list excludes hospital-only drugs.", size=13.5, space_after=8)
    para(bt, "The highest-harm drugs are exactly the ones not priced publicly.",
         size=13.5, bold=True, space_after=0)
    source(s, "41 Omani prices from the Ministry of Health registered products list, 28 October "
              "2026. Toxicity reduction PMID 26573078; admission cost PMID 35473510. "
              "report/cost/.")


def s_q4(prs):
    s = blank(prs)
    y = header(s, "Exome loses a quarter outright. Long read mostly relabels",
               kicker="Question 4  ·  Detectability")
    picture(s, "q4_modality.png", M, y, Inches(11.0))
    tf = textbox(s, M, y + Inches(3.35), W - 2 * M, Inches(1.5))
    bullets(tf, [
        ("The real cliff is exome to genome.", "An exome cannot call 35 of the 135 decisions at "
         "all. A short-read genome can attempt every one."),
        ("Long read changes the label more than the answer.", "Measured phenotype concordance "
         "between short and long reads is above 99%, even where diplotype agreement falls to 64%. "
         "Only 36 pairs, in four genes, genuinely change."),
    ], size=14.5, space_after=11)
    source(s, "Benchmarks: Samarasinghe 2026 (PMID 41311006, n=259), John 2026 (PMID 42572153, "
              "n=1,828), Barthelemy 2023 (PMID 38138882). Grades in "
              "report/technical/longread_gene_table.csv.")


def s_q4c(prs):
    s = blank(prs)
    y = header(s, "Is long-read worth it for pharmacogenomics alone?",
               kicker="Question 4  ·  Detectability")
    statbar(s, y, [("4", "genes where long read\nchanges the answer"),
                   ("36 of 135", "pairs affected"),
                   ("99%+", "phenotype concordance,\nshort vs long"),
                   ("0", "top-priority genes\nthat move")])
    tf = textbox(s, M, y + Inches(1.58), Inches(7.2), Inches(3.0))
    bullets(tf, [
        ("On this evidence, no.", "The gain is concentrated in CYP2D6, both HLA loci and the "
         "UGT1A1 repeat. Everywhere else a short-read genome reaches the same prescribing "
         "decision by a less precise route."),
        ("It becomes worth it", "when the same data serves other purposes, or when CYP2D6 and "
         "HLA are central to the intended use."),
        ("No top-priority gene moves.", "DPYD, G6PD and MT-RNR1 stay partial. DPYD is a distance "
         "problem, its variants tens to hundreds of kilobases apart, beyond any read. G6PD is "
         "limited by X-linked mosaicism, which no sequencing fixes."),
    ], size=14.5, space_after=12)
    box = s.shapes.add_shape(1, Inches(7.9), y + Inches(1.58), Inches(4.8), Inches(2.9))
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT
    box.line.fill.background(); box.shadow.inherit = False
    bt = box.text_frame; bt.word_wrap = True
    bt.margin_left = bt.margin_right = Inches(0.28); bt.margin_top = Inches(0.24)
    para(bt, "Two practical constraints", size=12, bold=True, color=ACCENT,
         first=True, space_after=10)
    para(bt, "Aldy's licence forbids diagnostic use and third-party data processing. That rules "
             "it out for a service regardless of anything technical.", size=14, space_after=9)
    para(bt, "pb-StarPhase 2.3.0 ships for x86 only. Support for this server's architecture was "
             "last seen in version 1.4.2.", size=14, space_after=0)
    source(s, "report/technical/LONGREAD.md, which carries the per-gene benchmarks and the "
              "tool licences.")


def s_q4b(prs):
    s = blank(prs)
    y = header(s, "What exome data loses, and why one case is dangerous",
               kicker="Question 4  ·  Detectability")
    rows = [["Gene", "What is lost", "Consequence"],
            ["VKORC1", "its only position, 1.6 kb upstream", "gene uncallable; warfarin loses its main genetic input"],
            ["CYP3A5", "the *3 non-expresser, intronic", "gene uncallable, and the failure is silent"],
            ["IFNL3", "rs12979860, 3.1 kb upstream", "gene uncallable"],
            ["CYP2C19", "*17, 781 bp upstream", "ultrarapid metabolisers missed"],
            ["UGT1A1", "*80 upstream; *28 is a repeat", "lost; the repeat is unreliable on short reads"],
            ["DPYD", "HapB3, 5.9 kb intronic", "falls back to a proxy variant with a warning"]]
    end = table(s, M, y, W - 2 * M, rows,
                [Inches(1.5), Inches(4.3), Inches(6.2)], size=12.5)
    box = s.shapes.add_shape(1, M, end + Inches(0.3), W - 2 * M, Inches(1.5))
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT
    box.line.fill.background(); box.shadow.inherit = False
    bt = box.text_frame; bt.word_wrap = True
    bt.margin_left = bt.margin_right = Inches(0.3); bt.margin_top = Inches(0.22)
    para(bt, "Why CYP3A5 is the one to worry about", size=12, bold=True,
         color=ACCENT, first=True, space_after=9)
    para(bt, "For this gene the reference sequence is the working allele, and the common variant "
             "is the one that switches the enzyme off. So a position that was never sequenced, "
             "if treated as reference, reports the minority phenotype as if it were established. "
             "The report looks normal and is wrong, which is worse than a missing result.",
         size=14, space_after=0)
    source(s, "Position classification against canonical transcripts. "
              "deliverables/2026-12-01-pgx-service-feasibility/04-technical/.")


def s_q5a(prs):
    s = blank(prs)
    y = header(s, "Three of the four top genes have no regional data at all",
               kicker="Question 5  ·  Oman")
    picture(s, "q5_datagap.png", M, y - Inches(0.05), Inches(7.2))
    tf = textbox(s, Inches(8.0), y, Inches(4.7), Inches(2.4))
    para(tf, "No Middle Eastern frequency exists for:", size=14.5, bold=True,
         first=True, space_after=9)
    bullets(tf, [
        ("DPYD", "fluoropyrimidine toxicity. Can be fatal."),
        ("G6PD", "acute haemolysis, and locally common."),
        ("NUDT15", "thiopurine myelosuppression."),
    ], size=14, space_after=8)
    box = s.shapes.add_shape(1, Inches(8.0), y + Inches(2.5), Inches(4.7), Inches(1.95))
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT
    box.line.fill.background(); box.shadow.inherit = False
    bt = box.text_frame; bt.word_wrap = True
    bt.margin_left = bt.margin_right = Inches(0.26); bt.margin_top = Inches(0.2)
    para(bt, "Borrowing is not just imprecise. It is wrong in both directions",
         size=11.5, bold=True, color=ACCENT, first=True, space_after=8)
    para(bt, "One DPYD variant is 53 times commoner in Middle Eastern samples than European, "
             "another a twentieth as common. A European-optimised panel would over-test one and "
             "miss the other entirely.", size=13, space_after=8)
    para(bt, "And the nearest proxies disagree with each other by two to four fold. A review of "
             "33 population studies found no Omani study at all: six Omanis inside one UAE pilot.",
         size=13, bold=True, space_after=0)
    source(s, "CPIC population_frequency_view and gnomAD v4. Median subjects behind an estimate: "
              "368,783 European against 4,876 Near Eastern.")


def s_q5b(prs):
    s = blank(prs)
    y = header(s, "Two features make Oman different, not just under-studied",
               kicker="Question 5  ·  Oman")
    tf = textbox(s, M, y, Inches(6.4), Inches(4.2))
    para(tf, "Consanguinity", size=16, bold=True, color=ACCENT, first=True, space_after=8)
    bullets(tf, [
        ("52% of marriages are consanguineous,", "39% between first cousins, with no appreciable "
         "change over four decades."),
        ("It barely affects common pharmacogenes,", "but multiplies rare-allele homozygotes two to "
         "five fold, and the rare-allele genes are exactly DPYD, TPMT and NUDT15."),
        ("So every standard prediction is a floor,", "and the understatement is largest where the "
         "harm is worst."),
    ], size=14, space_after=10)
    tf2 = textbox(s, Inches(7.1), y, Inches(5.6), Inches(4.2))
    para(tf2, "G6PD deficiency", size=16, bold=True, color=ACCENT, first=True, space_after=8)
    bullets(tf2, [
        ("27% of Omani men and 11% of women", "are deficient, and 89% carry the severe "
         "Mediterranean variant rather than the milder African one."),
        ("The local harm is already visible.", "In an Omani series, 71% of kernicterus cases were "
         "G6PD deficient."),
        ("But genotype must not clear a patient.", "G6PD is X-linked, so a carrier woman is a "
         "mosaic whose genotype does not predict her enzyme activity. The genotype should trigger "
         "the enzyme assay."),
    ], size=14, space_after=10)
    source(s, "Consanguinity PMID 22317781 and 10834296. G6PD prevalence PMID 15332742; variant "
              "spectrum PMID 38225994; kernicterus PMID 12729287. report/oman/.")


def s_q5c(prs):
    s = blank(prs)
    y = header(s, "The sequencing is already being paid for", kicker="Question 5  ·  Oman")
    statbar(s, y, [("20,000", "genomes, national\nprogramme phase 1"),
                   ("100,000", "target by 2040"),
                   ("0.03%", "precision on a rare allele\nat that scale"),
                   ("~0", "extra sequencing\ncost")])
    tf = textbox(s, M, y + Inches(1.58), Inches(7.2), Inches(3.0))
    bullets(tf, [
        ("Every one of those genomes already contains the answer.", "The pharmacogenomic "
         "positions are in the data whether or not anyone reads them."),
        ("At that scale the gaps close.", "An allele present in one person per thousand can be "
         "measured to within 0.03%, which settles every frequency question in this deck."),
        ("It needs an agreement, not a grant.", "The marginal cost is analyst time on data being "
         "generated anyway."),
    ], size=14.5, space_after=12)
    box = s.shapes.add_shape(1, Inches(7.9), y + Inches(1.58), Inches(4.8), Inches(2.9))
    box.fill.solid(); box.fill.fore_color.rgb = DARK
    box.line.fill.background(); box.shadow.inherit = False
    bt = box.text_frame; bt.word_wrap = True
    bt.margin_left = bt.margin_right = Inches(0.3); bt.margin_top = Inches(0.26)
    para(bt, "The asymmetry", size=12, bold=True, color=ACCENT, first=True, space_after=11)
    para(bt, "Sequencing a national cohort costs millions. Reading the pharmacogenomic positions "
             "in genomes already sequenced costs analyst time.", size=15, color=WHITE, space_after=10)
    para(bt, "Build it in now, or reanalyse the same genomes later at far greater cost.",
         size=15, bold=True, color=WHITE, space_after=0)
    source(s, "National Centre for Genome and Human Data, foundation stone laid October 2026. "
              "Whether pharmacogenomics is in its current scope is not verified.")


def s_evidence(prs):
    s = blank(prs)
    y = header(s, "The evidence is strong in specific places, weaker as a general claim",
               kicker="What the outcome studies show")
    tf = textbox(s, M, y, Inches(7.2), Inches(3.9))
    para(tf, "The largest outcome study, 486,956 people with linked records",
         size=15, bold=True, color=ACCENT, first=True, space_after=10)
    bullets(tf, [
        ("Clopidogrel.", "Carriers had more cardiovascular events, odds ratio 1.53. But 85.9% of "
         "them tolerated the drug without an event, and cardiovascular death did not differ."),
        ("Azathioprine.", "Severe events in 21.4% of poor metabolisers against 16.9% of normal "
         "ones, a gap under five points. TPMT showed no effect at all in this cohort."),
        ("Statins.", "Risk roughly doubled in the flagged groups, but over 98% of \"high risk\" "
         "individuals had no adverse event."),
    ], size=14, space_after=11)
    box = s.shapes.add_shape(1, Inches(7.9), y, Inches(4.8), Inches(3.9))
    box.fill.solid(); box.fill.fore_color.rgb = LIGHT
    box.line.fill.background(); box.shadow.inherit = False
    bt = box.text_frame; bt.word_wrap = True
    bt.margin_left = bt.margin_right = Inches(0.28); bt.margin_top = Inches(0.24)
    para(bt, "Where the evidence IS strong", size=12, bold=True, color=ACCENT,
         first=True, space_after=10)
    para(bt, "Fluoropyrimidines and DPYD. The evidence is prospective and the effect is large: "
             "genotype-guided dosing cut severe toxicity from 73% to 28% and drug-induced death "
             "from 10% to zero.", size=14, space_after=10)
    para(bt, "A separate genome-programme analysis found carriers on capecitabine had far more "
             "neutropenia and renal failure, with no such association before treatment began.",
         size=14, space_after=10)
    para(bt, "Lead with the genes where the harm is severe and the evidence is prospective. "
             "Do not sell population-wide screening on a modest absolute risk reduction.",
         size=14, bold=True, space_after=0)
    source(s, "Taiwan cohort and the 100,000 Genomes analysis, both in the 33-paper corpus. "
              "Detail and citations in report/review/REVIEW.md section 4.")


def s_limits(prs):
    s = blank(prs)
    y = header(s, "What this does not establish", kicker="Honest limits")
    tf = textbox(s, M, y, W - 2 * M, Inches(4.3))
    bullets(tf, [
        ("No Omani frequency data at all.", "A review of 33 population studies found Oman "
         "represented by six participants inside one UAE pilot. The nearest Gulf datasets "
         "disagree with each other by two to four fold."),
        ("No Gulf cost per adverse-event admission exists,", "for any of the nine events costed. "
         "The same severe skin reaction costs $1,004 in Gabon and $102,243 in the United States, "
         "so Western figures transfer badly."),
        ("No Oman-specific treatment utilisation rate exists,", "so every patient count applies an "
         "international benchmark to Omani incidence and is a ceiling, not an actual."),
        ("Four genes cannot yet be reported at all,", "including both HLA loci, until dedicated "
         "callers are installed and locally validated."),
        ("No local validation has been run.", "There are no per-gene call rates on Omani data, and "
         "accuracy must be reported stratified by ancestry rather than pooled."),
    ], size=15, space_after=13)
    source(s, "Each limit is recorded against the file that would close it. See README.md.")


def s_next(prs):
    s = blank(prs)
    y = header(s, "What to do next", kicker="Recommendation")
    tf = textbox(s, M, y, Inches(7.3), Inches(4.2))
    bullets(tf, [
        ("1. Agree access to the national genome programme.", "The highest-return action "
         "available, and the only one that closes the frequency gaps."),
        ("2. Install the three missing callers.", "CYP2D6, then HLA, then MT-RNR1, each with a "
         "local concordance study before anything is reported."),
        ("3. Validate on reference materials.", "Per-gene call rates on your own data, reported "
         "stratified by ancestry."),
        ("4. Pick one clinical entry point.", "Screening before fluoropyrimidine chemotherapy: "
         "highest harm, clearest guideline, a defined patient list, and no test currently "
         "standing in the way."),
        ("5. Then build the clinical tier.", "Accreditation sits on top of this pipeline. It is "
         "not a different pipeline."),
    ], size=15, space_after=13)
    box = s.shapes.add_shape(1, Inches(8.2), y, Inches(4.5), Inches(3.4))
    box.fill.solid(); box.fill.fore_color.rgb = DARK
    box.line.fill.background(); box.shadow.inherit = False
    bt = box.text_frame; bt.word_wrap = True
    bt.margin_left = bt.margin_right = Inches(0.3); bt.margin_top = Inches(0.28)
    para(bt, "The strategic point", size=12, bold=True, color=ACCENT, first=True, space_after=12)
    para(bt, "The software is free and the compute is cheap. What no vendor can supply is "
             "population data for Oman.", size=15.5, color=WHITE, space_after=12)
    para(bt, "That is both the reason this is needed and the thing worth owning.",
         size=15.5, bold=True, color=WHITE, space_after=0)
    source(s, "Pipeline in pgx/, answers in report/ANSWERS.md, how to run it in "
              "report/technical/RUNBOOK.md.")


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    for fn in (s_title, s_contents, s_q1, s_q1b, s_q2, s_q3, s_q4, s_q4b, s_q4c,
               s_q5a, s_q5b, s_q5c, s_evidence, s_limits, s_next):
        try:
            fn(prs)
        except Exception as e:
            print(f"  ! {fn.__name__}: {e}", file=sys.stderr)
    prs.save(OUT)
    print(f"wrote {OUT} ({len(prs.slides)} slides, {os.path.getsize(OUT)/1e6:.2f} MB)",
          file=sys.stderr)


if __name__ == "__main__":
    main()
