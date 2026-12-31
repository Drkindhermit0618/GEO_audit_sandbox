# Anonymous ACM draft

The PDF contains five pages of text and figures plus one page of references
and appendices. Build in a scratch copy of this directory with an offline
TeX installation including acmart (2026/11/24), its fonts and dependencies.
Copy acmart/ACM-Reference-Format.bst from ../venue_and_templates/templates/acmart.zip
to the scratch directory as acm_reference_format.bst. Run pdflatex main.tex,
bibtex main, then pdflatex main.tex twice. Do not commit auxiliary files.

Figure 2 uses batch01_13_platform_summary.csv for panel (a); panel (b) holds
the first two batches fixed. The four PNG/PDF figure inputs are local.
