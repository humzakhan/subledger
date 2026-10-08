"""Fictional statement generation: code-owned truth, reviewed templates, evidence alignment.

Entry points: `truth.generate_truth`, `render.render_pdf` (render worker only),
`align.align_truth`, `service.generate_synthetic`, `service.approve_template`.
Heavy imports (WeasyPrint, Jinja) happen only inside render functions.
"""
