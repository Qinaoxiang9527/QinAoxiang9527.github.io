# Publication thumbnails

The homepage uses the existing `paper-box` layout. Each figure is a static PNG
rendered from its paper's original PDF, without redrawing or changing the figure.
Clicking a thumbnail opens the full-size PNG. Paper and arXiv buttons remain
separate from the figure links. This document is excluded from the Jekyll site.

| Image in `images/publications/` | Source | Figure | Render settings |
| --- | --- | --- | --- |
| `steer-on-rubrics.png` | Local `Rubric_Vector.pdf`, *Steer on Rubrics* ([paper](https://aclanthology.org/2026.emnlp-main.2147/)) | Page 2, Figure 2, ValueAuditor workflow | Scale longest page dimension to 2400 px; crop x=202, y=198, width=1298, height=684 |
| `mamba-hierarchical-memory.png` | Local `HMM.pdf`, arXiv:2608.02347v1 ([paper](https://arxiv.org/abs/2608.02347)) | Page 3, Figure 2, HMM overview | Scale to 2400 px; crop x=380, y=210, width=1100, height=520 |
| `ranking-audit.png` | Local `44878_Is_It_a_Ranking_Failure_.pdf`, ICLR 2027 submission | Page 4, Figure 1, runtime inference and offline diagnosis | Scale to 2800 px; crop x=382, y=288, width=1400, height=537 |

Images were rendered with Poppler `pdftoppm -png -singlefile -hide-annotations`.
Crop coordinates refer to the scaled page, measured from its top-left corner;
only page margins, body text and captions were excluded. Keep the entire diagram
when replacing an image, and update the HTML width/height and descriptive alt text
in `_pages/about.md` if needed.

Publication status is explicit: EMNLP 2026 is accepted, while TMLR and ICLR 2027
remain under review. The ICLR card has no paper URL until one is supplied.
