---
name: improve-layout
description: Place figures and tables in a LaTeX manuscript so that floats sit at page tops, are spread evenly over the pages, and stay close to their first citation, without text-only pages next to pages crowded with floats and blank space. Use after the text and the figures are final or after an edit that shifts pages, before a PDF is sent to co-authors, reviewers or a journal. Not for drawing figures (use nature-figure).
---

# Figure and table layout

LaTeX calls figures and tables "floats", because it moves them away from the place where they stand in the source.

The default placement of LaTeX often leaves some pages with text only, and the next page with two or three floats and blank
space. This skill measures the layout and moves the float blocks in the source until the pages are balanced.

## Rules

1. **Page top.** Every figure and table goes to the top of a page (`t`). Avoid `h`, `b`, `p` and `H`: they put floats between
   paragraphs or on pages without text.
2. **Spread.** Aim at one float per page. Two floats share a page only if at least about 14 lines of text remain below them.
3. **No float-only page** in the main text while a neighbouring page has text only.
4. **Near the citation.** A float appears on the page of its first citation or on the next one, at most two pages later and not
   on an earlier page. If a float has to come earlier, cite it earlier where the text allows it.
5. **Order.** Figures and tables keep their numbers: each type appears in the order of first citation.
6. **Move, do not squeeze.** Change the place of the float block in the source. Do not use negative `\vspace`, smaller type or
   `\clearpage` to repair a page, and do not change margins or the class file.
7. **Tables use the text width.** Give long text columns enough width and set them ragged right, so that narrow justified columns do
   not open gaps between words.
8. **Last step.** Every text edit shifts the pages. Run the audit again after the last edit.
9. **Limits.** The publisher sets the pages again after acceptance. The layout serves the submitted and shared PDF, so do not
   change scientific content for it.
10. **Body or appendix.** A table or figure that a result, a comparison or a conclusion depends on belongs in the body, complete. The
    appendix holds only what a reader needs to repeat the work, such as settings and seeds. If the body needs only a few values of an
    appendix table, add them to a body table or to the text.
11. **Keep appendix floats in the appendix.** Put the appendix after the acknowledgement and before the references, place its tables below
    the text that cites them (`!h`, the one exception to rule 1), close it with `\FloatBarrier` (package `placeins`), and number them A.1, A.2.

## Workflow

The tools need `pymupdf` and `pdflatex` and live in `scripts/`. Run them from the repository root.

1. Compile the manuscript fully, including the bibliography, and audit it:

   ```bash
   python paper/Skills/improve-layout/scripts/check_layout.py paper/main.pdf
   ```

   One line per page: lines of body text, floats, floats that are not at the page top, and blank height at the page end.

2. If the audit shows a problem, search new positions. Copy the auxiliary files of the full compilation first, because every trial is
   a single LaTeX pass:

   ```bash
   mkdir -p <work_dir> && cp paper/main.aux paper/main.bbl <work_dir>/
   python paper/Skills/improve-layout/scripts/improve_layout.py paper/main.tex <work_dir> <work_dir>/new.tex --seconds 60
   ```

   The search never writes to `main.tex`. It changes only the order of the float blocks and their placement option, and stops if any
   other line differs. The best position is kept in `<work_dir>/best.json`, and a second call continues from there. The tool is a
   local search: when it stops at a poor layout, edit `best.json` and start again.

3. Compare `new.tex` with `main.tex`, copy it over, compile fully and run the audit again.
4. **Look at every page** as an image. The audit does not see gaps inside a page, a heading at the page end, or a poor table.
5. Record the audit before and after in a new `figure_qa_<date>_<nn>/` run record, and name every compromise that remains.

## Source conventions of the search tool

- Each float stands between blank lines, outside lists and paragraphs, in a `figure` or `table` environment. Starred versions work.
- The caption label is printed as `Figure N`, `Fig. N` or `Table N`.
- The search covers the text from the first `\section` to the bibliography. Floats of an appendix stay in the appendix and keep their placement.
