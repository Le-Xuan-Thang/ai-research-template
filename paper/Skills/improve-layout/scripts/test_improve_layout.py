import unittest

import check_layout
import improve_layout as fs

TEX = r"""\documentclass{article}
\begin{document}
\section{One}
First paragraph cites Fig.~\ref{a}.

\begin{figure}[htbp]
\caption{A}\label{a}

\end{figure}
Second paragraph.

\begin{table}[pos=htbp]
\caption{B}
\end{table}

Third paragraph.

\appendix
\section{Extra}

\begin{table}[!h]
\caption{C}
\end{table}

\bibliography{references}
\end{document}
"""


def page(number, lines, floats=(), not_top=(), text="", blank=0.0):
    return {"page": number, "lines": lines, "floats": list(floats), "not_top": list(not_top), "text": text, "blank": blank, "all": []}


class SourceTest(unittest.TestCase):
    def setUp(self):
        self.src = fs.split_source(TEX)

    def test_split_and_build_keep_every_line(self):
        self.assertEqual(self.src["start"], [1, 2, 4])
        for pos in ([1, 2, 4], [2, 1, 4], [3, 3, 4]):
            self.assertEqual(fs.bare_lines(fs.build(self.src, pos)), fs.bare_lines(TEX))

    def test_placement_becomes_top(self):
        self.assertTrue(self.src["floats"][0].startswith("\\begin{figure}[t]"))
        self.assertTrue(self.src["floats"][1].startswith("\\begin{table}[pos=t]"))

    def test_forced_placement_in_the_body_becomes_top(self):
        self.assertEqual(fs.set_top("\\begin{table}[pos=!h]\nx"), "\\begin{table}[pos=t]\nx")
        self.assertEqual(fs.set_top("\\begin{figure}[!htbp]\nx"), "\\begin{figure}[t]\nx")

    def test_appendix_keeps_its_placement(self):
        self.assertTrue(self.src["floats"][2].startswith("\\begin{table}[!h]"))

    def test_order_and_appendix_are_protected(self):
        self.assertTrue(fs.allowed(self.src, [2, 1, 4]))
        self.assertFalse(fs.allowed(self.src, [1, 2, 2]))
        self.assertFalse(fs.allowed(self.src, [1, 4, 4]))


class AuditTest(unittest.TestCase):
    def test_citation_of_appendix_float_is_found(self):
        found = check_layout.first_citations([page(1, 40, text="Table 2 and Fig. 1."), page(2, 40, text="see Table A.1.")])
        self.assertEqual(found, {"Table 2": 1, "Figure 1": 1, "Table A.1": 2})

    def test_only_body_floats_must_be_at_the_top(self):
        self.assertTrue(check_layout.must_be_at_top("Table 1"))
        self.assertFalse(check_layout.must_be_at_top("Table A.1"))


class CostTest(unittest.TestCase):
    def test_spread_is_cheaper_than_crowded(self):
        spread = [page(1, 40, text="Fig. 1 Table 1"), page(2, 30, ["Figure 1"]), page(3, 30, ["Table 1"]), page(4, 40)]
        crowded = [page(1, 40, text="Fig. 1 Table 1"), page(2, 50), page(3, 10, ["Figure 1", "Table 1"]), page(4, 40)]
        self.assertLess(fs.cost_of_pages(spread, 2), fs.cost_of_pages(crowded, 2))

    def test_float_in_mid_page_costs_more(self):
        top = [page(1, 40), page(2, 30, ["Figure 1"], text="Fig. 1"), page(3, 40)]
        mid = [page(1, 40), page(2, 30, ["Figure 1"], ["Figure 1"], text="Fig. 1"), page(3, 40)]
        self.assertLess(fs.cost_of_pages(top, 1), fs.cost_of_pages(mid, 1))

    def test_missing_float_is_rejected(self):
        self.assertGreaterEqual(fs.cost_of_pages([page(1, 40)], 1), fs.FAILED / 10)


if __name__ == "__main__":
    unittest.main()
